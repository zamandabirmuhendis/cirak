"""Hatırlama ve not alma cümlelerini kuralla çözer: "bunu hatırla: kedimin adı Pamuk", "2 litre su içtim, kaydet".

Bunlar modele bırakılmaz: bazı modeller aracı çağırmadan "aklımda" diyor ve bilgi hiçbir yere yazılmıyor. Kullanıcı buna güvenir.
Yalnız açık cümleler alınır; gerisi modele gider ve orada denetlenir (bos_soz).
"""
import re

from .dil import buyuk_bas, kucuk

_BU = r"(?:(?:bunu|şunu|bunları|şunları) )?"
_BILGI = rf"{_BU}(?:hatırla|unutma|aklında (?:tut|olsun|kalsın))"
_NOT = rf"{_BU}(?:not (?:al|et|düş)|kaydet|günlüğe yaz)"
BASTA = re.compile(rf"^(?:lütfen )?(?:(?P<bilgi>{_BILGI})|(?P<not>{_NOT}))(?: ki| bunu| şunu)?\s*[:,.;–-]*\s+(?P<ne>.+)$")
SONDA = re.compile(rf"^(?P<ne>.+?)\s*[:,.;–-]*\s+(?:(?P<bilgi>{_BILGI})|(?P<not>{_NOT}))(?: lütfen)?$")
# zamanı olan söz hatırlatmadır; "çöpü çıkarmayı unutma" ise bilgi değil, bir iştir
ZAMANLI = re.compile(r"\b(yarın|bugün|bu (?:akşam|gece|sabah|hafta)|öbür gün|haftaya|saat|sonra|\d{1,2}[:.]\d\d)\b|['’](?:de|da|te|ta)\b")
IS = re.compile(r"m[ae]y[ıi]$")

# "aklımda tutacağım", "kaydettim", "not aldım", "kapattım" gibi, yapılmış bir işi bildiren sözler
SOZ = re.compile(r"\b(aklımda(?: tut\w*)?|unutmam|unutmayacağım|hatırlayacağım|kaydett\w*|kaydedildi|not (?:aldım|ettim|alındı|düştüm)|"
                 r"hatırlatacağım|kurdum|(?:açtım|kapattım|yaktım|söndürdüm))\b")
# cihazla ilgili, yapılmış gibi anlatılan iş: "ışıklar açıldı", "ekran parlaklığını yüzde 50'ye düşürdüm"
_ESYA = r"ışı[kğ]|lamba|priz|monitör|ekran|televizyon|parlakl[ıi][kğ]|klima|vantilatör|perde|ısıtıcı|kombi|kapı"
_OLDU = (r"aç(?:tım|tık|ıldı)|kapa(?:ttım|ttık|ndı|tıldı)|yak(?:tım|tık|ıldı)|söndür(?:düm|dük|üldü)|söndü|düşür(?:düm|dük|üldü)|kıs(?:tım|tık|ıldı)|"
         r"yükselt(?:tim|ildi)|artır(?:dım|ıldı)|azalt(?:tım|ıldı)|ayarla(?:dım|ndı)|çalıştır(?:dım|ıldı)|durdur(?:dum|uldu)|kilitle(?:dim|ndi)")
SORU = re.compile(r"\?|\b(?:ne yaptın|mı|mi|mu|mü|neden|niye|anlat|hikaye|hikâye|masal|şiir|fıkra)\b")
ISTEK = re.compile(r"hatırla|unutma|aklında|not (?:al|et|düş)|kaydet|günlüğe|uyar|kapat|söndür|\baç|\byak")


def coz(cumle: str) -> tuple[str, dict] | None:
    """(araç adı, argümanlar) ya da None."""
    asil = cumle.strip(" .!")
    t = kucuk(asil)
    if "?" in t or len(t) != len(asil):
        return None
    m = BASTA.match(t) or SONDA.match(t)
    if not m:
        return None
    ne = asil[slice(*m.span("ne"))].strip(" ,;:")
    if m["bilgi"]:
        if len(ne.split()) < 3 or ZAMANLI.search(kucuk(ne)) or IS.search(kucuk(ne)):
            return None
        return "remember", {"bilgi": buyuk_bas(ne) + "."}
    return ("log_activity", {"kind": "not", "note": ne}) if ne else None


def bos_is(cumle: str, cevap: str, adlar: list[str] = ()) -> bool:
    """Model araç çağırmadan "ışıkları açtım" gibi bir şey dedi mi? Soru ve hikâye sayılmaz."""
    c = kucuk(cevap)
    if len(c) > 160 or SORU.search(kucuk(cumle)):
        return False
    esya = "|".join([_ESYA, *(re.escape(kucuk(a).strip()) for a in adlar if len(a.strip()) > 2)])
    return bool(re.search(rf"\b(?:{esya})[^.!?]{{0,40}}?\b(?:{_OLDU})\b", c))


def bos_soz(cumle: str, cevap: str) -> bool:
    """Kullanıcı bir iş istedi, model araç çağırmadan "yaptım" dedi mi?"""
    t = kucuk(cumle)
    return bool(ISTEK.search(t) and SOZ.search(kucuk(cevap)) and not re.search(r"\b(beni|bizi) unutma", t))
