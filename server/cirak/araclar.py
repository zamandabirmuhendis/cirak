"""Modelin çağırabildiği araçlar. Her araç kendini anlatır: istemdeki satırı, JSON şeması, çalıştıran işlev ve cevap cümlesi.

Çekirdek araçlar buradadır; yenisi eklentiyle eklenir (docs/eklenti-yazma.md). Araç adları eğitim verisinde de geçer, değiştirme.
"""
import logging
import re
from dataclasses import dataclass, field
from datetime import datetime, timedelta, tzinfo
from typing import Callable

from . import ayarlar, dil, store
from .config import bolum
from .devices import ev

log = logging.getLogger("cirak.arac")
AYLAR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]


def _saat_dilimi() -> tzinfo | None:
    ad = bolum("assistant").get("timezone")
    if ad:
        from zoneinfo import ZoneInfo
        try:
            return ZoneInfo(ad)
        except Exception:
            log.warning("saat dilimi bulunamadı: %s; sistemin saati kullanılıyor", ad)
    return None


TZ = _saat_dilimi()


def simdi() -> datetime:
    return datetime.now(TZ).astimezone(TZ)


@dataclass
class Arac:
    ad: str
    istem: str                              # istemdeki açıklama; ne zaman çağrılacağını anlatır
    sema: dict                              # argümanların JSON şeması
    calistir: Callable                      # (args, now) → sonuç
    anlat: Callable                         # (args, sonuç, now) → cümle
    ipucu: re.Pattern | None = None         # mesajda bu yoksa model uyduruyordur, araç reddedilir
    ornekler: list = field(default_factory=list)  # [("kullanıcı sözü", {argümanlar})]
    acik: Callable = lambda: True


def nesne(alanlar: dict, gerekli: list | None = None) -> dict:
    return {"type": "object", "properties": alanlar, "required": list(alanlar) if gerekli is None else gerekli,
            "additionalProperties": False}


YAZI = {"type": "string", "maxLength": 200}
BOS = nesne({})


# ---------------- cihazlar ----------------

def set_plug(a, now):
    bulunan = ev.bul(a["target"])
    if not bulunan:
        return {"error": f"{a['target']} adında bir cihaz bilmiyorum" if ev.liste else "henüz ekli bir cihaz yok, Evim ekranından ekleyebilirsin"}
    return {"adlar": [c["ad"] for c in bulunan], "on": bool(a["on"]), "hatalar": ev.ayarla(bulunan, bool(a["on"]))}


def anlat_plug(a, r, now):
    olan = [x for x in r["adlar"] if x not in r["hatalar"]]
    parca = []
    if olan:
        kim = "Bütün cihazlar" if len(olan) == len(ev.liste) > 2 else dil.buyuk_bas(dil.sirala(olan))
        parca.append(f"{kim} {'açıldı' if r['on'] else 'kapandı'}.")
    if r["hatalar"]:
        parca.append(f"{dil.buyuk_bas(dil.sirala(list(r['hatalar'])))} cevap vermedi.")
    return " ".join(parca)


def anlat_durum(a, r, now):
    if not r:
        return "Henüz ekli bir cihaz yok."
    acik, bilinmeyen = [k for k, v in r.items() if v], [k for k, v in r.items() if v is None]
    kapali = len(r) - len(acik) - len(bilinmeyen)
    if len(r) == 1 and not bilinmeyen:
        return f"{dil.buyuk_bas(next(iter(r)))} {'açık' if acik else 'kapalı'}."
    s = f"{dil.buyuk_bas(dil.sirala(acik))} açık." if acik else "Açık bir şey yok." if kapali else ""
    if acik and kapali:
        s += " Gerisi kapalı."
    if bilinmeyen:
        s += f" {dil.buyuk_bas(dil.sirala(bilinmeyen))} cevap vermiyor."
    return s.strip()


# ---------------- hatırlatıcılar ----------------

