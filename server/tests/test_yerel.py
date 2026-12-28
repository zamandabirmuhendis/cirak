import hashlib
import http.server
import io
import tarfile
import threading
import zipfile

import pytest

from cirak import auth, yerel


@pytest.fixture
def veri(tmp_path, monkeypatch):
    monkeypatch.setattr(yerel, "VERI", tmp_path)
    monkeypatch.setattr(yerel, "SECIM", tmp_path / "kurulum.json")
    return tmp_path


@pytest.fixture
def sunucu():
    veri = bytes(range(256)) * 4000
    istekler = []

    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            r = self.headers.get("Range")
            istekler.append(r)
            n = int(r[6:-1]) if r else 0
            self.send_response(206 if r else 200)
            self.send_header("Content-Length", str(len(veri) - n))
            self.end_headers()
            self.wfile.write(veri[n:])

        def log_message(self, *a):
            pass

    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{s.server_port}/x", veri, istekler
    s.shutdown()


def test_indirme_kaldigi_yerden_surer(tmp_path, sunucu):
    url, veri, istekler = sunucu
    (tmp_path / "m.gguf.part").write_bytes(veri[:5000])
    yerel.indir(url, tmp_path / "m.gguf", hashlib.sha256(veri).hexdigest(), len(veri))
    assert (tmp_path / "m.gguf").read_bytes() == veri and istekler == ["bytes=5000-"]


def test_bozuk_indirme_kabul_edilmez(tmp_path, sunucu):
    url, veri, _ = sunucu
    with pytest.raises(RuntimeError):
        yerel.indir(url, tmp_path / "m.gguf", "0" * 64, len(veri))
    assert not list(tmp_path.iterdir())


def test_arsiv_disari_yazamaz(tmp_path):
    z = tmp_path / "a.zip"
    with zipfile.ZipFile(z, "w") as f:
        f.writestr("../kacak.txt", "x")
    with pytest.raises(RuntimeError):
        yerel.paketi_ac(z, tmp_path / "hedef")
    t = tmp_path / "b.tar.gz"
    with tarfile.open(t, "w:gz") as f:
        i = tarfile.TarInfo("../../kacak.txt")
        i.size = 1
        f.addfile(i, io.BytesIO(b"x"))
    with pytest.raises(RuntimeError):
        yerel.paketi_ac(t, tmp_path / "hedef")
    assert not (tmp_path / "kacak.txt").exists()


def test_paket_secimi(monkeypatch, tmp_path):
    monkeypatch.setattr(yerel.platform, "system", lambda: "Windows")
    monkeypatch.setattr(yerel.platform, "machine", lambda: "AMD64")
    monkeypatch.setenv("SystemRoot", str(tmp_path))
    assert yerel.platform_anahtari() == "windows-amd64"
    (tmp_path / "System32").mkdir()
    (tmp_path / "System32" / "vulkan-1.dll").touch()
    assert yerel.platform_anahtari() == "windows-amd64-vulkan"
    for k in ("darwin-arm64", "windows-amd64", "windows-amd64-vulkan", "windows-arm64"):
        assert len(yerel.KATALOG["llama"][k]["sha256"]) == 64


def test_onerilen_model_bellege_gore(monkeypatch):
    k = {**yerel.KATALOG, "beyinler": [{"id": "kucuk", "en_az_gb": 8}, {"id": "buyuk", "en_az_gb": 16}]}
    monkeypatch.setattr(yerel, "KATALOG", k)
    assert [yerel.onerilen(g) for g in (4, 7.7, 12, 15.7, 32)] == ["kucuk", "kucuk", "kucuk", "buyuk", "buyuk"]


def test_kendi_modelin_kunyesi_uydurulmaz(veri):
    m = veri / "benim.gguf"
    m.touch()
    yerel.secim_yaz(yerel.secimi_dogrula({"beyin": "kendi", "dosya": f'"{m}"'}))
    assert yerel.beyin_yolu() == m.resolve()
    assert not any(yerel.kimlik().values())
    with pytest.raises(ValueError):
        yerel.secimi_dogrula({"beyin": "kendi", "dosya": str(veri / "yok.gguf")})


def test_yerel_sunucuya_baska_site_ulasamaz(monkeypatch):
    monkeypatch.setenv("CIRAK_PORT", "8100")
    izin = lambda **h: auth.yerel_izinli({k.replace("_", "-"): v for k, v in h.items()})  # noqa: E731
    assert izin(host="127.0.0.1:8100")
    assert izin(host="127.0.0.1:8100", origin="http://127.0.0.1:8100")
    assert izin(host="127.0.0.1:8100", origin="http://127.0.0.1:47800")
    assert not izin(host="127.0.0.1:8100", origin="https://ornek.com")
    assert not izin(host="127.0.0.1:8100", origin="http://localhost:3000")
    assert not izin(host="127.0.0.1:8100", origin="null")
    assert not izin(host="ornek.com:8100")  # DNS üzerinden yönlendirme
    assert not izin(host="127.0.0.1:8100", sec_fetch_site="cross-site")


