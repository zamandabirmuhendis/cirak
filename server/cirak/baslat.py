"""Bilgisayarda tek başına çalıştırır:  python -m cirak.baslat

Sunucuyu yalnız bu bilgisayara (127.0.0.1) açar ve arayüzü getirir. Kurulum dosyalarıyla (.dmg, .exe) gelen Çırak da burayı açar.
Seçenekler:
  --port 8100       hangi kapıda çalışsın
  --tarayici-yok    arayüzü açma (Mac uygulaması kendi penceresini açar)
  --pencere         tarayıcı sekmesi yerine ayrı bir pencere aç (Windows kurulumu)
  --bagli           beni açan program kapanınca ben de kapanayım (Mac uygulaması)
  --kapat           çalışan Çırak'ı kapat
"""
import argparse
import os
import secrets
import shutil
import socket
import subprocess
import sys
import threading
import time
import webbrowser
from pathlib import Path


def bos_port(istenen: int) -> int:
    """İstenen kapı doluysa sıradaki boş kapı. Arayüz tercihleri adrese bağlı durduğu için adres boşuna değişmemeli."""
    for p in [istenen, *range(istenen + 1, istenen + 20), 0]:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(0.3)
            if p and s.connect_ex(("127.0.0.1", p)) == 0:
                continue  # orada çalışan başka bir program var
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            if os.name != "nt":  # az önce kapanan Çırak'ın kapısı bir dakika "meşgul" görünür; onu yeniden kullan
                s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                s.bind(("127.0.0.1", p))
                return s.getsockname()[1]
            except OSError:
                continue
    raise RuntimeError("boş port bulunamadı")


def acik_mi(port: int) -> bool:
    import requests
    try:
        return requests.get(f"http://127.0.0.1:{port}/health", timeout=1).json().get("yerel") is True
    except Exception:
        return False


def kapat(port: int):
    """Çalışan Çırak'a kapanmasını söyler ve kapanana kadar (en çok 10 sn) bekler. Kurulum dosyası güncellemeden önce çağırır."""
    import requests
    if not acik_mi(port):
        return
    try:
        requests.post(f"http://127.0.0.1:{port}/kapat", timeout=3)
    except requests.RequestException:
        pass
    for _ in range(40):
        if not acik_mi(port):
            return
        time.sleep(0.25)


def pencere_ac(adres: str):
    """Edge ya da Chrome'u adres çubuğu olmadan açar; ikisi de yoksa varsayılan tarayıcıda sekme."""
    kokler = [os.environ.get(k) for k in ("ProgramFiles(x86)", "ProgramFiles", "LOCALAPPDATA")]
    yollar = [Path(k) / y for y in ("Microsoft/Edge/Application/msedge.exe", "Google/Chrome/Application/chrome.exe") for k in kokler if k]
    exe = next((str(y) for y in yollar if y.is_file()), None) or shutil.which("msedge") or shutil.which("google-chrome")
    if exe:
        try:
            subprocess.Popen([exe, f"--app={adres}", "--window-size=1180,800"], stdin=subprocess.DEVNULL,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return
        except OSError:
            pass
    webbrowser.open(adres)


def _gunluk(veri: Path):
    """Konsolsuz açılışta (pythonw) ekran çıktısı yoktur; yazılanlar dosyaya gitsin."""
    if sys.stdout is None or sys.stderr is None:
        f = (veri / "cirak.log").open("w", encoding="utf-8", buffering=1)
        sys.stdout = sys.stdout or f
        sys.stderr = sys.stderr or f


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8100)
    for s in ("--tarayici-yok", "--pencere", "--bagli", "--kapat"):
        ap.add_argument(s, action="store_true")
    a = ap.parse_args()
    if a.kapat:
        return kapat(a.port)
    ac = pencere_ac if a.pencere else webbrowser.open
    if acik_mi(a.port):  # ikinci kez açıldı: yeni sunucu kurma, var olanı göster
        if not a.tarayici_yok:
            ac(f"http://127.0.0.1:{a.port}/app/")
        return
    os.environ["CIRAK_YEREL"] = "1"
    from .yerel import veri_dizini
    veri = veri_dizini()
    veri.mkdir(parents=True, exist_ok=True)
    _gunluk(veri)
    os.environ.setdefault("CIRAK_VERI_KLASORU", str(veri / "kisisel"))
    os.environ.setdefault("CIRAK_CONFIG", str(veri / "config.yaml"))  # isteğe bağlı, ileri ayarlar için
    port = bos_port(a.port)
    os.environ["CIRAK_PORT"] = str(port)
    os.environ["CIRAK_LLM_ANAHTAR"] = secrets.token_urlsafe(24)
    os.environ["CIRAK_LLM_PORT"] = str(bos_port(8137))

    import uvicorn

    from . import yerel
    from .main import app
    adres = f"http://127.0.0.1:{port}/app/"
    print(f"\n  Çırak açık: {adres}\n  Kapatmak için bu pencerede Ctrl+C\n", flush=True)
    sunucu = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning", timeout_graceful_shutdown=3))

    def dur():
        sunucu.should_exit = True
    app.state.kapat = dur

    if not a.tarayici_yok:
        def goster():
            for _ in range(60):
                if acik_mi(port):
                    ac(adres)
                    return
                time.sleep(0.25)
        threading.Thread(target=goster, daemon=True).start()
    if a.bagli:
        ana = os.getppid()

        def bekle():
            while os.getppid() == ana:
                time.sleep(2)
            dur()
        threading.Thread(target=bekle, daemon=True).start()
    try:
        sunucu.run()
    except KeyboardInterrupt:
        pass
    finally:
        yerel.KURULUM.dur = True
        yerel.BEYIN.durdur()


if __name__ == "__main__":
    main()
