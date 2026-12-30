"""Uyandırma: yapay sinyal ve sahte yazıya çevirme ile. Zaman örnek sayısından gelir, testler beklemez."""
import json
import sys
import threading
import time

import numpy as np
import pytest

from cirak import ayarlar, stt
from cirak.dil import ayikla
from cirak.dinle import Dinleyici, wav

SR = 16000


@pytest.mark.parametrize("yazi,sonuc", [
    ("Çırak, ışığı aç.", (True, "ışığı aç.")), ("Hey Çırak ışığı aç", (True, "ışığı aç")), ("Çırak.", (True, "")), ("Cırak!", (True, "")),
    ("Çırağa sor", (False, "")), ("Bırak, ışığı aç", (False, "")), ("Işığı aç", (False, "")), ("Dün bizim çırak geldi", (False, "")), ("", (False, "")),
    ("Çırak'ım nasılsın", (True, "nasılsın"))])
def test_ayikla(yazi, sonuc):
    assert ayikla(yazi, "Çırak") == sonuc


def test_ayikla_ilk_harfi_bozuk():
    assert ayikla("Ğırak, saat kaç", "Çırak") == (True, "saat kaç")
    assert ayikla("Ğıkarken kapıyı kapat", "Çırak")[0] is False


@pytest.mark.parametrize("yazi, kalir", [
    ("Altyazı M.K.", False), ("Teşekkürler.", False), ("İzlediğiniz için teşekkür ederim.", False), ("Evdeki asistanın adı Çırak.", False),
    ("Işığı aç, teşekkürler.", True), ("Altı yazı tura", True)])
def test_uydurma_yazi_atilir(yazi, kalir, monkeypatch):
    class R:
        raise_for_status = staticmethod(lambda: None)
        json = staticmethod(lambda: {"text": yazi})
    monkeypatch.setattr(stt, "MOTOR", "whisper-server")
    monkeypatch.setattr(stt.requests, "post", lambda *a, **k: R)
    assert bool(stt.cevir(b"RIFF")["text"]) is kalir


def test_mikrofon_sesi_dogrudan_dizi_olur(monkeypatch):
    """Ses tanıma PyAV'ın sürümüne bağlı kalmasın: mikrofonun WAV'ı açıcıya hiç uğramaz."""
    monkeypatch.setitem(sys.modules, "av", None)
    x = np.array([0, 16384, -32768], np.int16)
    assert stt.dalga(wav(x)).tolist() == [0, 0.5, -1.0]


def test_ayikla_baska_sozler():
    assert ayikla("hey jarvis saat kaç", "hey jarvis") == (True, "saat kaç")
    assert ayikla("Pusula saat kaç", "Pusula") == (True, "saat kaç")
    assert ayikla("Puslu bir gün", "Pusula")[0] is False


def konus(sn, guc=4000):
    return (np.random.default_rng(1).normal(0, guc, int(sn * SR))).clip(-30000, 30000).astype(np.int16)


def sus(sn):
    return konus(sn, 40)


class Kur:
    def __init__(self, monkeypatch, yazilar, uyandirma=True):
        self.olaylar, self.yazilar, self.sesler = [], list(yazilar), []
        self.d = Dinleyici(None, uyandirma)
        self.d.olay = lambda **e: e["t"] == "level" or self.olaylar.append(e)

        def cevir(data):
            self.sesler.append(len(data) / 2 / SR)
            return {"text": self.yazilar.pop(0), "ms": 1}
        monkeypatch.setattr(stt, "cevir", cevir)

    def ver(self, *parcalar):
        x = np.concatenate(parcalar)
        for i in range(0, len(x), 512):
            self.d.besle(x[i:i + 512].tobytes())
        for t in threading.enumerate():  # yazıya çevirme arkada sürer
            if t is not threading.current_thread() and t.name.startswith("Thread-"):
                t.join(2)
        return [e["t"] for e in self.olaylar]


def test_tek_solukta_komut(monkeypatch):
    k = Kur(monkeypatch, ["Çırak, ışığı aç."])
    assert k.ver(sus(1), konus(1.5), sus(1)) == ["wake", "final"]
    assert k.olaylar[-1]["text"] == "ışığı aç." and 1.7 < k.sesler[0] < 2.8


def test_once_soz_sonra_komut(monkeypatch):
    k = Kur(monkeypatch, ["Çırak", "saat kaç"])
    assert k.ver(sus(1), konus(0.6), sus(1)) == ["wake", "listening"]
    assert k.ver(sus(0.5), konus(1), sus(1)) == ["wake", "listening", "final"]
    assert k.olaylar[-1]["text"] == "saat kaç"


def test_baska_konusma_atilir(monkeypatch):
    k = Kur(monkeypatch, ["akşam yemeğinde ne var", "Çırak"])
    assert k.ver(sus(1), konus(1), sus(1)) == []
    assert k.ver(konus(0.6), sus(1))[0] == "wake"


def test_tikirti_ve_kapali_uyandirma_cevrilmez(monkeypatch):
    k = Kur(monkeypatch, [])
    assert k.ver(sus(1), konus(0.08), sus(1)) == [] and not k.sesler
    k = Kur(monkeypatch, [], uyandirma=False)
    assert k.ver(sus(1), konus(2), sus(1)) == [] and not k.sesler


def test_dugmeyle_dinleme(monkeypatch):
    k = Kur(monkeypatch, ["ışığı aç"], uyandirma=False)
    k.d.basla()
    assert k.ver(sus(0.4), konus(1), sus(1)) == ["listening", "final"]
    k.d.basla()
    assert k.ver(sus(7))[-1] == "idle"  # hiç konuşulmadı
    k.d.basla()
    k.ver(konus(0.5))
    k.d.bitir(gonder=False)
    assert k.olaylar[-1]["t"] == "idle"


def test_ses_tanima_yoksa_bir_kez_soyler(monkeypatch):
    k = Kur(monkeypatch, [])

    def yok(data):
        raise stt.Hazir_Degil("kurulu değil")
    monkeypatch.setattr(stt, "cevir", yok)
    assert k.ver(sus(1), konus(1), sus(1), konus(1), sus(1)) == ["error"] and k.olaylar[-1]["text"] == "kurulu değil"


def test_cift_alkis_yalniz_uyaninca(monkeypatch):
    def alkis():
        x = sus(0.35)
        x[100:105] = 28000
        return x
    k = Kur(monkeypatch, ["Çırak"])
    assert "clap" not in k.ver(sus(2), alkis(), alkis(), sus(1))
    k.ver(sus(1), konus(0.6), sus(1))
    assert "clap" in k.ver(sus(0.6), alkis(), alkis(), sus(0.5))


def test_websocket_uctan_uca(istemci, monkeypatch):
    monkeypatch.setattr(stt, "cevir", lambda data: {"text": "Poyraz ışığı aç", "ms": 3})
    ayarlar.yaz({"asistan_adi": "Poyraz"})
    with istemci.websocket_connect("/ws/listen") as ws:
        assert json.loads(ws.receive_text()) == {"t": "ready", "wake": True}
        x = np.concatenate([sus(0.6), konus(1), sus(1)])
        for i in range(0, len(x), 2048):
            ws.send_bytes(x[i:i + 2048].tobytes())
        gelen, bitis = [], time.time() + 5
        while time.time() < bitis and "final" not in gelen:
            e = json.loads(ws.receive_text())
            gelen.append(e["t"])
        assert e["text"] == "ışığı aç" and "wake" in gelen
