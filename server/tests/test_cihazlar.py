import json

import pytest

from cirak import fastpath
from cirak.devices import ev


def adlar(x):
    return [c["ad"] for c in x]


@pytest.mark.parametrize("soz,beklenen,on", [
    ("ışığı aç", ["Salon ışığı"], True), ("lambayı söndür", ["Salon ışığı"], False), ("salonun ışığını kapat", ["Salon ışığı"], False),
    ("vantilatörü çalıştır", ["Vantilatör"], True), ("monitörü kapatır mısın", ["Monitör"], False),
    ("hepsini kapat", ["Salon ışığı", "Vantilatör", "Monitör"], False), ("ışığı ve fanı aç", ["Salon ışığı", "Vantilatör"], True)])
def test_hizli_komutlar(soz, beklenen, on):
    ad, a = fastpath.esle(soz)
    assert ad == "cihazlar" and adlar(a["liste"]) == beklenen and a["on"] is on


@pytest.mark.parametrize("soz", ["ışığı yarın sabah aç", "mutfak ışığını aç", "ışık hızı ne kadar", "bana bir hikâye anlat", "kapıyı aç"])
def test_belirsizse_modele_birakilir(soz):
    assert fastpath.esle(soz) is None


def test_durum_sorusu_bir_sey_degistirmez(istemci):
    ev.ayarla(ev.bul("fan"), True)
    assert istemci.post("/chat", json={"message": "neler açık?"}).json()["reply"] == "Vantilatör açık. Gerisi kapalı."
    assert istemci.post("/chat", json={"message": "ışık açık mı?"}).json()["reply"] == "Salon ışığı kapalı."


def test_ev_bul():
    assert adlar(ev.bul("ışık")) == ["Salon ışığı"] and adlar(ev.bul("2")) == ["Vantilatör"]
    assert len(ev.bul("hepsi")) == 3 and adlar(ev.bul("çalışma odası")) == ["Monitör"] and ev.bul("buzdolabı") == [] and ev.bul("0") == []


def test_ayni_ad_ve_bilinmeyen_surucu_olmaz(istemci):
    assert istemci.post("/cihazlar", json={"ad": "LAMBA", "surucu": "deneme"}).status_code == 400
    assert istemci.post("/cihazlar", json={"ad": "Kombi", "surucu": "yok"}).status_code == 400
    assert istemci.post("/cihazlar", json={"ad": "Kombi", "surucu": "http", "ayar": {"ac": "ftp://x", "kapat": "http://x"}}).status_code == 400
    assert len(ev.liste) == 3


def test_http_cihazi(istemci, sunucu):
    durum = {"on": False}

    def cevapla(y, yol, g, b):
        if yol != "/durum":
            durum["on"] = yol == "/ac"
        return 200, "ON" if durum["on"] else "OFF"
    u, gelen = sunucu(cevapla)
    c = istemci.post("/cihazlar", json={"ad": "Atölye", "surucu": "http", "ayar": {"ac": u + "/ac", "kapat": u + "/kapat", "durum": u + "/durum"}}).json()
    assert istemci.post(f"/cihazlar/{c['id']}/durum", json={"acik": True}).json() == {"acik": True}
    assert istemci.get("/status").json()["cihazlar"][-1]["acik"] is True


def test_bozuk_cihaz_otekileri_durdurmaz(istemci):
    c = istemci.post("/cihazlar", json={"ad": "Bozuk", "surucu": "http", "ayar": {"ac": "http://127.0.0.1:9/", "kapat": "http://127.0.0.1:9/"}}).json()
    assert istemci.post(f"/cihazlar/{c['id']}/durum", json={"acik": True}).status_code == 502
    r = istemci.post("/chat", json={"message": "hepsini aç"}).json()["reply"]
    assert r == "Salon ışığı, Vantilatör ve Monitör açıldı. Bozuk cevap vermedi."


