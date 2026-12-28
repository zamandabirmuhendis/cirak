"""Hatırlatma cümlelerini kuralla çözer: "yarın akşam 7'de faturayı hatırlat", "20 dakika sonra uyar: ocak".

Yalnız açık cümleler alınır; anlaşılmayan ya da belirsiz olan (gün adı, "sekize çeyrek kala") modele bırakılır.
"""
import re
from datetime import datetime

from .dil import kucuk

SAYI = {"bir": 1, "iki": 2, "üç": 3, "dört": 4, "beş": 5, "altı": 6, "yedi": 7, "sekiz": 8, "dokuz": 9, "on": 10,
        "yirmi": 20, "otuz": 30, "kırk": 40, "elli": 50}
_S = r"(?:\d{1,3}|(?:(?:on|yirmi|otuz|kırk|elli)\s+)?(?:bir|iki|üç|dört|beş|altı|yedi|sekiz|dokuz)|on|yirmi|otuz|kırk|elli)"
TETIK = re.compile(r"\b(hatırlat(?:sana|ır mısın|abilir misin)?|uyar(?:sana|ır mısın|abilir misin)?|haber ver(?:sene|ir misin)?|"
                   r"(?:alarm|hatırlatıcı|hatırlatma) (?:kur|ekle)(?:sana|ar mısın|r musun)?)\b")
LISTE = re.compile(r"\bhatırlat(?:ma|ıcı)\w*\b.*\b(ne|neler|nedir|var|göster|listele|say|oku)\b|\bneyi hatırlatacak|\bneleri hatırlatacak")
ONCE = re.compile(rf"\b(?:(?P<sa>{_S})(?P<bucuk> buçuk)? saat(?: (?P<da2>{_S}) (?:dakika|dk))?|(?P<yarim>yarım saat)|(?P<ceyrek>çeyrek saat|on beş dakika)|"
                  rf"(?P<da>{_S}) (?:dakika|dk))(?:lık|ya|ye)? ?(?:sonra(?:sına|ya)?|içinde)?\b")
GUN = re.compile(r"\b(bugün|yarın|öbür gün|yarından sonra)\b")
DILIM = re.compile(r"\b(?:bu )?(sabah(?:leyin)?|öğleden sonra|öğle(?:n|yin)?|ikindi(?:de|n)?|akşam(?:üstü|leyin)?|gece(?:leyin)?)\b")
SAAT = re.compile(rf"\b(?P<on>saat )?(?P<h>{_S})(?:[:.](?P<m>[0-5]\d))?(?P<b> buçuk)?(?P<ek>['’]? ?(?:de|da|te|ta|e|a|ye|ya))?\b")
BELIRSIZ = re.compile(r"\b(geçe|kala|geçiyor|pazartesi|salı|çarşamba|perşembe|cuma|cumartesi|pazar|hafta|ay|her)\b|\b(?:\d{1,2}|" + "|".join(SAYI) +
                      r") (?:ocak|şubat|mart|nisan|mayıs|haziran|temmuz|ağustos|eylül|ekim|kasım|aralık)\b")
DOLGU = re.compile(r"\b(bana|beni|lütfen|diye|için|saat|bi|hadi|tamam mı|olur mu)\b")


def _sayi(s: str) -> int:
    return int(s) if s.isdigit() else sum(SAYI[k] for k in s.split())


def liste_sorusu(cumle: str) -> bool:
    return bool(LISTE.search(kucuk(cumle)))


def _oncelik(t: str):
    """"20 dakika sonra", "bir buçuk saat sonra" → (dakika, cümlenin kalanı)"""
    for m in ONCE.finditer(t):
        if not re.search(r"(sonra|içinde|lık)\w*$", m[0].strip()):
            continue
        dk = 30 if m["yarim"] else 15 if m["ceyrek"] else _sayi(m["da"]) if m["da"] else \
            _sayi(m["sa"]) * 60 + (30 if m["bucuk"] else 0) + (_sayi(m["da2"]) if m["da2"] else 0)
        return (dk, t[:m.start()] + " " + t[m.end():]) if 0 < dk <= 10080 else None
    return None


def _saatli(t: str, now: datetime):
    gun, dilim = GUN.search(t), DILIM.search(t)
    aday = [m for m in SAAT.finditer(t) if m["m"] or m["b"] or m["ek"] or m["on"]]
    aday = [m for m in aday if m["on"] or m["m"] or not re.match(r"\s*(tane|kişi|lira|kilo|litre|paket|dakika|saat|gün)", t[m.end():])]
    if len(aday) != 1:
        return None
    m = aday[0]
    h, dk = _sayi(m["h"]), int(m["m"] or (30 if m["b"] else 0))
    if h > 23:
        return None
    d, g = (dilim[1] if dilim else ""), (gun[1] if gun else "")
    if h <= 12 and d:
        if d.startswith(("öğleden", "ikindi", "akşam")) or d.startswith("öğle") and h < 6 or d.startswith("gece") and 8 <= h < 12:
            h = h + 12 if h < 12 else h
        elif d.startswith("gece") and h == 12:
            h = 0
    elif h < 12 and not d:
        if g in ("", "bugün"):  # "8'de uyar": sabahın mı akşamın mı, sıradaki hangisiyse
            if (h, dk) <= (now.hour, now.minute) and (h + 12, dk) > (now.hour, now.minute):
                h += 12
        elif 1 <= h < 7:        # "yarın 3'te" gece üç değildir
            h += 12
    kalan = t
    for x in sorted((x for x in (gun, dilim, m) if x), key=lambda x: -x.start()):
        kalan = kalan[:x.start()] + " " + kalan[x.end():]
    return {"gun": {"": "bugün", "yarından sonra": "öbür gün"}.get(g, g), "saat": f"{h:02d}:{dk:02d}"}, kalan


def hatirlatma(cumle: str, now: datetime) -> dict | None:
    """add_reminder aracının argümanları ya da None."""
    t = kucuk(cumle).strip(" .!?")
    if not TETIK.search(t) or len(t.split()) > 24 or liste_sorusu(t):
        return None
    if sonra := _oncelik(t):
        ne_zaman, kalan = {"dakika_sonra": sonra[0]}, sonra[1]
    elif BELIRSIZ.search(t) or not (s := _saatli(t, now)):
        return None
    else:
        ne_zaman, kalan = s
    kalan = DOLGU.sub(" ", TETIK.sub(" ", kalan))
    kalan = re.sub(r"\s+", " ", re.sub(r"\s*[:;,.!?-]+(?=\s|$)|^[\s:;,.!?-]+", " ", kalan)).strip()
    if re.search(r"\b(sonra|içinde|'?d[ea]|'?t[ea])$", kalan) and len(kalan.split()) == 1:
        kalan = ""
    return {"text": kalan or "süre doldu", "ne_zaman": ne_zaman}
