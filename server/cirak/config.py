"""Kurulum ayarları (config.yaml) ve veri klasörünün yeri.

config.yaml makineyi anlatır: hangi sunucu, hangi model. Kişisel tercihler uygulamadan değişir ve ayarlar.py'de durur.
Sıra: CIRAK_CONFIG ortam değişkeni > server/config.yaml > server/config.example.yaml
Bilgisayarda tek başına çalışırken dosya gerekmez; varsa <veri>/config.yaml okunur.
"""
import os
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
YEREL = os.environ.get("CIRAK_YEREL") == "1"  # bilgisayarda tek başına çalışıyor (bkz. baslat.py)


def _oku() -> dict:
    yol = Path(os.environ.get("CIRAK_CONFIG", ROOT / "config.yaml"))
    if not yol.exists():
        if YEREL:
            return {}
        yol = ROOT / "config.example.yaml"
    return yaml.safe_load(yol.read_text(encoding="utf-8")) or {}


CONFIG: dict = _oku()


def bolum(ad: str) -> dict:
    return CONFIG.get(ad) or {}


def _kok(yol: str) -> Path:
    p = Path(yol).expanduser()
    return p if p.is_absolute() else ROOT / p


# Kişisel her şey bu klasördedir: ayarlar.json, cihazlar.json, sahneler, hafıza, eklentiler, sesler
VERI = _kok(os.environ.get("CIRAK_VERI_KLASORU") or bolum("storage").get("dir") or "data")
