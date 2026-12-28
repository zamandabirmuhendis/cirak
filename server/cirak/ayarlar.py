"""Kişisel tercihler: <veri>/ayarlar.json. Uygulamadaki Ayarlar ekranı ve karşılama buraya yazar.

Dosyada yoksa config.yaml'daki değer, orada da yoksa buradaki varsayılan geçerlidir.
"""
import re

from . import dosya
from .config import VERI, bolum

YOL = VERI / "ayarlar.json"
USLUPLAR = {"samimi", "kisa", "resmi"}
RENKLER = {"mavi", "yesil", "mor", "kiremit", "gri"}

VARSAYILAN = {
    "ad": "",                 # kullanıcının adı
    "hitap": "",              # "efendim", "kaptan"… boşsa hitap kullanılmaz
    "asistan_adi": "Çırak",
    "uslup": "samimi",        # samimi | kisa | resmi
    "uyandirma_sozu": "",     # boşsa asistanın adı
    "sabah": "",              # "08:30": sabah özeti; boşsa kapalı
    "gece": "",               # "23:30": açık kalan cihaz varsa haber verir; boşsa kapalı
    "hafiza": True,           # konuşmaları sakla ve sonra hatırla
    "ses": "cihaz",
    "ses_hizi": 1.0,
    "renk": "mavi",
    "tanisildi": False,       # ilk karşılama bitti mi
    "eklentiler": {},         # {"hava": true}: varsayılandan ayrılanlar
    "eklenti_ayar": {},       # {"hava": {"sehir": "Ankara"}}
}
surum = 0  # her yazışta artar; istem metni gibi önbellekler buna bakar


def _config() -> dict:
    a, r, h = bolum("assistant"), bolum("routines"), bolum("memory")
    c = {"ad": a.get("user_name"), "hitap": a.get("address"), "asistan_adi": a.get("name"), "sabah": r.get("morning"),
         "gece": r.get("night_check"), "hafiza": h.get("log_chats"), "ses": bolum("tts").get("default_voice"),
         "uyandirma_sozu": bolum("wake").get("word")}
    return {k: v for k, v in c.items() if v is not None}


_taban = {**VARSAYILAN, **_config()}
_ayar = {**_taban, **dosya.oku(YOL, {})}


def al(ad: str):
    return _ayar[ad]


def hepsi() -> dict:
    return {k: _ayar[k] for k in VARSAYILAN if k != "eklenti_ayar"}  # eklenti ayarında gizli alan olabilir


def uyandirma_sozu() -> str:
    return _ayar["uyandirma_sozu"] or _ayar["asistan_adi"]


def _yazi(v, en_cok: int, ad: str) -> str:
    s = re.sub(r"\s+", " ", str("" if v is None else v)).strip()
    if len(s) > en_cok:
        raise ValueError(f"{ad} en çok {en_cok} harf olabilir")
    if re.search(r'["\\{}@<>]', s):
        raise ValueError(f"{ad} içinde bu işaretler olamaz: \" \\ {{ }} @ < >")
    return s


def _saat(v) -> str:
    s = str(v or "").strip()
    if s and not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", s):
        raise ValueError("Saat 08:30 biçiminde olmalı")
    return s


def denetle(d: dict) -> dict:
    out = {}
    for k, v in d.items():
        if k in ("ad", "hitap"):
            out[k] = _yazi(v, 40, "Ad" if k == "ad" else "Hitap")
        elif k in ("asistan_adi", "uyandirma_sozu"):
            s = _yazi(v, 24, "Asistanın adı" if k == "asistan_adi" else "Uyandırma sözü")
            if k == "asistan_adi" and not s:
                raise ValueError("Asistanın adı boş kalamaz")
            if s and len(re.findall(r"[^\W\d_]", s)) < 3:
                raise ValueError("Ad ya da söz en az üç harf olmalı")
            out[k] = s
        elif k in ("sabah", "gece"):
            out[k] = _saat(v)
        elif k == "uslup" and v in USLUPLAR or k == "renk" and v in RENKLER:
            out[k] = v
        elif k in ("hafiza", "tanisildi"):
            out[k] = bool(v)
        elif k == "ses":
            out[k] = _yazi(v, 80, "Ses")
        elif k == "ses_hizi":
            out[k] = min(1.6, max(0.6, float(v)))
        else:
            raise ValueError(f"bilinmeyen ayar: {k}")
    return out


def _kaydet(d: dict):
    global surum
    with dosya.kilit:
        _ayar.update(d)
        dosya.yaz(YOL, {k: v for k, v in _ayar.items() if k in VARSAYILAN and v != _taban[k]})
        surum += 1


def yaz(d: dict) -> dict:
    _kaydet(denetle(d))
    return hepsi()


# ---------------- eklenti tercihleri (eklenti.py kullanır) ----------------

def eklenti_acik(eid: str, varsayilan: bool) -> bool:
    return bool(_ayar["eklentiler"].get(eid, varsayilan))


def eklenti_ac(eid: str, acik: bool):
    _kaydet({"eklentiler": {**_ayar["eklentiler"], eid: bool(acik)}})


def eklenti_ayar(eid: str) -> dict:
    return dict(_ayar["eklenti_ayar"].get(eid) or {})


def eklenti_ayar_yaz(eid: str, d: dict):
    _kaydet({"eklenti_ayar": {**_ayar["eklenti_ayar"], eid: d}})
