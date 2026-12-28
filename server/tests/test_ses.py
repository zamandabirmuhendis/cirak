"""Ses ekleme, ses motoru ve sahne sesleri. Gerçek Piper yerine aynı biçimde davranan küçük bir taklit kullanılır."""
import hashlib
import json
import subprocess
import sys
import time

import pytest

from cirak import ayarlar, scenes, ses

AYAR = {"audio": {"sample_rate": 22050}, "phoneme_id_map": {"a": [1]}, "espeak": {"voice": "tr"}}
MODEL = b"\x08\x08" + b"\0" * 1_100_000
TAKLIT = '''
import json, pathlib
class SynthesisConfig:
    def __init__(self, length_scale=1.0): self.length_scale = length_scale
class PiperVoice:
    @classmethod
    def load(cls, yol):
        v = cls(); v.hz = json.loads(pathlib.Path(yol + ".json").read_text())["audio"]["sample_rate"]; return v
    def synthesize_wav(self, yazi, w, syn_config=None):
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(self.hz)
        w.writeframes(b"\\0\\1" * int(self.hz * .1 * (0 if self.hz == 8000 else 1)))
        if self.hz == 8000: raise RuntimeError("uyumsuz")
'''


@pytest.fixture
def bos(tmp_path, monkeypatch):
    """Motor kurulu değil, ses yok."""
    monkeypatch.setattr(ses, "KLASOR", tmp_path / "sesler")
    monkeypatch.setattr(ses, "EK", tmp_path / "ek-paketler")
    monkeypatch.setattr(ses, "IS", dict(ses.BOS))
    yol = list(sys.path)
    ses._yuklu.clear()
    yield tmp_path
    sys.path[:] = yol
    sys.modules.pop("piper_tts", None)


@pytest.fixture
def motorlu(bos):
    (bos / "ek-paketler").mkdir()
    (bos / "ek-paketler" / "piper_tts.py").write_text(TAKLIT, encoding="utf-8")
    return bos


def yukle(istemci, ad, ayar=AYAR, model=MODEL):
    r = istemci.post("/sesler", json={"ad": ad, "ayar": ayar})
    return istemci.put(f"/sesler/{r.json()['id']}", content=model) if r.status_code == 200 else r


def test_ses_eklenir_secilir_silinir(istemci, motorlu):
    r = yukle(istemci, "Dedemin Işıltısı")
    assert r.status_code == 200 and r.json() == {"id": "dedemin-isiltisi", "uyari": ""}
    assert {"id": "dedemin-isiltisi", "ad": "Dedemin Işıltısı"} in istemci.get("/sesler").json()["sesler"]
    assert istemci.put("/ayarlar", json={"ses": "dedemin-isiltisi"}).status_code == 200
    r = istemci.get("/tts", params={"text": "Merhaba"})
    assert r.status_code == 200 and r.content[:4] == b"RIFF"
    assert yukle(istemci, "Dedemin ışıltısı").json()["error"] == "Bu adda bir ses zaten var"
    assert len(istemci.delete("/sesler/dedemin-isiltisi").json()["sesler"]) == 1
    assert ayarlar.al("ses") == "cihaz" and not list((motorlu / "sesler").iterdir())
    assert istemci.get("/tts", params={"text": "Merhaba"}).status_code == 204


def test_yanlis_dosyalar_anlatilir(istemci, motorlu):
    assert "Piper sesine ait değil" in yukle(istemci, "a", {"model": "gpt"}).json()["error"]
    assert "ses modeli değil" in yukle(istemci, "b", model=b"ID3" + b"\0" * 2_000_000).json()["error"]
    assert "açılamadı" in yukle(istemci, "c", {**AYAR, "audio": {"sample_rate": 8000}}).json()["error"]
    assert "kısa bir ad" in yukle(istemci, "!!").json()["error"]
    assert istemci.put("/sesler/yok", content=MODEL).status_code == 404
    assert not list((motorlu / "sesler").iterdir())


def test_yabanci_ses_uyarir(istemci, motorlu):
    assert "yabancı aksanla" in yukle(istemci, "Amy", {**AYAR, "espeak": {"voice": "en-us"}}).json()["uyari"]


def test_buyuk_dosya_reddedilir(istemci, motorlu, monkeypatch):
    monkeypatch.setattr(ses, "EN_BUYUK", 1_000_000)
    assert "çok büyük" in yukle(istemci, "d").json()["error"]
    assert not list((motorlu / "sesler").iterdir())


def bitene_kadar(istemci):
    for _ in range(100):
        o = istemci.get("/sesler").json()
        if o["is"]["asama"] != "suruyor":
            return o
        time.sleep(0.05)
    raise AssertionError("bitmedi")


@pytest.fixture
def pip(bos, monkeypatch):
    """pip yerine taklit motoru yazan bir işlev."""
    monkeypatch.setattr(ses.importlib.util, "find_spec", lambda ad, _f=ses.importlib.util.find_spec: None if ad == "piper" else _f(ad))
    komut = []

    def calistir(k, **ek):
        komut.extend(k)
        hedef = bos / "ek-paketler.yeni"
        hedef.mkdir()
        (hedef / "piper_tts.py").write_text(TAKLIT, encoding="utf-8")
        return subprocess.CompletedProcess(k, 0, "", "")
    monkeypatch.setattr(ses.subprocess, "run", calistir)
    return komut


