"""Evdeki cihazlar: <veri>/cihazlar.json. Uygulamadaki Evim ekranı buraya yazar.

Her kayıt tek bir aç/kapat noktasıdır (üçlü priz = üç kayıt). Nasıl açılıp kapandığını sürücüsü bilir.
"""
import logging
import re
import secrets
import threading
import time
from concurrent.futures import ThreadPoolExecutor, wait

from .. import dil, dosya
from ..config import VERI, bolum
from .base import Surucu
from .deneme import Deneme
from .homeassistant import HomeAssistant
from .http import Http
from .tuya import Tuya

log = logging.getLogger("cirak.ev")
SURUCULER: dict[str, type[Surucu]] = {s.KIMLIK: s for s in (Tuya, HomeAssistant, Http, Deneme)}
TURLER = {"isik", "priz", "ekran", "fan", "diger"}
ISIK = re.compile(r"(ışı[kğ]|lamba)\w*")
HEPSI = re.compile(r"\b(hepsi|tüm|bütün|her ?şey|tum|all)")


def isiklar(liste: list[dict]) -> list[dict]:
    """Türü ışık olanlar ve adında ışık ya da lamba geçenler ("prizdeki lamba")."""
    return [c for c in liste if c.get("tur") == "isik" or any(ISIK.search(dil.kucuk(a)) for a in (c["ad"], *c.get("adlar", [])))]


def _eski_ayar() -> list[dict]:
    """config.yaml'daki eski tek priz tanımını cihaz listesine çevirir (Jetson'daki ilk sürümler)."""
    c = bolum("devices")
    d, out = c.get("driver"), []
    for no, adlar in (c.get("outlets") or {}).items():
        if d == "tuya":
            ayar = {**c.get("tuya", {}), "version": str((c.get("tuya") or {}).get("version", "3.3")), "cikis": int(no)}
        elif d == "homeassistant":
            ha = c.get("homeassistant") or {}
            ayar = {"url": ha.get("url", ""), "token": ha.get("token", ""), "varlik": (ha.get("entities") or {}).get(no, "")}
        elif d in ("mock", "deneme"):
            d, ayar = "deneme", {}
        else:
            return []
        out.append({"id": f"c{no}", "ad": dil.buyuk_bas(adlar[0]), "adlar": adlar[1:], "oda": "", "tur": "isik" if "ışık" in adlar else "priz",
                    "surucu": d, "ayar": ayar})
    return out


