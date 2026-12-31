"""Eklentiler: Çırak'a yeni bir beceri eklemenin yolu. Bir Python dosyası = bir eklenti.

    from cirak.eklenti import Eklenti

    e = Eklenti("zar", "Zar", "İstersen senin için zar atar.", ornekler=["zar at"])

    @e.kalip(r"\\bzar at")                                # cümle buna uyarsa modele hiç gitmez, anında çalışır
    def at(m):
        return f"{random.randint(1, 6)} geldi."

Hazır gelenler cirak/eklentiler/ içindedir ve güvenilirdir. Kullanıcının kendi dosyaları <veri>/eklentiler/ içine konur;
uygulamadan açılmadan hiçbir satırı çalıştırılmaz. Ayrıntı: docs/eklenti-yazma.md
"""
import ast
import importlib.util
import inspect
import logging
import re
import sys
import threading
from pathlib import Path

from . import ayarlar, devices, dil
from .alan import Alan
from .config import VERI

log = logging.getLogger("cirak.eklenti")
HAZIR = Path(__file__).parent / "eklentiler"
KENDI = VERI / "eklentiler"
_TUR = {str: {"type": "string", "maxLength": 200}, int: {"type": "integer"}, float: {"type": "number"}, bool: {"type": "boolean"}}
_kilit = threading.RLock()
_yuklu: dict[str, dict] = {}  # id → {"e": Eklenti | None, "zaman": mtime, "hata": str}
surum = 0


class Eklenti:
    def __init__(self, kimlik: str, ad: str, aciklama: str = "", *, ornekler: list[str] = (), ayarlar: list[Alan] = (),
                 internet: bool = False, varsayilan: bool = True):
        if not re.fullmatch(r"[a-z][a-z0-9_]{1,30}", kimlik):
            raise ValueError("eklenti kimliği küçük harf, rakam ve _ içerebilir")
        self.kimlik, self.ad, self.aciklama = kimlik, ad, aciklama
        self.ornekler, self.alanlar = list(ornekler), list(ayarlar)
        self.internet, self.varsayilan = internet, varsayilan
        self._araclar, self._kaliplar, self._suruculer = [], [], []

    # ---------- eklentinin kullandıkları ----------
    def ayar(self, ad: str):
        """Kullanıcının uygulamadan girdiği ayar."""
        alan = next(a for a in self.alanlar if a.ad == ad)
        return ayarlar.eklenti_ayar(self.kimlik).get(ad, alan.varsayilan)

    @property
    def klasor(self) -> Path:
        """Bu eklentinin dosyalarını koyabileceği klasör."""
        d = VERI / "eklenti-veri" / self.kimlik
        d.mkdir(parents=True, exist_ok=True)
        return d

    # ---------- tanımlayıcılar ----------
    def kalip(self, duzen: str):
        """Küçük harfli cümle bu düzenli ifadeye uyarsa işlev çalışır (modelsiz). None dönerse cümle modele gider."""
        rx = re.compile(duzen)

        def al(f):
            self._kaliplar.append((rx, f))
            return f
        return al

    def arac(self, ad: str, ne_zaman: str, *, ipucu: str = "", ornek: tuple | None = None):
        """Modelin çağırabileceği araç. Argümanlar işlevin imzasından okunur (str, int, float, bool)."""
        if not re.fullmatch(r"[a-z][a-z0-9_]{1,40}", ad):
            raise ValueError("araç adı küçük harf, rakam ve _ içerebilir")

        def al(f):
            from .araclar import Arac, nesne
            alanlar, gerekli = {}, []
            for p in inspect.signature(f).parameters.values():
                tur = {"str": str, "int": int, "float": float, "bool": bool}.get(p.annotation, p.annotation)
                alanlar[p.name] = _TUR.get(tur, _TUR[str])
                if p.default is p.empty:
                    gerekli.append(p.name)
            self._araclar.append(Arac(ad, ne_zaman, nesne(alanlar, gerekli), lambda a, now: f(**a), lambda a, r, now: str(r or "Tamam."),
                                      ipucu=re.compile(ipucu) if ipucu else None, ornekler=[ornek] if ornek else []))
            return f
        return al

    def surucu(self, S):
        """Yeni bir cihaz türü (cirak.devices.base.Surucu alt sınıfı)."""
        self._suruculer.append(S)
        return S


# ---------------- yükleme ----------------

def _dosyalar() -> dict[str, tuple[Path, bool]]:
    out = {}
    for d, hazir in ((HAZIR, True), (KENDI, False)):
        for f in sorted(d.glob("*.py")) if d.exists() else []:
            if not f.name.startswith("_") and re.fullmatch(r"[a-z][a-z0-9_]{1,30}", f.stem):
                out.setdefault(f.stem, (f, hazir))  # hazır eklentinin adı ele geçirilemez
    return out


