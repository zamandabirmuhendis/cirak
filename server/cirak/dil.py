"""Türkçe yardımcıları."""
import re

KELIME = re.compile(r"[^\W_]+(?:['’][^\W_]+)?")


def kucuk(s: str) -> str:
    return s.replace("I", "ı").replace("İ", "i").lower()


def buyuk_bas(s: str) -> str:
    return ({"i": "İ", "ı": "I"}.get(s[:1], s[:1].upper()) + s[1:]) if s else s


def sade(s: str) -> str:
    """Karşılaştırma için: küçük harf ve şapkasız, noktasız harfler."""
    return kucuk(s).translate(str.maketrans("ıiüöşçğâîû", "iiuoscgaiu"))


def kok(s: str) -> str:
    """Yumuşamayı geri alır ki "ışık", "salon ışığı" içinde bulunabilsin."""
    return kucuk(s).replace("ğ", "k")


def sirala(adlar: list[str]) -> str:
    """["ışık", "fan", "priz"] → "ışık, fan ve priz" """
    return adlar[0] if len(adlar) == 1 else ", ".join(adlar[:-1]) + " ve " + adlar[-1] if adlar else ""


def _uzaklik(a: str, b: str) -> int:
    d = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        p, d[0] = d[0], i
        for j, y in enumerate(b, 1):
            p, d[j] = d[j], min(d[j] + 1, d[j - 1] + 1, p + (x != y))
    return d[-1]


def ayikla(yazi: str, soz: str) -> tuple[bool, str]:
    """(uyandı mı, sözden sonra kalan). "Çırak, ışığı aç" → (True, "ışığı aç"). Söz ilk iki kelimede aranır: "hey Çırak"."""
    hedef = re.sub(r"[^a-z0-9]", "", sade(soz))
    kelime = list(KELIME.finditer(yazi))
    n = len(KELIME.findall(soz)) or 1
    en_iyi = (0.0, 0)
    for bas in (0, 1):
        for kac in {n, n + 1, max(1, n - 1)}:  # Whisper sözü bölebilir ya da birleştirebilir
            grup = kelime[bas:bas + kac]
            if len(grup) < kac:
                continue
            aday = "".join(re.sub(r"[^a-z0-9]", "", sade(re.split("['’]", k[0])[0])) for k in grup)
            bozuk = grup[0][0][0] in "ğĞ"  # Türkçede ğ ile başlayan söz yoktur; Whisper ilk harfi çözememiş demektir
            if not hedef or not aday or (aday[0] != hedef[0] and not bozuk):  # ilk ses aynı olmalı: "bırak" çırak değildir
                continue
            benzer = 1 - _uzaklik(aday, hedef) / max(len(hedef), len(aday))
            if benzer > en_iyi[0]:
                en_iyi = (benzer, grup[-1].end())
    if en_iyi[0] < 0.78:
        return False, ""
    kalan = re.sub(r"^[\s.,!?;:…-]+", "", yazi[en_iyi[1]:]).strip()
    return True, kalan if len(re.findall(r"\w", kalan)) > 2 else ""
