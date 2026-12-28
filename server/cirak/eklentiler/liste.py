"""Alışveriş listesi: "listeye süt ekle", "listede ne var", "sütü listeden çıkar", "listeyi temizle"."""
import json
import re

from cirak import dil
from cirak.eklenti import Eklenti

e = Eklenti("liste", "Alışveriş listesi", "Alacaklarını söyle, aklında tutsun.",
            ornekler=["listeye süt ve ekmek ekle", "listede ne var?", "listeden sütü çıkar", "listeyi temizle"])


def _oku() -> list[str]:
    f = e.klasor / "liste.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else []


def _yaz(x: list[str]):
    (e.klasor / "liste.json").write_text(json.dumps(x, ensure_ascii=False), encoding="utf-8")


def _bol(s: str) -> list[str]:
    return [p for p in (re.sub(r"^(bir de|bir)\s+", "", x.strip(" .,!?")) for x in re.split(r",|\s+ve\s+|\s+ile\s+", s)) if p]


@e.kalip(r"\b(?:alışveriş )?listesine? (.+?) (?:ekle|yaz)|\blisteye (.+?) (?:ekle|yaz)|^(?:çırak,? )?(.+?)[yn]?[ıiuü]? listeye (?:ekle|yaz)")
def ekle(m):
    yeni, var = _bol(next(g for g in m.groups() if g)), _oku()
    yeni = [x for x in yeni if x not in var]
    _yaz(var + yeni)
    return f"{dil.buyuk_bas(dil.sirala(yeni))} listeye eklendi." if yeni else "Zaten listede var."


@e.kalip(r"\bliste(?:mde|de|sinde) (?:ne|neler)\b|\blisteyi oku|\bne alacaktım|\bneler alacaktım")
def oku(m):
    var = _oku()
    return f"Listede {dil.sirala(var)} var." if var else "Liste boş."


@e.kalip(r"\blisteden (.+?) (?:çıkar|sil)|^(?:çırak,? )?(.+?) listeden (?:çıkar|sil)")
def cikar(m):
    var, istenen = _oku(), _bol(next(g for g in m.groups() if g))
    # "sütü", "ekmeği": ek almış söz listedekiyle başlıyorsa odur (k→ğ yumuşaması dahil)
    giden = [v for v in var for i in istenen if i.startswith(v) or i.startswith(v[:-1] + {"k": "ğ", "p": "b", "ç": "c", "t": "d"}.get(v[-1], v[-1]))]
    if not giden:
        return "Onu listede bulamadım."
    _yaz([v for v in var if v not in giden])
    return f"{dil.buyuk_bas(dil.sirala(giden))} listeden çıktı."


@e.kalip(r"\blisteyi (?:temizle|boşalt|sil)")
def temizle(m):
    _yaz([])
    return "Liste temizlendi."
