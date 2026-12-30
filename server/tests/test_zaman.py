from datetime import datetime

import pytest

from cirak import zaman

AKSAM = datetime(2026, 12, 28, 20, 30)
SABAH = datetime(2026, 12, 28, 7, 15)


@pytest.mark.parametrize("cumle, zaman_, yazi", [
    ("yarın akşam 7'de faturayı hatırlat", {"gun": "yarın", "saat": "19:00"}, "faturayı"),
    ("yarın 9da beni uyar: fatura", {"gun": "yarın", "saat": "09:00"}, "fatura"),
    ("Yarın 9'da beni uyar: fatura", {"gun": "yarın", "saat": "09:00"}, "fatura"),
    ("yarın 3'te dişçiyi hatırlat", {"gun": "yarın", "saat": "15:00"}, "dişçiyi"),
    ("20 dakika sonra ocağa bak diye hatırlat", {"dakika_sonra": 20}, "ocağa bak"),
    ("yarım saat sonra çayı hatırlat", {"dakika_sonra": 30}, "çayı"),
    ("bir buçuk saat sonra beni uyar", {"dakika_sonra": 90}, "süre doldu"),
    ("yirmi beş dakika sonra fırını kapat diye uyar", {"dakika_sonra": 25}, "fırını kapat"),
    ("1 saat 20 dakika sonra haber ver", {"dakika_sonra": 80}, "süre doldu"),
    ("bana sabah 7:30'da ilacımı hatırlatır mısın?", {"gun": "bugün", "saat": "07:30"}, "ilacımı"),
    ("akşam sekiz buçukta maçı hatırlat", {"gun": "bugün", "saat": "20:30"}, "maçı"),
    ("öbür gün saat 14:00 toplantıyı hatırlat", {"gun": "öbür gün", "saat": "14:00"}, "toplantıyı"),
    ("bu akşam 21:00'de annemi aramamı hatırlat", {"gun": "bugün", "saat": "21:00"}, "annemi aramamı"),
    ("gece 11'de kapıyı kontrol et diye hatırlat", {"gun": "bugün", "saat": "23:00"}, "kapıyı kontrol et"),
])
def test_hatirlatma(cumle, zaman_, yazi):
    assert zaman.hatirlatma(cumle, SABAH) == {"text": yazi, "ne_zaman": zaman_}


def test_siradaki_saat():
    assert zaman.hatirlatma("9'da uyar: maç", SABAH)["ne_zaman"]["saat"] == "09:00"
    assert zaman.hatirlatma("9'da uyar: maç", AKSAM)["ne_zaman"]["saat"] == "21:00"
    assert zaman.hatirlatma("8'de uyar: ilaç", AKSAM)["ne_zaman"]["saat"] == "08:00"  # ikisi de geçti: yarın sabah


@pytest.mark.parametrize("cumle", [
    "cuma günü 5'te hatırlat", "sekize çeyrek kala hatırlat", "faturayı hatırlat", "bunu hatırlıyor musun?", "neyi hatırlatacaksın?",
    "her sabah 8'de ilacımı hatırlat", "20 dakika sonra ışığı aç", "3 Ocak'ta hatırlat", "saat kaç?", "bana bir masal anlat",
])
def test_modele_kalanlar(cumle):
    assert zaman.hatirlatma(cumle, SABAH) is None


def test_modelsiz_sohbette(istemci):
    r = istemci.post("/chat", json={"message": "yarın 9'da beni uyar: fatura"}).json()["reply"]
    assert "yarın 09:00" in r and "fatura" in r
    liste = istemci.post("/chat", json={"message": "hatırlatmalarım neler?"}).json()["reply"]
    assert "hatırlatıcın var" in liste and "yarın 09:00 fatura" in liste


def test_hatirlatma_sozu():
    from cirak.araclar import _hatirlatma_sozu as s
    assert s("faturayı", "yarın 09:00") == "Tamam, faturayı hatırlatacağım: yarın 09:00."
    assert s("annemi aramamı", "bugün 21:00") == "Tamam, annemi aramamı hatırlatacağım: bugün 21:00."
    assert s("toplantı", "yarın 09:00") == "Tamam, yarın 09:00 için hatırlatacağım: toplantı."
    assert s("faturayı ödeyeceğim", "yarın 09:00") == "Tamam, yarın 09:00 için hatırlatacağım: faturayı ödeyeceğim."


def test_hatirlatma_basligi():
    from cirak.araclar import _baslik
    for soz, bas in (("fatura ödemesini", "fatura ödemesi"), ("video yüklemesini", "video yüklemesi"), ("faturayı", "faturayı"),
                     ("köyü", "köyü"), ("basını", "basını"), ("ocağa bak", "ocağa bak")):
        assert _baslik(soz) == bas