def test_motor_kurulur(istemci, bos, pip):
    assert istemci.get("/sesler").json()["motor"]["var"] is False
    istemci.post("/sesler/motor")
    assert bitene_kadar(istemci)["motor"]["var"] is True
    assert "--only-binary" in pip and str(bos / "ek-paketler.yeni") in pip


def test_hazir_ses_tek_istekle_konusur(istemci, bos, pip, sunucu, monkeypatch):
    """Motor da ses de yokken: kullanıcı bir düğmeye basar, sonunda ses konuşur."""
    adres, _ = sunucu(lambda m, yol, g, b: (200, AYAR) if yol.endswith(".json") else (200, MODEL))
    h = {**ses.HAZIR[0], "url": adres + "/a.onnx", "bayt": len(MODEL), "sha256": hashlib.sha256(MODEL).hexdigest()}
    monkeypatch.setattr(ses, "HAZIR", [h])
    assert istemci.get("/sesler").json()["hazir"][0]["ses"] == ""
    assert istemci.post("/sesler/hazir/antalia").status_code == 200
    o = bitene_kadar(istemci)
    assert o["is"]["hata"] == "" and o["is"]["bitti"] == "antalia" and o["hazir"][0]["ses"] == "antalia"
    assert istemci.get("/tts", params={"text": "Merhaba", "voice": "antalia"}).content[:4] == b"RIFF"
    assert not list((bos / "sesler").glob("*.gelen*"))
    assert istemci.post("/sesler/hazir/yok").status_code == 404


def test_bozuk_inen_ses_eklenmez(istemci, motorlu, sunucu, monkeypatch):
    adres, _ = sunucu(lambda m, yol, g, b: (200, AYAR) if yol.endswith(".json") else (200, MODEL))
    monkeypatch.setattr(ses, "HAZIR", [{**ses.HAZIR[0], "url": adres + "/a.onnx", "bayt": len(MODEL), "sha256": "0" * 64}])
    istemci.post("/sesler/hazir/antalia")
    o = bitene_kadar(istemci)
    assert "bozuk indi" in o["is"]["hata"] and len(o["sesler"]) == 1


def test_motor_kurulamazsa_nedeni_gorunur(istemci, bos, monkeypatch):
    monkeypatch.setattr(ses, "motor_var", lambda: False)
    monkeypatch.setattr(ses.subprocess, "run", lambda k, **e: subprocess.CompletedProcess(k, 1, "", "no network"))
    istemci.post("/sesler/motor")
    assert "indirilemedi" in bitene_kadar(istemci)["is"]["hata"]


def test_sahne_sesi(istemci, tmp_path, monkeypatch):
    monkeypatch.setattr(scenes, "MUZIK", tmp_path)
    assert istemci.put("/scene/film/muzik?ad=jenerik.exe", content=b"x").status_code == 400
    assert istemci.put("/scene/yok/muzik?ad=a.mp3", content=b"x").status_code == 404
    r = istemci.put("/scene/film/muzik?ad=Jenerik.MP3", content=b"ID3ses")
    assert next(s for s in r.json() if s["id"] == "film")["muzik"] is True
    assert istemci.get("/scene/film/muzik").content == b"ID3ses"
    istemci.put("/scene/film/muzik?ad=b.wav", content=b"RIFF")
    assert [f.name for f in tmp_path.iterdir()] == ["film.wav"]
    # sahne silinince sesi de gider
    kalan = [s for s in istemci.get("/scenes").json() if s["id"] != "film"]
    assert istemci.put("/scenes", json=kalan).status_code == 200 and not list(tmp_path.iterdir())


def test_bilge_dogru_tanitilir(monkeypatch):
    from cirak import istem, yerel
    b = yerel.beyin("bilge-9b")
    assert b["atif"] == {"yazi": "Built with Bilge", "url": "https://bilge.gov.tr/license"}
    monkeypatch.setitem(istem.CONFIG, "assistant", {"base_model": b["temel_model"], "base_model_by": b["temel_yapan"], "developer": b["ince_ayar"]})
    cevap = istem.kunye("Çırak")[1]
    assert "TÜBİTAK BİLGEM geliştirdi" in cevap and "ince ayarını DenizDius yaptı" in cevap
    assert yerel.onerilen(32) != "bilge-9b"  # denenmeden önerilmez
    json.dumps(b)


def test_hazir_ses_listesi_eksiksiz():
    assert len({h["id"] for h in ses.HAZIR}) == len(ses.HAZIR) >= 4
    for h in ses.HAZIR:
        assert len(h["sha256"]) == 64 and h["url"].startswith(h["sayfa"] + "/resolve/") and h["url"].endswith(".onnx") and h["lisans"] and h["aciklama"]
        assert "/resolve/main/" not in h["url"]  # sayfa sonradan değişirse başka dosya inmesin
