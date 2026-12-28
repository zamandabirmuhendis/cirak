import pytest

from cirak import ayarlar, scenes


def test_hazir_sahneler():
    assert scenes.match("Ben geldim")["id"] == "eve-gelis" and scenes.match("İyi geceler")["id"] == "iyi-geceler"
    assert scenes.match("ışığı aç") is None


def test_hitap_dolar_ya_da_duser():
    sc = scenes.by_id("eve-gelis")
    assert scenes.sozler(sc)[0] == "Hoş geldin."
    ayarlar.yaz({"hitap": "kaptan"})
    assert scenes.sozler(sc)[0] == "Hoş geldin kaptan."


def test_duzenlenince_kullanicinin_dosyasina_yazilir(istemci):
    r = istemci.put("/scenes", json=[{"id": "Film Gecesi!", "ad": "Film gecesi", "cumleler": ["film zamanı"], "kapat": ["ışık"],
                                      "soz": ["İyi seyirler {hitap}."], "istemci": ["tam_ekran", "rm -rf"]}])
    assert r.json()[0]["istemci"] == ["tam_ekran"] and scenes.match("hadi film zamanı")["id"] == "filmgecesi"
    assert scenes.PATH.exists() and "eve-gelis" in scenes.HAZIR[-1].read_text(encoding="utf-8")
    assert istemci.put("/scenes", json=[{"id": "a", "cumleler": ["re:("]}]).status_code == 400


def test_ayni_kimlik_olmaz():
    with pytest.raises(ValueError):
        scenes.save([{"id": "a"}, {"id": "a"}])