SAHTE = '''#!{py}
import http.server, json, os, sys
port = int(sys.argv[sys.argv.index("--port") + 1])
class H(http.server.BaseHTTPRequestHandler):
    def yaz(self, b, kod=200):
        self.send_response(kod); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self): self.yaz(b"{{}}")
    def do_POST(self):
        g = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if self.headers.get("Authorization") != "Bearer " + os.environ["LLAMA_API_KEY"]: return self.yaz(b"{{}}", 401)
        if self.path == "/tokenize": return self.yaz(b'{{"tokens": [1]}}')
        c = json.dumps({{"cevap": g["messages"][0]["content"][:400]}})
        self.yaz(("data: " + json.dumps({{"choices": [{{"delta": {{"content": c}}}}]}}) + "\\n\\ndata: [DONE]\\n\\n").encode())
    def log_message(self, *a): pass
http.server.HTTPServer(("127.0.0.1", port), H).serve_forever()
'''


@pytest.mark.skipif(yerel.os.name == "nt", reason="sahte sunucu kabuk betiği")
def test_bastan_sona_kurulum_ve_sohbet(tmp_path):
    """Gerçek başlatıcı, sahte llama-server: kurulum biter, sohbet cevap verir, kapanınca süreç kalmaz."""
    import os
    import signal
    import subprocess
    import sys
    import time

    import requests

    from cirak.baslat import bos_port
    kok = tmp_path / "llama" / yerel.KATALOG["llama_surum"]
    kok.mkdir(parents=True)
    exe = kok / "llama-server"
    exe.write_text(SAHTE.format(py=sys.executable))
    exe.chmod(0o755)
    (tmp_path / "modeller" / "kulak").mkdir(parents=True)
    for f in yerel.KATALOG["kulak"]["dosyalar"]:
        (tmp_path / "modeller" / "kulak" / f["dosya"]).touch()
    b = yerel.KATALOG["beyinler"][0]
    (tmp_path / "modeller" / b["dosya"]).touch()
    port = bos_port(8300)
    ortam = {k: v for k, v in os.environ.items() if not k.startswith("CIRAK_")} | {"CIRAK_VERI": str(tmp_path)}
    p = subprocess.Popen([sys.executable, "-m", "cirak.baslat", "--tarayici-yok", "--port", str(port)], env=ortam,
                         cwd=yerel.Path(yerel.__file__).parent.parent)
    u = f"http://127.0.0.1:{port}"
    try:
        def bekle(f):
            for _ in range(900):  # GitHub'ın bilgisayarları yavaş olabilir
                try:
                    if f():
                        return
                except requests.RequestException:
                    pass
                time.sleep(0.1)
            raise AssertionError("zaman doldu")
        bekle(lambda: requests.get(u + "/health").json()["yerel"])
        assert requests.get(u + "/kurulum").json()["kurulu"] is False
        assert requests.get(u + "/memory", headers={"Origin": "https://ornek.com"}).status_code == 403
        assert "kurulması gerekiyor" in requests.post(u + "/chat", json={"message": "merhaba nasılsın"}).json()["error"]
        assert requests.post(u + "/kurulum", json={"beyin": b["id"]}).ok
        bekle(lambda: requests.get(u + "/kurulum").json()["durum"]["asama"] == "hazir")
        cevap = requests.post(u + "/chat", json={"message": "merhaba nasılsın"}).json()["reply"]
        assert b["temel_model"] in cevap and "@@" not in cevap and "Bilge" not in cevap
    finally:
        p.send_signal(signal.SIGINT)
        p.wait(15)
    assert subprocess.run(["pgrep", "-f", str(exe)], capture_output=True).returncode == 1


def test_kapi_kapanir_kapanmaz_yeniden_kullanilir():
    import socket

    from cirak.baslat import bos_port

    def dinle(port):
        s = socket.socket()
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind(("127.0.0.1", port))
        s.listen()
        return s
    with dinle(0) as d:
        p = d.getsockname()[1]
        assert bos_port(p) != p  # orada çalışan biri var
    with dinle(p) as d, socket.create_connection(("127.0.0.1", p), timeout=2) as c:
        k, _ = d.accept()
        k.close()  # önce sunucu kapatır: kapı TIME_WAIT durumunda kalır
        c.recv(1)
    assert bos_port(p) == p
