"""Hatırlatma cümlelerini kuralla çözer: "yarın akşam 7'de faturayı hatırlat", "20 dakika sonra uyar: ocak", "cuma akşamı yedide".

Yalnız açık cümleler alınır; anlaşılmayan ya da belirsiz olan ("3 Ocak'ta", "sekize çeyrek kala") modele bırakılır. Küçük modeller
günü ve saati uydurabiliyor: modelin verdiği zaman cümleyle çelişiyorsa ya da cümlede saat yoksa hatırlatma kurulmaz, kullanıcıya
sorulur (soru, tamamla).
"""
import re
from datetime import datetime, timedelta

from .dil import kucuk

SAYI = {"bir": 1, "iki": 2, "üç": 3, "dört": 4, "dörd": 4, "beş": 5, "altı": 6, "yedi": 7, "sekiz": 8, "dokuz": 9, "on": 10,
        "yirmi": 20, "otuz": 30, "kırk": 40, "elli": 50, "çeyrek": 15}
_BIRLER = "bir|iki|üç|dört|beş|altı|yedi|sekiz|dokuz"
_S = rf"(?:\d{{1,3}}|(?:(?:on|yirmi|otuz|kırk|elli)\s+)?(?:{_BIRLER})|on|yirmi|otuz|kırk|elli)"
TETIK = re.compile(r"\b(hatırlat(?:sana|ır mısın|abilir misin)?|uyar(?:sana|ır mısın|abilir misin)?|haber ver(?:sene|ir misin)?|"
                   r"(?:alarm|hatırlatıcı|hatırlatma) (?:kur|ekle)(?:sana|ar mısın|r musun)?)\b")
LISTE = re.compile(r"\bhatırlat(?:ma|ıcı)\w*\b.*\b(ne|neler|nedir|var|göster|listele|say|oku)\b|\b(?:ne|neyi|neleri|neler) hatırlatacak")
ONCE = re.compile(rf"\b(?:(?P<sa>{_S})(?P<bucuk> buçuk)? saat(?: (?P<da2>{_S}) (?:dakika|dakka|dk))?|(?P<yarim>yarım saat)|"
                  rf"(?P<ceyrek>çeyrek saat|on beş dakika)|(?P<da>{_S}) (?:dakika|dakka|dk))(?:lık|ya|ye|e)? ?(?:sonra(?:sına|ya)?|içinde)?\b")

GUNLER = {"bugün": 0, "yarın": 1, "öbür gün": 2}
HAFTA = ["pazartesi", "salı", "çarşamba", "perşembe", "cuma", "cumartesi", "pazar"]
AYLAR = ["ocak", "şubat", "mart", "nisan", "mayıs", "haziran", "temmuz", "ağustos", "eylül", "ekim", "kasım", "aralık"]
GUN = re.compile(r"\b(bugün|yarın değil,? öbür gün|yarından sonra(?:ki gün)?|yarın|öbür gün)\b")
# "pazara" gün sayılmaz: "pazara gitmeyi hatırlat" çarşı pazardır
GUN_ADI = re.compile(r"\b(?P<hafta>(?:haftaya|(?:gelecek|önümüzdeki) hafta) )?(?P<on>(?:bu|önümüzdeki|gelecek) )?"
                     r"(?:(?P<ad>pazartesi|salı|çarşamba|perşembe|cumartesi|cuma)(?:['’]?y[ae])?|(?P<pazar>pazar))(?: günü(?:ne)?)?\b")
DILIM = re.compile(r"\b(?:bu )?(sabah(?:leyin|ı)?|öğleden sonra(?:sı)?|öğle(?:n|yin|ni)?|ikindi(?:de|n|si)?|akşam(?:üstü|leyin|ı)?|"
                   r"gece(?:leyin|si)?)\b")
SAAT = re.compile(rf"\b(?P<on>saat )?(?P<h>{_S})(?:[:.](?P<m>[0-5]\d)|(?P<b> buçuk)|"
                  rf" (?P<ms>[0-5]\d|(?:on|yirmi|otuz|kırk|elli)(?: (?:{_BIRLER}))?))?(?P<ek>['’]? ?(?:de|da|te|ta|e|a|ye|ya))?\b")
