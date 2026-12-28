"""Belgelerdeki örnekler gerçekten çalışsın; iç bağlantılar bir yere çıksın."""
import re
from pathlib import Path

import pytest

from cirak.devices.base import Surucu
from cirak.eklenti import Eklenti

KOK = Path(__file__).resolve().parents[2]
BELGELER = [*KOK.glob("*.md"), *KOK.glob("docs/*.md"), KOK / "training" / "voice" / "README.md"]


def ornekler(yol: str) -> list[Eklenti]:
    """Belgedeki python parçalarını sırayla çalıştırır, içinde tanımlanan eklentileri verir."""
    ortam, bulunan = {}, []
    for kod in re.findall(r"```python\n(.*?)```", (KOK / yol).read_text(encoding="utf-8"), re.S):
        exec(compile(kod, yol, "exec"), ortam)
        if ortam["e"] not in bulunan:
            bulunan.append(ortam["e"])
    return bulunan


def cevap(eklentiler, cumle):
    return next((f(m) for e in eklentiler for rx, f in e._kaliplar if (m := rx.search(cumle))), None)


def test_readme_ornegi():
    assert cevap(ornekler("README.md"), "zar at") in [f"{i} geldi." for i in range(1, 7)]


def test_eklenti_belgesi():
    e = ornekler("docs/eklenti-yazma.md")
    assert cevap(e, "100 derece kaç fahrenhayt") == "212 fahrenhayt."
    assert cevap(e, "bugün hangi dersler var") == " için günlük programa bakıyorum."
    assert cevap(e, "kaç bardak su içtim") == "0 bardak."
    arac = e[0]._araclar[0]
    assert arac.ad == "bitki_sula" and arac.ipucu.search("menekşeye su verdim")
    assert arac.calistir({"bitki": "menekşe"}, None) == "menekşe sulandı, not ettim."


def test_surucu_belgesi(monkeypatch):
    S = ornekler("docs/cihaz-surucusu.md")[0]._suruculer[0]
    assert issubclass(S, Surucu)
    giden = []

    class R:
        raise_for_status = staticmethod(lambda: None)
        json = staticmethod(lambda: {"acik": True})
    monkeypatch.setattr("requests.post", lambda u, **k: giden.append((u, k["json"])) or R)
    monkeypatch.setattr("requests.get", lambda u, **k: R)
    s = S({"ip": "192.168.1.70"})
    s.yaz(True)
    assert giden == [("http://192.168.1.70/lamba", {"acik": True})] and s.oku() is True


def _capa(baslik: str) -> str:
    return re.sub(r"[^\w\- ]", "", baslik.lower()).strip().replace(" ", "-")


@pytest.mark.parametrize("f", BELGELER, ids=lambda f: str(f.relative_to(KOK)))
def test_baglantilar(f):
    yazi = f.read_text(encoding="utf-8")
    for hedef in re.findall(r"\]\(([^)\s]+)\)|(?:src|href)=\"([^\"]+)\"", yazi):
        hedef = hedef[0] or hedef[1]
        if re.match(r"https?://|mailto:", hedef):
            continue
        yol, _, capa = hedef.partition("#")
        dosya = (f.parent / yol).resolve() if yol else f
        assert dosya.exists(), f"{f.name}: {hedef}"
        if capa and dosya.suffix == ".md":
            assert capa in [_capa(b) for b in re.findall(r"^#+ (.+)$", dosya.read_text(encoding="utf-8"), re.M)], f"{f.name}: {hedef}"
