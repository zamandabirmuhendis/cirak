"""Yeni bir cihaz jetonu üretir, config.yaml'a ekler ve eşleştirme bağlantısını (varsa QR) yazdırır.
Kullanım: python -m cirak.pair [--url http://jetson-adresi:8100]"""
import argparse
import secrets
import shutil
import subprocess

import yaml

from .config import ROOT

ap = argparse.ArgumentParser()
ap.add_argument("--url", default="http://cirak.local:8100", help="istemcilerin göreceği sunucu adresi")
a = ap.parse_args()
path = ROOT / "config.yaml"
cfg = yaml.safe_load(path.read_text(encoding="utf-8")) if path.exists() else yaml.safe_load((ROOT / "config.example.yaml").read_text(encoding="utf-8"))
tok = secrets.token_urlsafe(24)
cfg.setdefault("server", {}).setdefault("tokens", []).append(tok)
path.write_text(yaml.safe_dump(cfg, allow_unicode=True, sort_keys=False), encoding="utf-8")
link = f"{a.url.rstrip('/')}/app/#token={tok}"
print("Yeni jeton config.yaml'a eklendi. Servisi yeniden başlat: systemctl --user restart cirak")
print("Telefon/Mac için bağlantı:\n  " + link)
if shutil.which("qrencode"):
    subprocess.run(["qrencode", "-t", "ansiutf8", link])
