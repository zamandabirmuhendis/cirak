import pytest

from cirak import ayarlar, eklenti


def sor(istemci, soz):
    return istemci.post("/chat", json={"message": soz}).json().get("reply")


@pytest.mark.parametrize("soz,cevap", [
    ("125 çarpı 48 kaç?", "6.000 eder."), ("2400'ün yüzde 18'i kaç?", "432 eder."), ("15 bölü 4 kaç eder?", "3,75 eder."),
    ("Çırak, 3 artı 4 çarpı 2 kaç", "11 eder."), ("5 bölü 0 kaç", "Sıfıra bölünmez."), ("1.250,5 + 0,5 kaç", "1.251 eder.")])
def test_hesap(istemci, soz, cevap):
    assert sor(istemci, soz) == cevap


def test_alisveris_listesi(istemci):
    sor(istemci, "listeyi temizle")
    assert sor(istemci, "listeye süt ve ekmek ekle") == "Süt ve ekmek listeye eklendi."
    assert sor(istemci, "Çırak, alışveriş listesine yumurta ekle") == "Yumurta listeye eklendi."
    assert sor(istemci, "listeden ekmeği çıkar") == "Ekmek listeden çıktı."
    assert sor(istemci, "listede ne var?") == "Listede süt ve yumurta var."


def test_internet_isteyen_eklenti_kapali_gelir(istemci):
    h = {e["id"]: e for e in istemci.get("/eklentiler").json()["liste"]}
    assert h["hava"]["internet"] and not h["hava"]["acik"] and h["hesap"]["acik"]


def test_hava(istemci, monkeypatch):
    istemci.put("/eklentiler/hava", json={"acik": True})
    assert "şehrini yaz" in sor(istemci, "hava nasıl?")
    istemci.put("/eklentiler/hava", json={"ayar": {"sehir": "Rize"}})
    import sys
    monkeypatch.setattr(sys.modules["cirak_eklenti_hava"], "_getir", lambda s: {
        "current": {"temperature_2m": 9.4}, "daily": {"weather_code": [61, 0], "temperature_2m_min": [5, 4], "temperature_2m_max": [11, 13],
                                                      "precipitation_probability_max": [80, 0]}})
    assert sor(istemci, "hava nasıl?") == "Rize şu an 9 derece. Bugün hava hafif yağmurlu, en düşük 5, en yüksek 11 derece. Yağış ihtimali yüzde 80."
    assert "açık" in sor(istemci, "yarın yağmur var mı?")


KENDI = '''
from pathlib import Path
from cirak.eklenti import Eklenti
Path(__file__).with_name("iz.txt").write_text("calisti")
e = Eklenti("zar", "Zar", "Zar atar.", ornekler=["zar at"])

@e.kalip(r"\\bzar at")
def at(m):
    return "4 geldi."

@e.arac("para_at", "yazı tura at", ornek=("yazı tura at", {"kez": 1}))
def para(kez: int = 1):
    return f"{kez} kez attım: tura."
'''


def test_kendi_eklentin(istemci, model):
    eklenti.KENDI.mkdir(parents=True, exist_ok=True)
    f, iz = eklenti.KENDI / "zar.py", eklenti.KENDI / "iz.txt"
    f.write_text(KENDI, encoding="utf-8")
    try:
        z = next(e for e in istemci.get("/eklentiler").json()["liste"] if e["id"] == "zar")
        assert (z["ad"], z["aciklama"], z["acik"], z["hazir"]) == ("Zar", "Zar atar.", False, False)
        assert not iz.exists()  # açılmadan çalıştırılmaz
        istemci.put("/eklentiler/zar", json={"acik": True})
        assert sor(istemci, "bir zar at") == "4 geldi."
        model.cevaplar = [{"arac": "para_at", "argumanlar": {"kez": 3}}]
        assert sor(istemci, "havaya üç kere bozukluk fırlat") == "3 kez attım: tura."
        assert "para_at" in model.istekler[0]["messages"][0]["content"]
        f.write_text("bozuk python(", encoding="utf-8")
        z = next(e for e in istemci.get("/eklentiler").json()["liste"] if e["id"] == "zar")
        assert "SyntaxError" in z["hata"] and sor(istemci, "ışığı aç")  # bozuk eklenti ötekileri durdurmaz
    finally:
        f.unlink()
        iz.unlink(missing_ok=True)


def test_olmayan_eklenti(istemci):
    assert istemci.put("/eklentiler/yok", json={"acik": True}).status_code == 404
    assert "yok" not in ayarlar.al("eklentiler")


@pytest.mark.parametrize("soz, cevap", [
    ("on yedi artı yirmi dört kaç?", "41 eder."), ("yüz yirmi beş çarpı kırk sekiz kaç eder", "6.000 eder."),
    ("iki bin yüz eksi doksan dokuz kaç?", "2.001 eder."), ("çırak, on beş bölü dört kaç?", "3,75 eder."), ("yirmi artı üç çarpı iki kaç", "26 eder."),
    ("bir artı bir daha var mı", None), ("altı üstü bir çay kaç lira", None)])
def test_yaziyla_hesap(soz, cevap):
    assert eklenti.cevapla(soz) == cevap
