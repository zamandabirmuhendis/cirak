import json

import pytest

from cirak import auth


def akis(istemci, soz):
    return [json.loads(s) for s in istemci.post("/chat/stream", json={"message": soz}).text.splitlines()]


def test_acilis_arayuze_gerekeni_verir(istemci):
    d = istemci.get("/acilis").json()
    assert d["ayarlar"]["asistan_adi"] == "Çırak" and d["uyandirma_sozu"] == "Çırak"
    assert [c["ad"] for c in d["cihazlar"]] == ["Salon ışığı", "Vantilatör", "Monitör"]
    assert d["sesler"][0]["id"] == "cihaz" and d["alkis_sahnesi"] == "eve-gelis"


def test_cihaz_komutu_modele_gitmez(istemci):
    o = akis(istemci, "Çırak, ışığı aç")
    assert o[-1]["reply"] == "Salon ışığı açıldı." and o[-1]["modelsiz"]
    assert [c["acik"] for c in istemci.get("/status").json()["cihazlar"]] == [True, False, False]


def test_sahne_calisir(istemci):
    o = akis(istemci, "eve geldim")[-1]
    assert o["reply"] == "Hoş geldin." and o["sahne"]["sozler"] == ["Günün nasıl geçti?"]
    assert istemci.get("/status").json()["cihazlar"][0]["acik"] is True
    gece = akis(istemci, "iyi geceler")[-1]["sahne"]
    assert gece["cihaz_sonra"] and istemci.get("/status").json()["cihazlar"][0]["acik"] is True  # önce söz biter
    istemci.post("/scene/iyi-geceler/devices")
    assert not any(c["acik"] for c in istemci.get("/status").json()["cihazlar"])


def test_model_yoksa_anlasilir_hata(istemci, monkeypatch):
    from cirak import llm
    monkeypatch.setattr(llm, "ADRES", "http://127.0.0.1:9/v1")
    assert akis(istemci, "bana bir şey anlat")[-1] == {"t": "error", "text": "Dil modelime ulaşamıyorum. Ayarlar'daki durum bölümüne bakabilirsin."}
    assert istemci.post("/chat", json={"message": "bana bir şey anlat"}).status_code == 503


def test_model_sohbeti_akar(istemci, model):
    model.cevaplar = [{"cevap": "Ben iyiyim, sen nasılsın?"}]
    o = akis(istemci, "nasılsın bakalım")
    assert "".join(x["text"] for x in o if x["t"] == "delta") == o[-1]["reply"] == "Ben iyiyim, sen nasılsın?"
    ist = model.istekler[0]
    assert ist["messages"][-1]["content"].startswith("[Şu an: ") and ist["messages"][-1]["content"].endswith("nasılsın bakalım")
    model.cevaplar = [{"cevap": "Dedim ya, iyiyim."}]
    akis(istemci, "peki şimdi")
    assert [m["role"] for m in model.istekler[1]["messages"]] == ["system", "user", "assistant", "user"]


def test_model_arac_cagirir(istemci, model):
    model.cevaplar = [{"arac": "add_reminder", "argumanlar": {"text": "çayı al", "ne_zaman": {"dakika_sonra": 5}}}]
    o = akis(istemci, "çay demlenince, beş dakikaya kadar, almamı hatırlat")[-1]
    assert o["arac"] == "add_reminder" and "çayı al" in o["reply"]
    h = istemci.get("/status").json()["hatirlatmalar"]
    assert h[-1]["text"] == "çayı al"
    istemci.delete(f"/reminders/{h[-1]['id']}")
    assert "çayı al" not in [x["text"] for x in istemci.get("/status").json()["hatirlatmalar"]]


def test_uydurma_arac_reddedilir(istemci, model):
    model.cevaplar = [{"arac": "remember", "argumanlar": {"bilgi": "x"}}, {"cevap": "Güneş sıcak bir yıldızdır."}]
    o = akis(istemci, "güneş nedir")[-1]
    assert o["reply"].startswith("Güneş") and o["arac"] is None
    assert "anyOf" not in model.istekler[1]["response_format"]["json_schema"]["schema"]


def test_jeton_gerekince_her_yol_kapali(istemci, monkeypatch):
    monkeypatch.setattr(auth, "TOKENS", ["gizli"])
    for yol in ("/status", "/acilis", "/memory", "/status.js", "/cihazlar/x.css"):
        assert istemci.get(yol).status_code == 401, yol
    assert istemci.get("/status", headers={"Authorization": "Bearer gizli"}).status_code == 200
    assert istemci.get("/health").status_code == 200


def test_eslestirme_yoksa_internete_kapali(istemci):
    assert istemci.get("/status").status_code == 200  # ev ağı
    for h in ({"Tailscale-Funnel-Request": "?1"}, {"CF-Connecting-IP": "1.2.3.4"}):
        assert istemci.get("/status", headers=h).status_code == 403


def test_sistem_sorusu_gercek_olcumle(istemci, monkeypatch):
    from cirak import fastpath, system
    monkeypatch.setattr(system, "stats", lambda: {"temp_c": 44.2, "mem_used_mb": 6000, "mem_total_mb": 7607, "fan_percent": 100})
    assert akis(istemci, "Sistem nasıl, sıcaklık kaç?")[-1]["reply"].startswith("İşlemci 44 derece")
    assert not fastpath.sistem_sorusu("Hava kaç derece?") and fastpath.sistem_sorusu("kaç derecesin")


def test_bildirim_her_istemciye_gider(istemci):
    from cirak.main import bildir
    bildir("Çay hazır", "hatirlatma")
    bildir("İkinci")
    ilk = istemci.get("/notifications").json()
    assert [b["text"] for b in ilk] == ["Çay hazır", "İkinci"] == [b["text"] for b in istemci.get("/notifications").json()]
    assert istemci.get("/notifications", params={"son": ilk[0]["id"]}).json() == ilk[1:]


def test_hatali_govde_anlasilir_cevap_alir(istemci):
    assert istemci.put("/ayarlar", content="bozuk").status_code == 400
    assert istemci.put("/ayarlar", json=[1]).status_code == 400
    assert istemci.put("/cihazlar/yok", json={"ad": "a"}).status_code == 404
    assert istemci.post("/scene/yok/run").status_code == 404


def test_arayuz_guvenlik_basliklariyla_gelir(istemci):
    r = istemci.get("/app/")
    assert r.status_code == 200 and "default-src 'self'" in r.headers["content-security-policy"]


def test_cihaz_sesi_varsayilan(istemci):
    assert istemci.get("/tts", params={"text": "Merhaba"}).status_code == 204


def test_turkce_harfli_yanlis_jeton_hata_vermez(istemci, monkeypatch):
    monkeypatch.setattr(auth, "TOKENS", ["dogru"])
    assert istemci.get("/cihazlar", params={"token": "yanlış"}).status_code == 401
    assert istemci.get("/cihazlar", params={"token": "dogru"}).status_code == 200


def test_pyav_olmadan_mikrofon_sesi_acilir(monkeypatch):
    """Kurulum dosyalarında PyAV yok: 16 kHz wav yine okunur, başka biçim anlaşılır bir hata verir."""
    import io
    import sys
    import wave
    from cirak import stt
    monkeypatch.setitem(sys.modules, "av", None)
    b = io.BytesIO()
    with wave.open(b, "wb") as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(16000), w.writeframes(b"\x00\x01" * 1600)
    assert len(stt.dalga(b.getvalue())) == 1600
    with pytest.raises(stt.Hazir_Degil):
        stt.dalga(b"OggS" + b"0" * 100)

