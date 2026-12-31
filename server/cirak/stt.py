"""Konuşmayı yazıya çevirme (Whisper), hep bu makinede.

  faster-whisper   aynı süreçte, işlemcide çalışır; bilgisayar kurulumunun yolu
  whisper-server   whisper.cpp sunucusu; Jetson gibi ekran kartlı sunucular için
"""
import io
import re
import subprocess
import sys
import threading
import time
import types
import wave

import numpy as np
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


def dalga(data: bytes) -> np.ndarray:
    """Sesi 16 kHz tek kanallı diziye çevirir; ffmpeg gerekmez.

    faster-whisper 1.2'nin kendi açıcısı PyAV'a, yeni sürümlerinde kaldırılan bir ayar (metadata_errors) veriyor ve
    "Ses tanıma şu an çalışmıyor" hatasına düşüyordu. Bu yüzden ses ona hazır dizi olarak verilir.
    """
    try:  # mikrofondan gelen ses hep böyledir
        with wave.open(io.BytesIO(data)) as w:
            if (w.getnchannels(), w.getsampwidth(), w.getframerate()) == (1, 2, 16000):
                return np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    except (wave.Error, EOFError):
        pass
    try:
        import av
        cevirici, parca = av.AudioResampler(format="s16", layout="mono", rate=16000), []
    except (ImportError, AttributeError):  # kurulum dosyalarında PyAV yoktur (deploy/paket/topla.py)
        raise Hazir_Degil("Bu ses biçimini açamıyorum. 16 kHz, tek kanallı wav gönder.") from None
    with av.open(io.BytesIO(data)) as k:
        for kare in k.decode(audio=0):
            parca += cevirici.resample(kare)
    parca += cevirici.resample(None)
    return np.concatenate([p.to_ndarray().reshape(-1) for p in parca] or [np.zeros(0, np.int16)]).astype(np.float32) / 32768


def _yerel(data: bytes, ipucu: str) -> str:
    global _model
    with _kilit:
        if _model is None:
            from .yerel import kulak_yolu
            if not (yol := kulak_yolu()):
                raise Hazir_Degil("Ses tanıma henüz kurulu değil. Ayarlar'dan kurabilirsin.")
            try:  # faster-whisper açılırken PyAV'ı ister ama yalnız dosya açarken kullanır; ses ona hazır dizi olarak gidiyor
                import av  # noqa: F401
            except ImportError:
                sys.modules["av"] = types.ModuleType("av")
            from faster_whisper import WhisperModel
            _model = WhisperModel(str(yol), device="cpu", compute_type="int8")
        parcalar, _ = _model.transcribe(dalga(data), language="tr", initial_prompt=ipucu, beam_size=1,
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
