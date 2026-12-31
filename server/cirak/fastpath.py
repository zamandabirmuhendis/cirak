"""Hızlı yol: sık söylenen cihaz komutlarını dil modeline gitmeden, kurallarla çalıştırır (~ms).

Eşleşmeyen ya da belirsiz her şey (zaman ifadesi, uzun cümle, sohbet) modele bırakılır.
"""
import re

from .devices import HEPSI, ISIK, ev, isiklar
from .dil import kucuk

AC = re.compile(r"\b(aç|açar|açsana|açın|açıl|açılsın|yak|yakar|yaksana|yansın|çalıştır)\w*")
KAPAT = re.compile(r"\b(kapat|kapa|kapan|söndür|söndürür|durdur)\w*")
SORU = re.compile(r"(\bmı\b|\bmi\b|\bmu\b|\bmü\b|\?|\bdurum|\bhangi)")
DURUM = re.compile(r"\b(açık|kapalı|yanıyor|yanık|durum|çalışıyor)\w*")
ZAMAN = re.compile(r"(sonra|yarın|akşam|sabah|saat|dakika|\d+[:.]\d+|hatırlat)")
SISTEM = re.compile(r"\b(sistem|sunucu|jetson|bilgisayar|işlemci|ekran kartı)\w*.*\b(nasıl|durum|sıcak|ısı|kaç|iyi mi)|"
                    r"\b(sıcaklı[kğ]\w* kaç|kaç derece(sin)|ısın(dın|ıyor) mu)")
ODA = re.compile(r"\b(oda|dışarı|hava|ev|su|fırın)\w*")
ACIK_NE = re.compile(r"\b(neler|hangileri|hangisi|hangi cihazlar?|ne) (açık|yanıyor)|\baçık (bir şey|kalan|cihaz)\w* (var|kaldı|kalmış) mı")
DOLGU = re.compile(r"\W*(lütfen|hadi|bana|bi|bir|çırak|artık|şimdi|hemen|tüm|bütün|mısın|misin|musun|müsün|\w*(ışı[kğ]|lamba)\w*)\W*")
HAL = re.compile(r"(yorum|[dt][ıiuü]m|ceğim|cağım|ceğiz|cağız)$")
YUMUSAK = {"k": "ğ", "p": "b", "ç": "c", "t": "d"}


def _gecer(ad: str, cumle: str) -> bool:
    """Ad cümlede geçiyor mu? Türkçe ekler ve yumuşama hesaba katılır: ışık → ışığı, dolap → dolabı."""
    ad = kucuk(ad).strip()
    kok = re.escape(ad[:-1]) + f"[{ad[-1]}{YUMUSAK[ad[-1]]}]" if len(ad) > 2 and ad[-1] in YUMUSAK else re.escape(ad)
    return bool(re.search(rf"(?<![\wçğıöşü]){kok}(?:['’]?[a-zçğıöşü]{{0,4}})(?![\wçğıöşü])", cumle))


def cihazlar(cumle: str) -> list[dict]:
    """Cümlede adı geçen cihazlar. "Salon ışığı" ile "ışık" birlikte varsa uzun ad kazanır."""
    t = kucuk(cumle)
    if len(parca := re.split(r"\s+ve\s+|\s*,\s*", t.strip(" ,.!?"))) > 1:  # "ışığı ve fanı aç": biri bile anlaşılmazsa modele bırak
        parca = [p for p in parca if not HAL.search(p)] or parca  # "uyuyorum, her şeyi kapat": ilk parça komut değil
        if len(parca) == 1:
            return cihazlar(parca[0])
        bulunan = [cihazlar(p) for p in parca]
        return list({c["id"]: c for b in bulunan for c in b}.values()) if all(bulunan) else []
    if HEPSI.search(t):
        kapsam = [c for c in ev.liste if c.get("oda") and _gecer(c["oda"], t)] or list(ev.liste)
        return isiklar(kapsam) if re.search(r"\b" + ISIK.pattern, t) else kapsam  # "bütün ışıkları kapat": priz ve monitör açık kalır
    uyan = []
    for c in ev.liste:
        n = max((len(a) for a in ev.adlari(c) if _gecer(a, t)), default=0)
        if n:
            uyan.append((n, c))
    if not uyan:  # "ışığı aç": adı "Tavan" olan ışık da olur; cümlede bilinmeyen bir söz varsa karışma
        isik = [c for c in ev.liste if c.get("tur") == "isik"]
        kalan = [w for w in t.split() if not (DOLGU.fullmatch(w) or AC.match(w) or KAPAT.match(w) or DURUM.match(w) or w.strip("?") in ("mı", ""))]
        if isik and re.search(r"\b" + ISIK.pattern, t):
            oda = [c for c in isik if c.get("oda") and _gecer(c["oda"], t)]
            if oda and all(any(_gecer(c["oda"], w) or w in kucuk(c["oda"]) for c in oda) for w in kalan):
                return oda
            if not kalan:
                return isik
        return []
    kisa = [a for n, c in uyan for a in ev.adlari(c) if _gecer(a, t)]
    # kısa ad, cümledeki daha uzun bir adın parçasıysa sayılmaz
    return [c for n, c in uyan if any(_gecer(a, t) and not any(kucuk(a) != kucuk(b) and kucuk(a) in kucuk(b) for b in kisa)
                                      for a in ev.adlari(c))]


def sistem_sorusu(cumle: str) -> bool:
    """"Sistem nasıl?", "kaç derecesin?" gibi çalıştığı makineyi soran cümleler (hava durumu değil)."""
    t = kucuk(cumle)
    return bool(SISTEM.search(t)) and not ODA.search(t)


def sirali(cumle: str) -> list[dict] | None:
    """"Monitörü aç, ışığı kapat" → [{"liste": [monitör], "on": True}, {"liste": [ışık], "on": False}]. Bir parçası bile anlaşılmazsa None."""
    t = kucuk(cumle).strip(" .!")
    parca = [p for p in re.split(r"\s*[,;]\s*(?:sonra\s+)?|\s+ve\s+", t) if p]
    if len(parca) < 2 or len(t.split()) > 14 or ZAMAN.search(re.sub(r"\bsonra\b", "", t)) or SORU.search(t):
        return None
    isler = []
    for p in parca:
        ac, kapat = bool(AC.search(p)), bool(KAPAT.search(p))
        if ac == kapat or not (liste := cihazlar(p)):
            return None
        isler.append({"liste": liste, "on": ac})
    return isler if len({i["on"] for i in isler}) > 1 else None  # hepsi aynı yöndeyse aşağıdaki kural yeter


def esle(cumle: str):
    """("durum" | "cihazlar", {"liste": [...], "on": bool}) ya da None."""
    t = kucuk(cumle).strip()
    if len(t.split()) > 8 or ZAMAN.search(t):
        return None
    if ACIK_NE.search(t) and ev.liste:
        return "durum", {"liste": list(ev.liste)}
    bulunan = cihazlar(t)
    if not bulunan:
        return None
    if SORU.search(t) and DURUM.search(t) or re.search(r"\bdurum", t):
        return "durum", {"liste": bulunan}
    ac, kapat = bool(AC.search(t)), bool(KAPAT.search(t))
    if ac == kapat:  # ikisi de yok ya da ikisi de var: belirsiz
        return None
    return "cihazlar", {"liste": bulunan, "on": ac}