class Ev:
    def __init__(self, yol=None, ilk=None):
        self.yol = yol or VERI / "cihazlar.json"
        self.surum = 0
        self.kilit = threading.RLock()
        self.havuz = ThreadPoolExecutor(8, thread_name_prefix="cihaz")
        self.bagli: dict[str, Surucu] = {}
        self.son: dict[str, tuple[float, bool | None]] = {}
        self.suren: dict = {}
        self.liste: list[dict] = dosya.oku(self.yol, None) or (_eski_ayar() if ilk is None else ilk)

    # ---------- kayıtlar ----------
    def al(self, cid: str) -> dict | None:
        return next((c for c in self.liste if c["id"] == cid), None)

    def adlari(self, c: dict) -> list[str]:
        return [c["ad"], *c.get("adlar", [])]

    def _kaydet(self):
        dosya.yaz(self.yol, self.liste)
        self.surum += 1

    def _denetle(self, d: dict, eski: dict | None) -> dict:
        S = SURUCULER.get(str(d.get("surucu") or (eski or {}).get("surucu")))
        if not S:
            raise ValueError("Bu türde bir cihaz tanımıyorum")
        temiz = lambda v: re.sub(r'[\s"\\{}\[\]@<>]+', " ", str(v or "")).strip()[:40]  # noqa: E731  (istem metnine girer)
        ad = temiz(d.get("ad", (eski or {}).get("ad")))
        if not ad:
            raise ValueError("Cihaza bir ad ver")
        adlar = [a for a in (temiz(x) for x in d.get("adlar", (eski or {}).get("adlar", []))) if a][:6]
        for c in self.liste:
            if eski is not c and {dil.kucuk(x) for x in self.adlari(c)} & {dil.kucuk(x) for x in [ad, *adlar]}:
                raise ValueError(f"Bu ad zaten kullanılıyor: {c['ad']}")
        tur = d.get("tur", (eski or {}).get("tur", "diger"))
        return {"id": eski["id"] if eski else "c" + secrets.token_hex(4), "ad": ad, "adlar": adlar,
                "oda": temiz(d.get("oda", (eski or {}).get("oda", ""))), "tur": tur if tur in TURLER else "diger",
                "surucu": S.KIMLIK, "ayar": self.ayar_denetle(S, d.get("ayar", (eski or {}).get("ayar", {})), eski)}

    def ayar_denetle(self, S: type[Surucu], gelen: dict, eski: dict | None = None, eksik_olur=False) -> dict:
        """Gizli alan boş geldiyse aynı bağlantının kayıtlı anahtarı kullanılır. Adres değiştiyse kullanılmaz:
        yoksa anahtar, yeni yazılan adrese gönderilirdi."""
        gelen = gelen or {}
        kaynaklar = [c for c in ([eski] if eski else []) + self.liste if c["surucu"] == S.KIMLIK]
        ortak = [a for a in S.ALANLAR if a.ortak and not a.gizli]
        ayar = {}
        for a in S.ALANLAR:
            v = gelen.get(a.ad)
            if a.gizli and not v:
                v = next((c["ayar"].get(a.ad) for c in kaynaklar
                          if all(str(c["ayar"].get(o.ad, "")) == str(o.cevir(gelen.get(o.ad)) if gelen.get(o.ad) else "") for o in ortak)), "")
            if eksik_olur and not v:
                continue
            ayar[a.ad] = a.cevir(v)
        return ayar

    def ekle(self, d: dict) -> dict:
        with self.kilit:
            if len(self.liste) >= 60:
                raise ValueError("En çok 60 cihaz eklenebilir")
            c = self._denetle(d, None)
            SURUCULER[c["surucu"]](c["ayar"])  # hatalı ayar burada ortaya çıksın
            self.liste.append(c)
            self._kaydet()
            return self.disari(c)

    def degistir(self, cid: str, d: dict) -> dict:
        with self.kilit:
            eski = self.al(cid)
            if not eski:
                raise KeyError(cid)
            c = self._denetle(d, eski)
            SURUCULER[c["surucu"]](c["ayar"])
            self.liste[self.liste.index(eski)] = c
            self.bagli.pop(cid, None)
            self.son.pop(cid, None)
            self._kaydet()
            return self.disari(c)

    def sil(self, cid: str):
        with self.kilit:
            self.liste = [c for c in self.liste if c["id"] != cid]
            self.bagli.pop(cid, None)
            self.son.pop(cid, None)
            self._kaydet()

    def disari(self, c: dict) -> dict:
        """Arayüze giden hâli: gizli alanlar gönderilmez."""
        S = SURUCULER.get(c["surucu"])
        gizli = {a.ad for a in S.ALANLAR if a.gizli} if S else set(c["ayar"])
        son = self.son.get(c["id"])
        return {**c, "ayar": {k: v for k, v in c["ayar"].items() if k not in gizli}, "surucu_adi": S.AD if S else c["surucu"],
                "acik": son[1] if son else None}

    # ---------- çalıştırma ----------
    def _surucu(self, c: dict) -> Surucu:
        with self.kilit:
            if c["id"] not in self.bagli:
                S = SURUCULER.get(c["surucu"])
                if not S:
                    raise RuntimeError(f"{c['ad']} için gereken sürücü yüklü değil")
                self.bagli[c["id"]] = S(c["ayar"])
            return self.bagli[c["id"]]

    def bul(self, soz: str) -> list[dict]:
        """'ışık' → [salon ışığı]; 'hepsi' → tümü; '2' → listedeki ikinci cihaz; 'salon' → o odadakiler."""
        n = dil.kucuk(str(soz)).strip()
        if HEPSI.search(n):
            return isiklar(self.liste) if ISIK.search(n) else list(self.liste)
        if n.isdigit():
            return self.liste[int(n) - 1:int(n)] if int(n) else []
        if out := [c for c in self.liste if any(dil.kucuk(a) == n for a in self.adlari(c))]:
            return out
        if ISIK.fullmatch(n) and (out := [c for c in self.liste if c.get("tur") == "isik"]):
            return out
        k = dil.kok(n)
        if out := [c for c in self.liste if any(len(k) > 2 and (k in dil.kok(a) or dil.kok(a) in k) for a in self.adlari(c))]:
            return out
        return [c for c in self.liste if c.get("oda") and dil.kucuk(c["oda"]) in n]

    def ayarla(self, cihazlar: list[dict], acik: bool) -> dict[str, str]:
        """Hepsini aynı anda dener. Olmayanları {ad: hata} olarak döner."""
        def is_(c):
            self._surucu(c).yaz(acik)
            self.son[c["id"]] = (time.time(), acik)
        isler = {c["id"]: (c, self.havuz.submit(is_, c)) for c in cihazlar}
        wait([f for _, f in isler.values()], timeout=20)
        hatalar = {}
        for c, f in isler.values():
            if not f.done():
                hatalar[c["ad"]] = "cevap vermedi"
            elif e := f.exception():
                log.warning("%s: %s", c["ad"], e)
                hatalar[c["ad"]] = str(e)[:120] if isinstance(e, (RuntimeError, ValueError)) else "ulaşılamadı"
                self.son[c["id"]] = (time.time(), None)
        return hatalar

    def durum(self, sure: float = 3.0) -> dict[str, bool | None]:
        """Her cihazın açık olup olmadığı. Geç cevap veren cihaz ötekileri bekletmez; bilinmeyen None'dır."""
        def is_(c):
            t = time.time()
            try:
                v = self._surucu(c).oku()
            except Exception as e:
                log.info("%s okunamadı: %s", c["ad"], e)
                v = None
            if (self.son.get(c["id"]) or (0,))[0] <= t:  # okurken komut verildiyse onun sonucu geçerli
                self.son[c["id"]] = (time.time(), v)
        with self.kilit:
            for c in self.liste:
                if (f := self.suren.get(c["id"])) is None or f.done():
                    self.suren[c["id"]] = self.havuz.submit(is_, c)
            isler = [self.suren[c["id"]] for c in self.liste]
        wait(isler, timeout=sure)
        return {c["id"]: (self.son.get(c["id"]) or (0, None))[1] for c in self.liste}


ev = Ev()