def test_home_assistant(istemci, sunucu):
    gorulen = []

    def cevapla(y, yol, g, b):
        gorulen.append(b.get("Authorization"))
        if b.get("Authorization") != "Bearer sir":
            return 401, {}
        if yol == "/api/states":
            return 200, [{"entity_id": "light.a", "state": "on", "attributes": {"friendly_name": "Antre"}}, {"entity_id": "sun.sun", "state": "x"}]
        return 200, {"state": "on"} if y == "GET" else []
    u, gelen = sunucu(cevapla)
    baska, gelen2 = sunucu(cevapla)
    bulunan = istemci.post("/suruculer/homeassistant/ara", json={"ayar": {"url": u, "token": "sir"}}).json()
    assert bulunan == [{"ad": "Antre", "ayar": {"varlik": "light.a"}}]
    c = istemci.post("/cihazlar", json={"ad": "Antre", "tur": "isik", "surucu": "homeassistant", "ayar": {"url": u, "token": "sir", "varlik": "light.a"}}).json()
    assert "token" not in c["ayar"] and "sir" not in istemci.get("/cihazlar").text + istemci.get("/acilis").text
    # aynı adrese ikinci cihaz: anahtar yeniden yazılmaz
    assert istemci.post("/cihazlar", json={"ad": "Mutfak", "surucu": "homeassistant", "ayar": {"url": u, "varlik": "light.b"}}).status_code == 200
    assert istemci.post(f"/cihazlar/{c['id']}/durum", json={"acik": False}).status_code == 200
    assert json.loads(gelen[-1][2]) == {"entity_id": "light.a"} and gelen[-1][1].endswith("turn_off")
    # adres değişirse kayıtlı anahtar yeni adrese gitmez
    gorulen.clear()
    istemci.post("/suruculer/homeassistant/ara", json={"ayar": {"url": baska}})
    assert istemci.put(f"/cihazlar/{c['id']}", json={"ayar": {"url": baska, "varlik": "light.a"}}).status_code == 400
    assert not any("sir" in (g or "") for g in gorulen)


def test_cihaz_dosyasi_yalniz_sahibine_acik():
    import os
    if os.name != "nt":
        assert ev.yol.stat().st_mode & 0o777 == 0o600


def test_tuya_ciktilari(monkeypatch):
    import sys
    import types

    class Dev:
        durum = {"1": False, "2": False}

        def __init__(self, *a): self.a = a
        def set_version(self, v): self.v = v
        def set_socketPersistent(self, v): pass
        def set_socketTimeout(self, v): pass
        def set_value(self, c, v):
            Dev.durum[c] = v
            return {"dps": {c: v}}
        def status(self): return {"dps": Dev.durum}
    monkeypatch.setitem(sys.modules, "tinytuya", types.SimpleNamespace(OutletDevice=Dev))
    ortak = {"device_id": "d", "ip": "192.168.1.9", "local_key": "k"}
    ev.ekle({"ad": "Priz bir", "surucu": "tuya", "ayar": {**ortak, "cikis": 1}})
    ev.ekle({"ad": "Priz iki", "surucu": "tuya", "ayar": {**ortak, "cikis": "2"}})
    assert ev.ayarla(ev.bul("priz iki"), True) == {} and Dev.durum == {"1": False, "2": True}
    assert "k" not in ev.disari(ev.liste[-1])["ayar"].values()


# ---------- 31 Aralık 2026 sınavında çıkan hatalar (docs/olcumler.md) ----------

@pytest.mark.parametrize("soz", ["Çırak, bütün ışıkları kapat.", "tüm ışıkları kapat", "bütün lambaları söndür"])
def test_butun_isiklar_yalniz_isiklari_kapatir(istemci, soz):
    ev.ayarla(ev.liste, True)
    assert istemci.post("/chat", json={"message": soz}).json()["reply"] == "Salon ışığı kapandı."
    d = ev.durum()
    assert {c["ad"]: d[c["id"]] for c in ev.liste} == {"Salon ışığı": False, "Vantilatör": True, "Monitör": True}


def test_model_de_butun_isiklar_derse_yalniz_isiklar():
    assert adlar(ev.bul("bütün ışıklar")) == ["Salon ışığı"] and len(ev.bul("hepsi")) == 3


def test_priz_turundeki_lamba_da_isiktir():
    ev.ekle({"ad": "Masa lambası", "oda": "", "tur": "priz", "surucu": "deneme"})
    assert adlar(ev.bul("bütün ışıklar")) == ["Salon ışığı", "Masa lambası"]


@pytest.mark.parametrize("soz,isik,monitor,cevap", [
    ("Çırak, monitörü aç, ışığı kapat.", False, True, "Monitör açıldı. Salon ışığı kapandı."),
    ("ışığı aç ve monitörü kapat", True, False, "Salon ışığı açıldı. Monitör kapandı.")])
def test_tek_cumlede_iki_ayri_is(istemci, soz, isik, monitor, cevap):
    ev.ayarla(ev.bul("ışık"), not isik)
    ev.ayarla(ev.bul("monitör"), not monitor)
    assert istemci.post("/chat", json={"message": soz}).json()["reply"] == cevap
    d = {c["ad"]: ev.durum()[c["id"]] for c in ev.liste}
    assert d["Salon ışığı"] is isik and d["Monitör"] is monitor


def test_iki_isten_biri_anlasilmazsa_hicbiri_yapilmaz():
    assert fastpath.sirali("monitörü aç, kapıyı kapat") is None and fastpath.sirali("ışığı aç, sonra akşam kapat") is None