BIRIM = re.compile(r"\s*(tane|kişi|lira|kilo|litre|paket|dakika|dakka|saat|gün|hafta)")
KALA = re.compile(rf"\b({_S}|dörd)['’]?y?[eaıiuü] (çeyrek|{_S}) (kala|var|geçe|geçiyor)\b")
TARIH = re.compile(rf"\b(?P<g>{_S}) (?P<ay>{'|'.join(AYLAR)})\w*|\bayın (?P<g2>{_S})\w*(?:['’]\w+)?")
GUN_SONRA = re.compile(rf"\b({_S}) (gün|hafta) sonra(?:sına|ya)?\b")
BELIRSIZ_GUN = re.compile(rf"{TARIH.pattern}|{GUN_SONRA.pattern}|\b(?:haftaya|hafta|ay|ayın|her|ertesi|günleri|pazarları|{'|'.join(HAFTA)}|"
                          r"(?:pazartesi|salı|çarşamba|perşembe|cumartesi|cuma)(?:l[ae]r[ıi]|d[ae]n|n[ıi]n|y[ıi]))\b")
BIRAZDAN = re.compile(r"\b(birazdan|(?:az|biraz) sonra)\b")  # dakikasını model seçebilir
BELIRSIZ_SAAT = re.compile(r"\b(geçe|kala|geçiyor)\b")
DOLGU = re.compile(r"\b(bana|beni|lütfen|diye|için|saat|bi|hadi|tamam mı|olur mu)\b")
SOZSUZ = "süre doldu"
HARFSIZ = {"yarin": "yarın", "bugun": "bugün", "obur gun": "öbür gün", "sali": "salı", "carsamba": "çarşamba", "persembe": "perşembe",
           "aksam": "akşam", "ogle": "öğle", "yarim": "yarım", "ceyrek": "çeyrek", "bucuk": "buçuk", "ıki": "iki", "uc": "üç", "dort": "dört",
           "bes": "beş", "alti": "altı", "kirk": "kırk"}
_HARFSIZ = re.compile(rf"\b(?:{'|'.join(HARFSIZ)})(?=(?:y?[ae]|[dt][ae]|den|n)?\b)")


def _duz(cumle: str) -> str:
    """Küçük harf; "persembe", "yarim saat" gibi Türkçe harfsiz yazılan zamanlar da tanınsın."""
    return _HARFSIZ.sub(lambda m: HARFSIZ[m[0]], kucuk(cumle))


def _sayi(s: str) -> int:
    return int(s) if s.isdigit() else sum(SAYI[k] for k in s.split())


def _sil(t: str, *parcalar) -> str:
    """Eşleşen yerleri aynı uzunlukta boşlukla değiştirir; kalan sözlerin yeri kaymaz."""
    for m in parcalar:
        t = t[:m.start()] + " " * (m.end() - m.start()) + t[m.end():]
    return t


def liste_sorusu(cumle: str) -> bool:
    return bool(LISTE.search(kucuk(cumle)))


# ---------------- gün ----------------

def _gun_farki(gun: str, now: datetime, gecti: bool) -> int:
    """Kaç gün sonra? gecti: o saat bugün geçti. "haftaya salı" gelecek haftanın salısıdır."""
    if gun in GUNLER:
        return GUNLER[gun] or int(gecti)
    i, bugun = HAFTA.index(gun.removeprefix("haftaya ")), now.weekday()
    if gun.startswith("haftaya "):
        n = 7 - bugun + i
        return n + 7 if n == 1 else n  # pazar günü söylenen "haftaya pazartesi" yarın değildir
    return (i - bugun) % 7 or (7 if gecti else 0)