SAAT = {"type": "string", "pattern": "^([01][0-9]|2[0-3]):[0-5][0-9]$"}
GUN = {"bugün": 0, "yarın": 1, "öbür gün": 2}


def zaman_yazisi(due: datetime, now: datetime) -> str:
    d = (due.date() - now.date()).days
    return f"{ {0: 'bugün', 1: 'yarın', 2: 'öbür gün'}.get(d) or f'{due.day} {AYLAR[due.month - 1]}'} {due:%H:%M}"


YALIN = re.compile(r"\b(toplantı|randevu|günü|koşu|ütü|uyku|gezi|tatili)$")  # "i" ile biter ama nesne eki değildir


def _hatirlatma_sozu(ne: str, zaman: str) -> str:
    if re.search(r"[ıiuü]$", ne) and not YALIN.search(ne):  # "faturayı hatırlat" → "faturayı hatırlatacağım"
        return f"Tamam, {ne} hatırlatacağım: {zaman}."
    return f"Tamam, {zaman} için hatırlatacağım: {ne}."


def _baslik(ne: str) -> str:
    """Listede ve bildirimde duran ad: "fatura ödemesini" → "fatura ödemesi". Yalnız kesin olan ek atılır ("faturayı" kalır:
    "köyü" gibi sözlerde y köktendir)."""
    return re.sub(r"(\w{4,}s[ıiuü])n[ıiuü]$", r"\1", ne)


def add_reminder(a, now):
    nz = a["ne_zaman"]
    if "dakika_sonra" in nz:
        due = now + timedelta(minutes=int(nz["dakika_sonra"]))
    else:
        h, m = map(int, nz["saat"].split(":"))
        due = (now + timedelta(days=GUN[nz["gun"]])).replace(hour=h, minute=m, second=0, microsecond=0)
        if due < now and nz["gun"] == "bugün":
            due += timedelta(days=1)
    iso = due.strftime("%Y-%m-%dT%H:%M")
    return {"id": store.add_reminder(_baslik(a["text"]), iso), "due_at": iso}


def _iso(r, now):
    return datetime.fromisoformat(r["due_at"]).replace(tzinfo=now.tzinfo)


def _anlat_liste(a, r, now):
    if not r:
        return "Bekleyen hatırlatıcın yok."
    ilk = "; ".join(f"{zaman_yazisi(_iso(x, now), now)} {x['text']}" for x in r[:5])
    return f"{len(r)} hatırlatıcın var: {ilk}."


GECMIS = re.compile(r"(d|t)(ı|i|u|ü)m\b|(d|t)(ı|i|u|ü)k\b")
_HATIRLA = re.compile(r"hatırla|aklında|akılda|unutma|not et|bil ki|kaydet|bilmen|tanı|"
                      r"\b(benim|ben)\b.*\b(ad|iş|arkadaş|anne|baba|kardeş|eş|sevgili|doğum|okul|bölüm|şirket|"
                      r"çalışıyor|yaşıyor|seviyor|sevmiyor|severim|sevmem|oturuyor)")

