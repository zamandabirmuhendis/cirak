"""Sahneler: bir cümle (ya da çift alkış) birden fazla iş yapar. <veri>/sahneler.yaml'da durur, Evim ekranından düzenlenir.

Bir sahne = tetik cümleleri + açılıp kapanacak cihazlar + söylenecek sözler + müzik + istemci işleri (tam ekran…).
"""
import re
import threading
from pathlib import Path

import yaml

from . import ayarlar
from .config import CONFIG, ROOT, VERI
from .dil import kucuk

PATH = Path(CONFIG["scenes_file"]).expanduser() if CONFIG.get("scenes_file") else VERI / "sahneler.yaml"
MUZIK = VERI / "sahne-sesleri"
MUZIK_TURU = {".mp3", ".wav", ".m4a", ".ogg", ".flac"}
HAZIR = [ROOT / "scenes.yaml", ROOT / "scenes.example.yaml"]  # kullanıcı henüz düzenlemediyse
CLIENT_ACTIONS = {"tam_ekran", "parlaklik_max", "parlaklik_min", "uygulamayi_kapat"}
_lock = threading.Lock()
_cache: dict = {"mtime": None, "scenes": []}


def _compile(sc: dict) -> dict:
    pats = []
    for c in sc.get("cumleler", []) or []:
        c = str(c)
        pats.append(re.compile(c[3:]) if c.startswith("re:") else re.compile(re.escape(kucuk(c))))
    return {**sc, "_rx": pats}


def load() -> list[dict]:
    path = next((p for p in [PATH, *HAZIR] if p.exists()), PATH)
    with _lock:
        mt = (path, path.stat().st_mtime) if path.exists() else None
        if mt != _cache["mtime"]:
            data = yaml.safe_load(path.read_text(encoding="utf-8")) if mt else []
            _cache.update(mtime=mt, scenes=[_compile(s) for s in (data or []) if s.get("id")])
        return _cache["scenes"]


def public(sc: dict) -> dict:
    return {k: v for k, v in sc.items() if not k.startswith("_")}


def all_public() -> list[dict]:
    return [{**public(s), "muzik": bool(muzik(s["id"]))} for s in load()]


# ---------------- sahne sesi: kullanıcının seçtiği müzik ya da ses ----------------

def muzik(sid: str) -> Path | None:
    return next((f for u in sorted(MUZIK_TURU) if (f := MUZIK / (sid + u)).is_file()), None)


def muzik_yolu(sid: str, dosya_adi: str) -> Path:
    u = Path(dosya_adi).suffix.lower()
    if u not in MUZIK_TURU:
        raise ValueError("mp3, wav, m4a, ogg ya da flac dosyası seç")
    return MUZIK / (sid + u)


def muzik_koy(sid: str, gecici: Path, hedef: Path):
    muzik_sil(sid)
    gecici.replace(hedef)


def muzik_sil(sid: str):
    while f := muzik(sid):
        f.unlink()


def muzik_topla():
    """Silinen sahnelerin sesi diskte kalmasın."""
    var = {s["id"] for s in load()}
    for f in MUZIK.glob("*") if MUZIK.exists() else []:
        if f.stem not in var:
            f.unlink()


def save(items: list[dict]) -> None:
    """Arayüzdeki düzenleyiciden gelen listeyi doğrulayıp yaz."""
    clean = []
    seen = set()
    for s in items:
        sid = re.sub(r"[^a-z0-9_-]", "", str(s.get("id", "")).lower())[:40]
        if not sid or sid in seen:
            raise ValueError("Her sahnenin ayrı bir adı olmalı")
        seen.add(sid)
        for c in s.get("cumleler", []) or []:
            if str(c).startswith("re:"):
                try:
                    re.compile(str(c)[3:])
                except re.error as e:
                    raise ValueError(f"Düzenli ifade hatalı: {c} ({e})") from None
        clean.append({
            "id": sid,
            "ad": str(s.get("ad") or sid)[:60],
            "cumleler": [str(c)[:120] for c in (s.get("cumleler") or [])][:20],
            "alkis": bool(s.get("alkis", False)),
            "ac": [str(x) for x in (s.get("ac") or [])][:10],
            "kapat": [str(x) for x in (s.get("kapat") or [])][:10],
            "cihaz_zamani": "sozden_sonra" if s.get("cihaz_zamani") == "sozden_sonra" else "hemen",
            "soz": [str(x)[:200] for x in (s.get("soz") or [])][:5],
            "istemci": [x for x in (s.get("istemci") or []) if x in CLIENT_ACTIONS],
            "gecmisi_sil": bool(s.get("gecmisi_sil", False)),
        })
    PATH.parent.mkdir(parents=True, exist_ok=True)
    PATH.write_text(yaml.safe_dump(clean, allow_unicode=True, sort_keys=False), encoding="utf-8")


def match(msg: str):
    t = kucuk(msg).strip()
    for sc in load():
        if any(rx.search(t) for rx in sc["_rx"]):
            return sc
    return None


def by_id(sid: str):
    return next((s for s in load() if s["id"] == sid), None)


def clap_scene():
    return next((s for s in load() if s.get("alkis")), None)


def sozler(sc: dict) -> list[str]:
    """{hitap} ve {ad} ayarlardan dolar; boşsa cümleden temizce düşer ("Hoş geldin {hitap}." → "Hoş geldin.")."""
    out = []
    for s in sc.get("soz") or []:
        for k in ("hitap", "ad"):
            v = ayarlar.al(k)
            s = s.replace("{" + k + "}", v) if v else re.sub(r",?\s*\{" + k + r"\}", "", s)
        out.append(s.strip())
    return [s for s in out if s] or ["Tamam."]