def _gun_sozu(m: re.Match, now: datetime) -> str | None:
    """Eşleşmeden "gun" alanı: "yarın", "cuma", "haftaya salı". None: belirsiz."""
    if m.re is GUN:
        return m[1] if m[1] in ("bugün", "yarın") else "öbür gün"
    ad = m["ad"] or m["pazar"]
    n, on = (HAFTA.index(ad) - now.weekday()) % 7, (m["on"] or "").strip()
    if m["hafta"] or on in ("önümüzdeki", "gelecek") and n == 0:
        return "haftaya " + ad
    if on == "gelecek" and HAFTA.index(ad) > now.weekday():  # bu haftaki de olabilir, gelecek haftaki de
        return None
    return ad


def vakit(ne_zaman: dict, now: datetime) -> datetime:
    """add_reminder'ın "ne_zaman" alanından tam zaman."""
    if "dakika_sonra" in ne_zaman:
        return now + timedelta(minutes=int(ne_zaman["dakika_sonra"]))
    h, m = map(int, ne_zaman["saat"].split(":"))
    v = now.replace(hour=h, minute=m, second=0, microsecond=0)
    return v + timedelta(days=_gun_farki(ne_zaman["gun"], now, v < now))


# ---------------- kural ----------------

def _dakika(m: re.Match) -> int:
    return 30 if m["yarim"] else 15 if m["ceyrek"] else _sayi(m["da"]) if m["da"] else \
        _sayi(m["sa"]) * 60 + (30 if m["bucuk"] else 0) + (_sayi(m["da2"]) if m["da2"] else 0)


def _oncelik(t: str):
    """"20 dakika sonra", "bir buçuk saat sonra" → (dakika, cümlenin kalanı)"""
    for m in ONCE.finditer(t):
        if not re.search(r"(sonra|içinde|lık)\w*$", m[0].strip()):
            continue
        dk = _dakika(m)
        return (dk, t[:m.start()] + " " + t[m.end():]) if 0 < dk <= 10080 else None
    return None


def _saat_adaylari(t: str) -> list[re.Match]:
    """Saat olduğu belli sayılar: "saat 9", "9'da", "9:30", "dokuz buçuk"."""
    aday = [m for m in SAAT.finditer(t) if m["m"] or m["b"] or m["ek"] or m["on"]]
    return [m for m in aday if m["on"] or m["m"] or not BIRIM.match(t[m.end():])]


def _saat_dk(m: re.Match) -> tuple[int, int]:
    return _sayi(m["h"]), int(m["m"] or (30 if m["b"] else _sayi(m["ms"]) if m["ms"] else 0))


def _saatli(t: str, now: datetime):
    gunler = [*GUN.finditer(t), *GUN_ADI.finditer(t)]
    g = _gun_sozu(gunler[0], now) if len(gunler) == 1 else None
    if gunler and not g:
        return None
    t = _sil(t, *gunler)
    dilim, aday = DILIM.search(t), _saat_adaylari(t)
    if BELIRSIZ_GUN.search(t) or BELIRSIZ_SAAT.search(t) or len(aday) != 1:
        return None
    m = aday[0]
    h, dk = _saat_dk(m)
    if h > 23 or m["ms"] and not m["ek"]:
        return None
    d = dilim[1] if dilim else ""
    if h <= 12 and d:
        if d.startswith(("öğleden", "ikindi", "akşam")) or d.startswith("öğle") and h < 6 or d.startswith("gece") and 8 <= h < 12:
            h = h + 12 if h < 12 else h
        elif d.startswith("gece") and h == 12:
            h = 0
    elif h < 12 and not d:
        if g in (None, "bugün"):  # "8'de uyar": sabahın mı akşamın mı, sıradaki hangisiyse
            if (h, dk) <= (now.hour, now.minute) and (h + 12, dk) > (now.hour, now.minute):
                h += 12
        elif 1 <= h < 7:        # "yarın 3'te" gece üç değildir
            h += 12
    if d.startswith("gece") and h < 6 and g and g not in GUNLER:  # "cuma gecesi 1'de" takvimde cumartesidir
        if g.startswith("haftaya"):
            return None
        g = HAFTA[(HAFTA.index(g) + 1) % 7]
    return {"gun": g or "bugün", "saat": f"{h:02d}:{dk:02d}"}, _sil(t, m, *([dilim] if dilim else []))


