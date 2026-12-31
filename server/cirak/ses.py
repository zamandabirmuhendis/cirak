"""Sesli okuma. "cihaz": istemci kendi Türkçe sesiyle okur (varsayılan; kurulum gerekmez). Ötekiler eklenen seslerdir.

Eklenen ses bir Piper sesidir: `ad.onnx` ve `ad.onnx.json`. <veri>/sesler/ içinde durur; Ayarlar'dan eklenir ve silinir.
Bu sesleri okuyan motor (piper-tts) Çırak'ın parçası değildir. Lisansı GPL-3.0 olduğu için ayrı durur ve kullanıcı ilk sesini
eklerken <veri>/ek-paketler/ içine kurulur. Kendi sesini hazırlamak: docs/kendi-sesin.md
"""
import importlib
import importlib.util
import io
import json
import logging
import os
import re
import shutil
import subprocess
import sys
import threading
import wave
from pathlib import Path

import requests

from . import ayarlar
from .config import VERI, bolum
from .dil import buyuk_bas, sade
from .okunus import okunus

log = logging.getLogger("cirak.ses")
KLASOR = VERI / "sesler"
EK = VERI / "ek-paketler"
CIHAZ = {"id": "cihaz", "ad": "Bu cihazın kendi sesi"}
MOTOR_MB = 35
HAZIR = json.loads((Path(__file__).parent / "modeller.json").read_text(encoding="utf-8"))["sesler"]
EN_BUYUK = 400_000_000
BOS = {"asama": "", "yazi": "", "inen": 0, "toplam": 0, "hata": "", "bitti": "", "hazir": ""}
IS = dict(BOS)                          # süren indirme. asama: "" | suruyor | hata; bitti: yeni eklenen sesin kimliği
_yuklu: dict = {}
_kilit = threading.RLock()


# ---------------- sesler ----------------