CEKIRDEK = [
    Arac("set_plug", 'cihaz aç/kapat. "her şeyi/hepsini/tümünü" → target "hepsi".',
         nesne({"target": YAZI, "on": {"type": "boolean"}}), set_plug, anlat_plug,
         ornekler=[("ışığı aç", {"target": "ışık", "on": True})], acik=lambda: bool(ev.liste)),
    Arac("plug_status", 'cihaz durumunu SOR ("açık mı?", "hangileri açık?"). Hiçbir şeyi değiştirmez.', BOS,
         lambda a, now: {ev.al(i)["ad"]: v for i, v in ev.durum().items()}, anlat_durum,
         ornekler=[("ışık açık mı?", {})], acik=lambda: bool(ev.liste)),
    Arac("add_reminder", 'YENİ hatırlatıcı kur. Mesajda saat ya da gün geçiyorsa ("akşam 8\'de", "yarın") gun + saat kullan; '
         'yalnız "X dakika/saat SONRA" denirse dakika_sonra kullan ("yarım saat sonra" → 30).',
         nesne({"text": YAZI, "ne_zaman": {"anyOf": [
             nesne({"dakika_sonra": {"type": "integer", "minimum": 1, "maximum": 10080}}),
             nesne({"gun": {"enum": list(GUN)}, "saat": SAAT})]}}),
         add_reminder, lambda a, r, now: _hatirlatma_sozu(a["text"], zaman_yazisi(_iso(r, now), now)),
         ipucu=re.compile(r"hatırlat|uyar|haber ver|söyle|dedirt|alarm"),
         ornekler=[("yarın akşam 7'de faturayı hatırlat", {"text": "fatura", "ne_zaman": {"gun": "yarın", "saat": "19:00"}}),
                   ("20 dakika sonra ocağa bak diye hatırlat", {"text": "ocağa bak", "ne_zaman": {"dakika_sonra": 20}})]),
    Arac("list_reminders", 'VAR OLAN hatırlatıcıları listele ("neyi hatırlatacaksın?", "ne kurmuştum?"). Asla tahmin etme, bu aracı çağır.', BOS,
         lambda a, now: store.pending_reminders(), _anlat_liste,
         ipucu=re.compile(r"hatırlat|hatırlatma|kurmuş|kurduğ|planla|unutmamam"),
         ornekler=[("kurduğum hatırlatmalar ne?", {})]),
    Arac("log_activity", 'kullanıcı bir şey YAPTIĞINI söylüyorsa ("koştum", "içtim", "okudum") günlüğe yaz. kind tek kelime, note ayrıntı.',
         nesne({"kind": YAZI, "note": YAZI}, ["kind"]), lambda a, now: {"id": store.add_log(a["kind"], a.get("note", ""))},
         lambda a, r, now: f"Not aldım: {a['note'].rstrip('.')}." if a["kind"] == "not" else f"Kaydettim: {a['kind']}.", ipucu=GECMIS, ornekler=[("5 km koştum", {"kind": "koşu", "note": "5 km"})]),
    Arac("remember", 'kalıcı bir BİLGİYİ aklında tut ("aklında olsun", "unutma ki"; kendisi, ailesi ya da işi hakkında bir bilgi). '
         'Zamanlı hatırlatma değildir. bilgi tek cümledir.',
         nesne({"bilgi": YAZI}), lambda a, now: {"id": store.remember(a["bilgi"])}, lambda a, r, now: "Tamam, aklımda tutacağım.",
         ipucu=_HATIRLA, ornekler=[("aklında olsun, arabamın plakası 34 ABC 12", {"bilgi": "Arabanın plakası 34 ABC 12."})],
         acik=lambda: ayarlar.al("hafiza")),
]


def hepsi() -> dict[str, Arac]:
    """Şu an kullanılabilen araçlar: çekirdek + açık eklentilerinkiler."""
    from . import eklenti
    out = {a.ad: a for a in CEKIRDEK if a.acik()}
    for a in eklenti.araclar():
        out.setdefault(a.ad, a)
    return out


def calistir(ad: str, args: dict, now: datetime | None = None) -> tuple[str, dict]:
    """(söylenecek cümle, {name, args, result})"""
    now = now or simdi()
    a = hepsi().get(ad)
    args = dict(args or {})
    try:
        if not a:
            raise RuntimeError("böyle bir araç yok")
        sonuc = a.calistir(args, now)
    except Exception as e:
        log.warning("araç %s çalışmadı: %s", ad, e)
        sonuc = {"error": str(e)[:160] or "beklenmedik bir hata oldu"}
    log.info("araç %s", ad)
    if isinstance(sonuc, dict) and sonuc.get("error"):
        return f"Bunu yapamadım: {str(sonuc['error']).rstrip('.')}.", {"name": ad, "args": args, "result": sonuc}
    return a.anlat(args, sonuc, now), {"name": ad, "args": args, "result": sonuc}