def hatirlatma(cumle: str, now: datetime) -> dict | None:
    """add_reminder aracının argümanları ya da None."""
    t = _duz(cumle).strip(" .!?")
    if not TETIK.search(t) or len(t.split()) > 24 or liste_sorusu(t):
        return None
    if sonra := _oncelik(t):
        ne_zaman, kalan = {"dakika_sonra": sonra[0]}, sonra[1]
    elif s := _saatli(t, now):
        ne_zaman, kalan = s
    else:
        return None
    kalan = DOLGU.sub(" ", TETIK.sub(" ", kalan))
    kalan = re.sub(r"\s+", " ", re.sub(r"\s*[:;,.!?-]+(?=\s|$)|^[\s:;,.!?-]+", " ", kalan)).strip()
    if re.search(r"\b(sonra|içinde|'?d[ea]|'?t[ea])$", kalan) and len(kalan.split()) == 1:
        kalan = ""
    return {"text": kalan or SOZSUZ, "ne_zaman": ne_zaman}


# ---------------- modelin verdiği zamanı denetleme ----------------

DILIM_SAATI = {"sabah": range(4, 12), "öğled": range(12, 19), "öğle": range(11, 16), "ikind": range(13, 19), "akşam": range(16, 24),
               "gece": (*range(19, 24), *range(6))}


def _yakin(a: datetime, b: datetime) -> bool:
    return abs(a - b) <= timedelta(minutes=5)


def _gun_uyuyor(t: str, v: datetime, now: datetime) -> bool:
    farklar, tarihler = set(), []
    for m in GUN_ADI.finditer(t):
        g = _gun_sozu(m, now)
        farklar |= {_gun_farki(g, now, False), _gun_farki(g, now, True)} if g else {-1}
    ad_var = bool(farklar)
    farklar |= {GUNLER[_gun_sozu(m, now)] for m in GUN.finditer(t)}
    farklar |= {_sayi(m[1]) * (7 if m[2] == "hafta" else 1) for m in GUN_SONRA.finditer(t)}
    if re.search(r"\bbu (?:sabah|akşam|gece)\b", t):
        farklar.add(0)
    if not ad_var and re.search(r"\bhaftaya\b", t):  # "haftaya bugün"
        farklar = {n + 7 for n in farklar or {0}}
    if re.search(r"\bhafta sonu", t):
        farklar |= {(5 - now.weekday()) % 7, (6 - now.weekday()) % 7}
    for m in TARIH.finditer(t):
        tarihler.append((_sayi(m["g"] or m["g2"]), AYLAR.index(m["ay"]) + 1 if m["ay"] else v.month))
    n = (v.date() - now.date()).days
    gece = v.hour < 6 and "gece" in t  # "cuma gecesi 1'de" takvimde ertesi gündür
    return not (farklar or tarihler) or n in farklar or gece and n - 1 in farklar or (v.day, v.month) in tarihler


def _saat_sozleri(t: str) -> tuple[list[int], list[tuple[int, int]], bool]:
    """(süreler, saatler, kesin mi). Kesin değilse saatler eki olmayan sayılardır: "cumartesi on bir annemi ara diye hatırlat"."""
    sureler = [*ONCE.finditer(t)]
    t = _sil(t, *sureler, *GUN_SONRA.finditer(t), *TARIH.finditer(t))
    saatler = [(_sayi(m[1]), _sayi(m[2]) * (-1 if m[3] in ("kala", "var") else 1)) for m in KALA.finditer(t)] or \
        [_saat_dk(m) for m in _saat_adaylari(t)]
    kesin = bool(sureler or saatler)
    if not kesin:  # "bir" çoğunlukla sayı değildir: "bir ekmek"
        saatler = [_saat_dk(m) for m in SAAT.finditer(t) if m["h"] != "bir" and _sayi(m["h"]) < 24 and not BIRIM.match(t[m.end():])]
    return [_dakika(m) for m in sureler], saatler, kesin