def _yukle(eid: str, f: Path):
    global surum
    zaman = f.stat().st_mtime_ns
    if eid in _yuklu and _yuklu[eid]["zaman"] == zaman:
        return
    e, hata = None, ""
    try:
        ad = f"cirak_eklenti_{eid}"
        spec = importlib.util.spec_from_file_location(ad, f)
        mod = importlib.util.module_from_spec(spec)
        sys.modules[ad] = mod
        spec.loader.exec_module(mod)
        e = next((v for v in vars(mod).values() if isinstance(v, Eklenti)), None)
        if not e:
            raise RuntimeError("dosyada Eklenti(...) yok")
        if e.kimlik != eid:
            raise RuntimeError(f'dosyanın adı {e.kimlik}.py olmalı')
    except Exception as x:
        log.warning("eklenti %s yüklenemedi: %r", eid, x)
        e, hata = None, f"{type(x).__name__}: {x}"[:300]
    _yuklu[eid] = {"e": e, "zaman": zaman, "hata": hata}
    surum += 1


def etkin() -> list[Eklenti]:
    """Açık eklentiler. Dosyası değişen yeniden yüklenir: kaydet, hemen dene."""
    out = []
    with _kilit:
        for eid, (f, hazir) in _dosyalar().items():
            if hazir:
                _yukle(eid, f)
            e = _yuklu.get(eid, {}).get("e")
            if not ayarlar.eklenti_acik(eid, bool(hazir and e and e.varsayilan)):
                continue
            if not hazir:
                _yukle(eid, f)
                e = _yuklu[eid]["e"]
            if e:
                out.append(e)
        for e in out:
            for S in e._suruculer:
                devices.SURUCULER.setdefault(S.KIMLIK, S)
    return out


def araclar() -> list:
    return [a for e in etkin() for a in e._araclar]


def cevapla(cumle: str) -> str | None:
    """Kalıbı uyan ilk eklentinin cevabı."""
    t = dil.kucuk(cumle).strip()
    if len(t) > 400 or re.search(r"\d{30}", t):  # kalıplar kısa sözler içindir; uzun yazı ya da sayı yığını düzenli ifadeyi dakikalarca kilitler
        return None
    for e in etkin():
        for rx, f in e._kaliplar:
            if m := rx.search(t):
                try:
                    if (r := f(m)) is not None:
                        return str(r)
                except Exception as x:
                    log.warning("eklenti %s hata verdi: %r", e.kimlik, x)
                    return f"{e.ad} eklentisi bunu yapamadı: {x}."
    return None


def _tanitim(f: Path) -> tuple[str, str]:
    """Kullanıcının dosyasını çalıştırmadan adını ve açıklamasını okur (Eklenti(...) çağrısındaki sabit yazılar)."""
    try:
        for n in ast.walk(ast.parse(f.read_text(encoding="utf-8"))):
            if isinstance(n, ast.Call) and getattr(n.func, "id", getattr(n.func, "attr", "")) == "Eklenti":
                s = [a.value for a in n.args if isinstance(a, ast.Constant) and isinstance(a.value, str)]
                return (s[1] if len(s) > 1 else f.stem), (s[2] if len(s) > 2 else "")
    except (SyntaxError, ValueError, OSError):
        pass
    return f.stem, ""


def liste() -> list[dict]:
    acik = {e.kimlik for e in etkin()}
    out = []
    for eid, (f, hazir) in _dosyalar().items():
        y = _yuklu.get(eid) or {"e": None, "hata": ""}
        istenen = ayarlar.eklenti_acik(eid, eid in acik)
        e = y["e"] if hazir or istenen else None
        ad, aciklama = (e.ad, e.aciklama) if e else _tanitim(f)
        deger = ayarlar.eklenti_ayar(eid)
        out.append({"id": eid, "ad": ad, "aciklama": aciklama, "hazir": hazir, "acik": istenen, "hata": y["hata"] if istenen else "",
                    "internet": bool(e and e.internet), "ornekler": e.ornekler if e else [],
                    "alanlar": [a.disari() for a in e.alanlar] if e else [],
                    "ayar": {a.ad: deger.get(a.ad, a.varsayilan) for a in e.alanlar if not a.gizli} if e else {}})
    return out


def degistir(eid: str, acik: bool | None = None, ayar: dict | None = None):
    if eid not in _dosyalar():
        raise KeyError(eid)
    if acik is not None:
        ayarlar.eklenti_ac(eid, acik)
        etkin()
    if ayar is not None:
        e = (_yuklu.get(eid) or {}).get("e")
        if not e:
            raise ValueError("önce eklentiyi aç")
        eski = ayarlar.eklenti_ayar(eid)
        ayarlar.eklenti_ayar_yaz(eid, {a.ad: a.cevir(ayar.get(a.ad) or (eski.get(a.ad) if a.gizli else None)) for a in e.alanlar})
