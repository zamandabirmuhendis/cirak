"""Testler gerçek veriye dokunmaz: her şey geçici bir klasörde, sahte cihazlarla çalışır."""
import http.server
import json
import os
import sys
import tempfile
import threading
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ["CIRAK_CONFIG"] = str(ROOT / "config.example.yaml")
os.environ["CIRAK_VERI_KLASORU"] = tempfile.mkdtemp(prefix="cirak-test-")
os.environ.pop("CIRAK_YEREL", None)


@pytest.fixture(autouse=True)
def temiz():
    """Her test fabrika ayarlarıyla ve üç sahte cihazla başlar."""
    from cirak import ayarlar, main, scenes
    from cirak.devices import ev
    ayarlar._ayar.clear()
    ayarlar._ayar.update(json.loads(json.dumps(ayarlar.VARSAYILAN)))
    ayarlar.surum += 1
    ev.liste, ev.bagli, ev.son, ev.suren = [], {}, {}, {}
    for ad, adlar, oda, tur in (("Salon ışığı", ["lamba"], "Salon", "isik"), ("Vantilatör", ["fan"], "Yatak odası", "fan"),
                                ("Monitör", [], "Çalışma odası", "ekran")):
        ev.ekle({"ad": ad, "adlar": adlar, "oda": oda, "tur": tur, "surucu": "deneme"})
    main.GECMIS.clear()
    main.BILDIRIM.clear()
    scenes.PATH.unlink(missing_ok=True)
    yield


@pytest.fixture
def istemci():
    from fastapi.testclient import TestClient

    from cirak.main import app
    return TestClient(app)


@pytest.fixture
def sunucu():
    """Küçük bir HTTP sunucusu: sunucu(cevapla) → (adres, gelen istekler). cevapla(yöntem, yol, gövde, başlıklar) → (kod, içerik)"""
    acik = []

    def ac(cevapla):
        gelen = []

        class H(http.server.BaseHTTPRequestHandler):
            def _is(self):
                b = self.rfile.read(int(self.headers.get("Content-Length") or 0))
                gelen.append((self.command, self.path, b, dict(self.headers)))
                kod, c = cevapla(self.command, self.path, b, self.headers)
                c = c if isinstance(c, bytes) else c.encode() if isinstance(c, str) else json.dumps(c).encode()
                self.send_response(kod)
                self.send_header("Content-Length", str(len(c)))
                self.end_headers()
                self.wfile.write(c)
            do_GET = do_POST = _is

            def log_message(self, *a):
                pass
        s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=s.serve_forever, daemon=True).start()
        acik.append(s)
        return f"http://127.0.0.1:{s.server_port}", gelen
    yield ac
    for s in acik:
        s.shutdown()


@pytest.fixture
def model(sunucu, monkeypatch):
    """Sahte dil modeli: model.cevaplar listesindeki JSON'ları sırayla, parça parça akıtır."""
    from cirak import llm

    class M:
        cevaplar: list = []
        istekler: list = []
    m = M()
    m.cevaplar, m.istekler = [], []

    def cevapla(yontem, yol, govde, baslik):
        if yol == "/health":
            return 200, {"status": "ok"}
        if yol == "/tokenize":
            return 200, {"tokens": [1] * (len(json.loads(govde)["content"]) // 4)}
        m.istekler.append(json.loads(govde))
        s = json.dumps(m.cevaplar.pop(0), ensure_ascii=False)
        parca = [s[i:i + 5] for i in range(0, len(s), 5)]
        return 200, "".join("data: " + json.dumps({"choices": [{"delta": {"content": p}}]}) + "\n\n" for p in parca) + "data: [DONE]\n\n"
    adres, _ = sunucu(cevapla)
    monkeypatch.setattr(llm, "ADRES", adres + "/v1")
    return m
