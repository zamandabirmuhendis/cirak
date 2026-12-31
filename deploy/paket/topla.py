"""Kurulum dosyaları (.dmg, .exe) için taşınabilir Çırak klasörü hazırlar: kendi Python'u, paketleri, sunucusu ve arayüzü.

    python deploy/paket/topla.py [--hedef deploy/paket/build/cirak]

uv gerekir (pip install uv). Python'u uv indirir ve özetini denetler (python-build-standalone). Hangi sistemde çalışırsa onun
paketini hazırlar: Mac'te Apple M serisi, Windows'ta 64 bit.
"""
import argparse
import os
import platform
import re
import shutil
import subprocess
import sys
from pathlib import Path

KOK = Path(__file__).resolve().parents[2]
SURUM = "3.12"
WINDOWS = os.name == "nt"
GEREKSIZ = ["include", "share", "lib/python3.12/test", "lib/python3.12/idlelib", "lib/python3.12/turtledemo", "lib/python3.12/tkinter",
            "Lib/test", "Lib/idlelib", "Lib/turtledemo", "Lib/tkinter", "tcl", "libs"]


def calistir(*k, **ek):
    print("·", *map(str, k), flush=True)
    return subprocess.run([str(x) for x in k], check=True, **ek)


def sil(p: Path):
    if p.is_dir() and not p.is_symlink():
        shutil.rmtree(p)
    else:
        p.unlink(missing_ok=True)


def python_hazirla(hedef: Path) -> Path:
    if sys.platform == "darwin" and platform.machine() != "arm64":
        sys.exit("Mac paketi Apple M serisi bir Mac'te hazırlanır.")
    ara = hedef.parent / "python-indirilen"
    calistir("uv", "python", "install", SURUM, "--install-dir", ara, "--no-bin")
    kaynak = next(p for p in sorted(ara.glob(f"cpython-{SURUM}.*")) if p.is_dir() and not p.is_symlink())
    shutil.copytree(kaynak, hedef / "python", symlinks=True)
    for g in GEREKSIZ:
        sil(hedef / "python" / g)
    return hedef / "python" / ("python.exe" if WINDOWS else "bin/python3")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--hedef", type=Path, default=KOK / "deploy" / "paket" / "build" / "cirak")
    hedef = ap.parse_args().hedef.resolve()
    if hedef.exists():
        shutil.rmtree(hedef)
    hedef.mkdir(parents=True)
    py = python_hazirla(hedef)

    # --break-system-packages: bu Python yalnız bizim; uv onu "dışarıdan yönetilen" diye işaretler
    calistir(py, "-m", "pip", "install", "--no-cache-dir", "--disable-pip-version-check", "--break-system-packages", "--only-binary", ":all:",
             "-r", KOK / "server" / "requirements-bilgisayar.txt")
    # PyAV'ın hazır paketinde FFmpeg ile birlikte x264 ve x265 (GPL) gelir. Mikrofon sesi zaten wav olduğu için gerekmez, pakete girmez.
    calistir(py, "-m", "pip", "uninstall", "-y", "-q", "--break-system-packages", "av")
    if kalan := [p.name for p in (hedef / "python").rglob("*") if re.search(r"x26[45]|avcodec", p.name, re.I)]:
        sys.exit(f"pakette GPL lisanslı parça kaldı: {kalan}")
    gizle = shutil.ignore_patterns("__pycache__", "*.pyc", ".*")
    shutil.copytree(KOK / "server" / "cirak", hedef / "server" / "cirak", ignore=gizle)
    shutil.copytree(KOK / "clients" / "web", hedef / "clients" / "web", ignore=gizle)
    for f in ("config.example.yaml", "scenes.example.yaml"):
        shutil.copy2(KOK / "server" / f, hedef / "server" / f)
    for f in ("LICENSE", "NOTICE"):
        shutil.copy2(KOK / f, hedef / f)

    # Uygulama imzalı olduğu için sonradan içine .pyc yazılmaz; açılış yavaşlamasın diye şimdi derlenir
    calistir(py, "-m", "compileall", "-q", "-j", "0", "--invalidation-mode", "unchecked-hash", hedef / "python", hedef / "server",
             stdout=subprocess.DEVNULL) if not WINDOWS else calistir(py, "-m", "compileall", "-q", "--invalidation-mode", "unchecked-hash", hedef / "server")
    ortam = {**os.environ, "CIRAK_YEREL": "1", "CIRAK_VERI_KLASORU": str(hedef.parent / "deneme-veri"), "PYTHONNOUSERSITE": "1", "PYTHONUTF8": "1"}
    calistir(py, "-B", "-c", "import sys, types; sys.modules['av'] = types.ModuleType('av'); import cirak.main, faster_whisper, tinytuya, pip; print('paket açılıyor')", cwd=hedef / "server", env=ortam)
    boy = sum(f.stat().st_size for f in hedef.rglob("*") if f.is_file() and not f.is_symlink())
    print(f"Hazır: {hedef} ({boy / 1e6:.0f} MB)")


if __name__ == "__main__":
    main()
