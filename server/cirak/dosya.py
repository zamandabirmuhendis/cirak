"""Küçük JSON dosyaları: yarım yazılmaz, bozuksa yedeğe alınır, yalnız sahibi okuyabilir."""
import json
import logging
import os
import threading
from pathlib import Path

log = logging.getLogger("cirak.dosya")
kilit = threading.RLock()


def oku(yol: Path, yoksa):
    try:
        return json.loads(yol.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return yoksa
    except (OSError, ValueError) as e:
        log.warning("%s okunamadı: %s", yol.name, e)
        try:
            yol.replace(yol.with_name(yol.name + ".bozuk"))
        except OSError:
            pass
        return yoksa


def yaz(yol: Path, veri):
    with kilit:
        yol.parent.mkdir(parents=True, exist_ok=True)
        gecici = yol.with_name(yol.name + ".yeni")
        fd = os.open(gecici, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)  # içinde cihaz anahtarı olabilir
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(veri, f, ensure_ascii=False, indent=1)
        gecici.replace(yol)