def _ayar(model: Path) -> dict:
    try:
        d = json.loads(model.with_name(model.name + ".json").read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def _sesler() -> dict[str, dict]:
    c, out = bolum("tts"), {}
    if c.get("piper_model"):
        out["piper"] = {"ad": "Piper", "model": c["piper_model"]}
    for k, v in (c.get("piper_voices") or {}).items():
        out[k] = {"ad": v.get("ad", k), "model": v["model"], "len": float(v.get("len", 1.0))}
    for f in sorted(KLASOR.glob("*.onnx")) if KLASOR.exists() else []:
        ad = _ayar(f).get("cirak_ad") or buyuk_bas(f.stem.replace("-", " ").replace("_", " "))
        out.setdefault(f.stem, {"ad": str(ad)[:40], "model": str(f), "silinir": True})
    out = {k: {**v, "model": Path(v["model"]).expanduser()} for k, v in out.items()}
    return {k: v for k, v in out.items() if v["model"].exists()}


def liste() -> list[dict]:
    """Seçilebilecek sesler."""
    return [CIHAZ] + ([{"id": k, "ad": v["ad"]} for k, v in _sesler().items()] if motor_var() else [])


def ozet() -> dict:
    """Ayarlar'daki ses ekleme penceresinin gösterdiği her şey."""
    eklenen = {k: v for k, v in _sesler().items() if v.get("silinir")}
    var, motor = {_ayar(v["model"]).get("cirak_hazir"): k for k, v in eklenen.items()}, motor_var()
    return {"motor": {"var": motor, "mb": MOTOR_MB}, "is": dict(IS), "sesler": liste(), "klasor": str(KLASOR),
            "hazir": [{**{a: h[a] for a in ("id", "ad", "aciklama", "lisans", "sayfa")}, "ses": var.get(h["id"], ""),
                       "mb": round(h["bayt"] / 1e6) + (0 if motor else MOTOR_MB)} for h in HAZIR],
            "eklenen": [{"id": k, "ad": v["ad"], "mb": round(v["model"].stat().st_size / 1e6)} for k, v in eklenen.items()]}


def kimlik_ver(ad: str) -> str:
    """Kullanıcının verdiği addan dosya adı: "Dedemin sesi" → dedemin-sesi"""
    ad = re.sub(r"\s+", " ", ad).strip()
    k = re.sub(r"[^a-z0-9]+", "-", sade(ad)).strip("-")[:40]
    if not k or len(ad) > 40:
        raise ValueError("Sese kısa bir ad ver")
    if k in _sesler() or k == "cihaz":
        raise ValueError("Bu adda bir ses zaten var")
    return k


def ayar_denetle(d: dict) -> str:
    """Yanlış dosyayı baştan yakalar. Dönen yazı bir uyarıdır; boşsa sorun yok."""
    ses, harf = d.get("audio"), d.get("phoneme_id_map")
    if not (isinstance(ses, dict) and isinstance(ses.get("sample_rate"), int) and isinstance(harf, dict) and harf):
        raise ValueError("Bu .json dosyası bir Piper sesine ait değil. Sesin yanında gelen .onnx.json dosyasını seç.")
    dil = str((d.get("language") or {}).get("code") or (d.get("espeak") or {}).get("voice") or "")
    return "" if not dil or dil.lower().startswith("tr") else f"Bu ses Türkçe için eğitilmemiş ({dil}). Okur ama yabancı aksanla."


def ekle(ad: str, ayar: dict, onnx: Path, **ek) -> dict:
    """onnx: yüklenen geçici dosya. Ses ancak gerçekten konuşabiliyorsa listeye girer."""
    kid, uyari = kimlik_ver(ad), ayar_denetle(ayar)
    with onnx.open("rb") as f:
        bas = f.read(2)
    if onnx.stat().st_size < 1_000_000 or bas[:1] != b"\x08":  # ONNX dosyası sürüm alanıyla başlar
        raise ValueError("Bu dosya bir ses modeli değil ya da eksik. .onnx uzantılı büyük dosyayı seç.")
    KLASOR.mkdir(parents=True, exist_ok=True)
    model = KLASOR / f"{kid}.onnx"
    model.with_name(model.name + ".json").write_text(
        json.dumps({**ayar, **ek, "cirak_ad": re.sub(r"\s+", " ", ad).strip()}, ensure_ascii=False), encoding="utf-8")
    onnx.replace(model)
    if motor_var():
        try:
            if not uret("Merhaba.", kid):
                raise RuntimeError("ses çıkmadı")
        except Exception as e:
            log.warning("eklenen ses çalışmadı: %r", e)
            _dosyalari_sil(model)
            raise ValueError("Bu ses açılamadı. İki dosyanın aynı sese ait olduğundan emin ol.") from None
    return {"id": kid, "uyari": uyari}


def _dosyalari_sil(model: Path):
    with _kilit:
        _yuklu.pop(model, None)
    for f in (model, model.with_name(model.name + ".json")):
        f.unlink(missing_ok=True)


def sil(kid: str):
    s = _sesler().get(kid)
    if not s or not s.get("silinir"):
        raise KeyError(kid)
    if ayarlar.al("ses") == kid:
        ayarlar.yaz({"ses": "cihaz"})
    _dosyalari_sil(s["model"])


# ---------------- motor ----------------

def _piper():
    """piper-tts 1.9'dan beri paketin adı piper_tts; daha eskisinde piper."""
    if EK.exists() and str(EK) not in sys.path:
        sys.path.append(str(EK))
        importlib.invalidate_caches()
    for ad in ("piper_tts", "piper"):
        if importlib.util.find_spec(ad):
            return importlib.import_module(ad)
    return None


def motor_var() -> bool:
    if EK.exists() and str(EK) not in sys.path:
        sys.path.append(str(EK))
        importlib.invalidate_caches()
    return any(importlib.util.find_spec(ad) for ad in ("piper_tts", "piper"))


def _pip(hedef: Path) -> list[str]:
    py = Path(sys.executable)
    if py.name.lower() == "pythonw.exe":
        py = py.with_name("python.exe")
    k = [str(py), "-m", "pip", "install", "--target", str(hedef), "--only-binary", ":all:", "--no-input", "--no-cache-dir",
         "--disable-pip-version-check", "piper-tts>=1.3,<2", "pathvalidate>=3,<4"]
    # onnxruntime ses tanımayla birlikte zaten kuruludur; varsa ikinci kopyası inmesin
    return k + (["--no-deps"] if importlib.util.find_spec("onnxruntime") else [])


def _basla(is_, *a):
    with _kilit:
        if IS["asama"] == "suruyor":
            raise ValueError("Bir indirme zaten sürüyor")
        IS.update(BOS, asama="suruyor", yazi="Hazırlanıyor")

    def calis():
        try:
            is_(*a)
            IS.update(asama="", yazi="")
        except requests.RequestException as e:
            log.warning("ses indirme: %r", e)
            IS.update(asama="hata", hata="İndirme yarıda kaldı. İnternetini kontrol edip yeniden dene.")
        except Exception as e:
            log.warning("ses indirme: %r", e)
            IS.update(asama="hata", hata=str(e) if isinstance(e, (RuntimeError, ValueError)) else "Olmadı, yeniden dener misin?")
    threading.Thread(target=calis, daemon=True).start()


def motor_kur():
    if not motor_var():
        _basla(_motor_kur)


def hazir_indir(hid: str):
    """Hazır sesi tek seferde getirir: gerekiyorsa motor, sonra ses."""
    h = next((x for x in HAZIR if x["id"] == hid), None)
    if not h:
        raise KeyError(hid)
    kimlik_ver(h["ad"])
    _basla(_hazir_indir, h)


def _hazir_indir(h: dict):
    from .yerel import indir
    if not motor_var():
        _motor_kur()
    IS.update(yazi="Ses iniyor", toplam=h["bayt"], hazir=h["id"])
    r = requests.get(h["url"] + ".json", timeout=30)
    r.raise_for_status()
    gecici = KLASOR / f"{h['id']}.gelen"
    indir(h["url"], gecici, h["sha256"], h["bayt"], lambda n: IS.update(inen=n))
    try:
        IS["bitti"] = ekle(h["ad"], r.json(), gecici, cirak_hazir=h["id"])["id"]
    finally:
        gecici.unlink(missing_ok=True)


def _motor_kur():
    IS.update(yazi="Sesleri okuyan program iniyor", toplam=0)
    gecici = EK.with_name(EK.name + ".yeni")
    shutil.rmtree(gecici, ignore_errors=True)
    ek = {"creationflags": subprocess.CREATE_NO_WINDOW} if os.name == "nt" else {}
    r = subprocess.run(_pip(gecici), capture_output=True, text=True, timeout=900, stdin=subprocess.DEVNULL, **ek)
    if r.returncode:
        log.warning("ses motoru kurulamadı: %s", (r.stderr or r.stdout)[-800:])
        raise RuntimeError("Sesleri okuyan program indirilemedi. İnternetini kontrol edip yeniden dene.")
    shutil.rmtree(EK, ignore_errors=True)
    gecici.replace(EK)
    if not _piper():
        raise RuntimeError("Sesleri okuyan program indi ama açılamadı.")


def _yukle(model: Path):
    with _kilit:
        if model not in _yuklu:
            _yuklu.clear()  # bellekte tek ses dursun
            _yuklu[model] = _piper().PiperVoice.load(str(model))
        return _yuklu[model]


def isit():
    """Seçili sesi açılışta yükle; ilk cevap beklemesin."""
    try:
        if motor_var() and (s := _sesler().get(ayarlar.al("ses"))):
            _yukle(s["model"])
    except Exception as e:
        log.warning("ses yüklenemedi: %s", e)


def uret(yazi: str, ad: str = "", hiz: float = 0) -> bytes | None:
    """WAV döner; None ise istemci cihazın kendi sesiyle okur."""
    ad = ad or ayarlar.al("ses")
    s = _sesler().get(ad) if ad != "cihaz" and motor_var() else None
    if not s:
        return None
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        _yukle(s["model"]).synthesize_wav(okunus(yazi[:1000]), w, syn_config=_piper().SynthesisConfig(
            length_scale=s.get("len", 1.0) / (hiz or ayarlar.al("ses_hizi"))))
    buf.seek(0)
    with wave.open(buf) as r:
        p, kare = r.getparams(), r.readframes(r.getnframes())
    # başa 150 ms sessizlik: hoparlör ya da Bluetooth uyanırken ilk hece kesilmesin
    out = io.BytesIO()
    with wave.open(out, "wb") as w:
        w.setparams(p)
        w.writeframes(b"\0" * (p.framerate * 15 // 100 * p.sampwidth * p.nchannels) + kare)
    return out.getvalue()