def _saat_uyuyor(t: str, v: datetime, now: datetime) -> bool:
    sureler, saatler, _ = _saat_sozleri(t)
    if any(_yakin(v, now + timedelta(minutes=dk)) for dk in sureler):
        return True
    if sureler and not saatler:
        return False
    dk = v.hour * 60 + v.minute
    tur = lambda h: 720 if h <= 12 else 1440  # noqa: E731  ("sekiz" sabah da akşam da olabilir, 20 olamaz)
    if saatler and not any((dk - h * 60 - ek + 2) % tur(h) <= 4 for h, ek in saatler):
        return False
    d = DILIM.search(t)
    return not d or v.hour in next(s for ad, s in DILIM_SAATI.items() if d[1].startswith(ad))


def uyusuyor(cumle: str, v: datetime, now: datetime) -> bool:
    """Modelin verdiği zaman cümledeki gün, saat ve süreyle çelişmiyor mu? Cümlede bunlar yoksa çelişki de yoktur."""
    t = _duz(cumle)
    return _gun_uyuyor(t, v, now) and _saat_uyuyor(t, v, now)


def soru(cumle: str, v: datetime, now: datetime) -> str:
    """Modelin verdiği zaman kurulabilir mi? "": evet. Değilse sorulacak şey: "saat" (gün belli, saat söylenmemiş), "zaman" (ikisi de
    söylenmemiş), "celiski" (saat söylenmiş ama model başka zaman vermiş). Modelin uydurduğu saat kurulmaz."""
    t = _duz(cumle)
    _, saatler, kesin = _saat_sozleri(t)
    gun_sonra = any(_yakin(v, now + timedelta(days=_sayi(m[1]) * (7 if m[2] == "hafta" else 1))) for m in GUN_SONRA.finditer(t))
    if (kesin or saatler or gun_sonra or BIRAZDAN.search(t)) and uyusuyor(cumle, v, now):
        return ""
    if kesin:
        return "celiski"
    gunler = [*GUN.finditer(t), *GUN_ADI.finditer(t)]
    return "saat" if (gunler or DILIM.search(t)) and not BELIRSIZ_GUN.search(_sil(t, *gunler)) else "zaman"


def zaman_sozu(cumle: str) -> bool:
    """Cümlede gün, saat ya da süre geçiyor mu? Zaman sorusuna cevap mı, yoksa konu mu değişti, buradan anlaşılır."""
    t = _duz(cumle)
    return any(rx.search(t) for rx in (GUN, GUN_ADI, BELIRSIZ_GUN, DILIM, SAAT, ONCE, BIRAZDAN))


def gun_cevabi(cevap: str) -> bool:
    """"Ne zaman?" sorusuna yalnız gün söylendi: "yarın", "cumartesi günü"."""
    t = _duz(cevap).strip(" .,!?")
    return bool(GUN.fullmatch(t) or GUN_ADI.fullmatch(t))


def tamamla(ilk: str, cevap: str, now: datetime) -> dict | None:
    """"Hangi gün, saat kaçta?" sorusuna verilen kısa cevaptan "ne_zaman". Gün söylenmediyse ilk cümledeki gün geçerlidir."""
    c, ilk = re.sub(r"\b(evet|tamam|olsun|kur|gibi|civarı|hatırlat\w*)\b", " ", _duz(cevap)).strip(" .,!?"), _duz(ilk)
    if not (_oncelik(c) or GUN.search(c) or GUN_ADI.search(c) or BELIRSIZ_GUN.search(c) or re.search(r"\bbu (?:sabah|akşam|gece)\b", c)):
        gun = min((m for rx in (GUN_ADI, GUN, BELIRSIZ_GUN) if (m := rx.search(ilk))), key=lambda m: m.start(), default=None)
        dilim = None if DILIM.search(c) else DILIM.search(ilk)
        c = " ".join([gun[0] if gun else "", dilim[1] if dilim else "", c])
    c = re.sub(rf"\b{_S}$", r"\g<0>'da", c)  # "saat kaçta?" → "dokuz"
    a = hatirlatma(c + " hatırlat", now)
    return a["ne_zaman"] if a and a["text"] == SOZSUZ else None
