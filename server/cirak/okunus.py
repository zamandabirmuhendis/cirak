"""Yazıyı sesli okumaya hazırlar: "yarın 09:00" → "yarın saat dokuz". Ekrandaki yazı değişmez, yalnız sese giden değişir.

Ses motorları "09:00"ı "dokuz sıfır sıfır" okuyor. Başa "saat" eklenir, çünkü "yarın on üç fatura" sayı gibi anlaşılır.
Cihazın kendi sesi için aynısı clients/web/js/okunus.js içindedir; biri değişirse öteki de değişir (test_ses.py karşılaştırır).
"""
import re

BIRLER = ["", "bir", "iki", "üç", "dört", "beş", "altı", "yedi", "sekiz", "dokuz"]
ONLAR = ["", "on", "yirmi", "otuz", "kırk", "elli"]
_H = "a-zçğıöşüâîûA-ZÇĞİÖŞÜ"
# "18:42", "saat 9:30", "21:00'de"; noktalı yazım yalnız saat olduğu belliyse: "saat 23.00", "18.30'da" (3.50 lira değil)
SAAT = re.compile(rf"(^|[^\d:.,/{_H}])(saat[{_H}]*\s+)?([01]?\d|2[0-4])([:.])([0-5]\d)(?![\d:]|[.,/]\d)"
                  rf"(?:['’]?([dt][ae](?:n|ki)?|y?[aeıiuü])(?![{_H}]))?", re.I)
DAR = {"a": "ı", "ı": "ı", "e": "i", "i": "i", "o": "u", "u": "u", "ö": "ü", "ü": "ü"}


def _sayi(n: int) -> str:
    return f"{ONLAR[n // 10]} {BIRLER[n % 10]}".strip()


def _saat(h: int, dk: int) -> str:
    """9, 30 → "dokuz buçuk". Gece yarısı "sıfır sıfır"dır: "yarın gece on iki" ertesi gece sanılır."""
    s = _sayi(h) if h else "sıfır sıfır"
    if not dk:
        return s
    return s + (" buçuk" if dk == 30 and h else f" sıfır {_sayi(dk)}" if dk < 10 else f" {_sayi(dk)}")


def _ekle(s: str, ek: str) -> str:
    """Eki okunan söze uydurur: 09:30'da → dokuz buçukta, 14:00'e → on dörde."""
    ek, unlu = ek.lower(), re.findall("[aeıioöuü]", s)[-1]
    genis = "a" if unlu in "aıou" else "e"
    if ek[0] in "dt":
        return s + ("t" if s[-1] in "fstkçşhp" else "d") + genis + ek[2:]
    s = re.sub("buçuk$", "buçuğ", re.sub("dört$", "dörd", s))
    return s + ("y" if s[-1] in "aeıiuü" else "") + (genis if ek[-1] in "ae" else DAR[unlu])


def _cevir(m: re.Match) -> str:
    bas, saat, h, ayrac, dk, ek = m.groups()
    if ayrac == "." and not (saat or ek and ek[0] in "dtDT"):
        return m[0]
    s = _saat(int(h), int(dk))
    return bas + (saat or ("" if bas in ("-", "–") else "saat ")) + (_ekle(s, ek) if ek else s)


def okunus(yazi: str) -> str:
    return SAAT.sub(_cevir, yazi)
