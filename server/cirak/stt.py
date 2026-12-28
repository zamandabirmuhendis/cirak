"""Konuşmayı yazıya çevirme (Whisper), hep bu makinede.

  faster-whisper   aynı süreçte, işlemcide çalışır; bilgisayar kurulumunun yolu
  whisper-server   whisper.cpp sunucusu; Jetson gibi ekran kartlı sunucular için
"""
import io
import re
import subprocess
import threading
import time

import requests

from . import ayarlar
from .config import YEREL, bolum

cfg = bolum("stt")
URL = cfg.get("url", "http://127.0.0.1:8300/inference")
MOTOR = cfg.get("motor") or ("faster-whisper" if YEREL else "whisper-server")
_model = None
_kilit = threading.Lock()
# Whisper sessizlikte bazen altyazı kalıbı ya da ipucunun kendisini yazar
UYDURMA = re.compile(r"^altyazı|abone ol|izlediğiniz için|^teşekkürler\W*$|^evdeki asistanın adı", re.I)


class Hazir_Degil(RuntimeError):
    pass


def to_wav(data: bytes) -> bytes:
    if data[:4] == b"RIFF":
        return data
    return subprocess.run(["ffmpeg", "-loglevel", "error", "-i", "pipe:0", "-ar", "16000", "-ac", "1", "-f", "wav", "pipe:1"],
                          input=data, capture_output=True, timeout=20, check=True).stdout


def _yerel(data: bytes, ipucu: str) -> str:
    """faster-whisper sesi kendi açar, ffmpeg gerekmez."""
    global _model
    with _kilit:
        if _model is None:
            from .yerel import kulak_yolu
            if not (yol := kulak_yolu()):
                raise Hazir_Degil("Ses tanıma henüz kurulu değil. Ayarlar'dan kurabilirsin.")
            from faster_whisper import WhisperModel
            _model = WhisperModel(str(yol), device="cpu", compute_type="int8")
        parcalar, _ = _model.transcribe(io.BytesIO(data), language="tr", initial_prompt=ipucu, beam_size=1,
                                        without_timestamps=True, condition_on_previous_text=False)
        return " ".join(p.text.strip() for p in parcalar if not (p.no_speech_prob > 0.6 and p.avg_logprob < -0.8)).strip()


def cevir(data: bytes) -> dict:
    t0 = time.time()
    # Adı düz bir cümleyle anlatmak şart: "Çırak, ışığı aç." gibi komutla verince Whisper ilk harfleri bozuyordu ("Ğırak")
    ipucu = cfg.get("prompt") or f"Evdeki asistanın adı {ayarlar.uyandirma_sozu()}. Işığı aç, prizi kapat, saat kaç gibi sözler söylenir."
    if MOTOR == "faster-whisper":
        text = _yerel(data, ipucu)
    else:
        r = requests.post(URL, files={"file": ("a.wav", to_wav(data), "audio/wav")},
                          data={"response_format": "json", "language": "tr", "prompt": ipucu}, timeout=30)
        r.raise_for_status()
        text = (r.json().get("text") or "").strip()
    if UYDURMA.search(text) and len(text) < 100:
        text = ""
    return {"text": text, "ms": round((time.time() - t0) * 1000)}
