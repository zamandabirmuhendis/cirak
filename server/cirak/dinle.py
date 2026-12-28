"""Sürekli dinleme. İstemci mikrofonu 16 kHz mono int16 olarak WebSocket'ten akıtır; burada üç iş yapılır:

  1) Uyandırma sözü. Eğitilmiş bir model yoktur, bu yüzden söz Ayarlar'dan istediğin gibi değişir: konuşma parçası sessizlikten
     ayrılır, Whisper yazıya çevirir, ilk sözler uyandırma sözüne benziyorsa uyanılır. Benzemeyen konuşma o an atılır,
     hiçbir yere yazılmaz.
  2) Komut kaydı. Uyandıktan (ya da istemci "listen" deyince) sonra sessizliğe kadar kaydedilir ve yazıya çevrilir.
  3) Çift alkış. Uyandıktan sonraki birkaç saniyede gelirse alkış sahnesini başlatır.

İstemciye giden olaylar: ready, level, wake, listening, final, clap, idle, error.
"""
import asyncio
import io
import logging
import threading
import wave

import numpy as np

from . import ayarlar, stt
from .config import bolum
from .dil import ayikla

log = logging.getLogger("cirak.dinle")
cfg = bolum("wake")
SR = 16000
ONCE = 0.4                                          # konuşma başlamadan önceki bu kadar saniye de alınır (ilk hece kesilmesin)
SUS = float(cfg.get("end_silence", 0.7))            # bu kadar sessizlik = söz bitti
EN_UZUN = 8.0                                       # uyandırma ararken bir parça en çok bu kadar sürer


def wav(x: np.ndarray) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(x.astype(np.int16).tobytes())
    return buf.getvalue()


class Dinleyici:
    """Bir istemci bağlantısı. Zaman, gelen ses örneklerinden sayılır; ağ yavaşlasa da ölçü bozulmaz."""

    def __init__(self, gonder, uyandirma=True, dongu=None):
        self.gonder, self.dongu, self.uyandirma = gonder, dongu, uyandirma
        self.kilit = threading.RLock()
        self.t = self.son_seviye = 0.0
        self.once = np.zeros(0, np.int16)
        self.gurultu = 200.0
        self.parca: list[np.ndarray] = []        # süren konuşma
        self.konusuyor = False
        self.ust_uste = 0                        # art arda gelen sesli parça sayısı
        self.sessiz = 0.0
        self.dolu = 0.0                          # parçadaki sesli süre
        self.kayit = False                       # komut kaydı sürüyor mu
        self.kayit_t = 0.0
        self.bekleyen: np.ndarray | None = None  # yazıya çevrilmeyi bekleyen parça (en yenisi)
        self.mesgul = False
        self.alkis = {"zemin": 300.0, "son": -9.0, "ilk": -9.0, "oldu": -99.0}
        self.alkis_acik = -1.0                   # bu ana kadar alkış geçerli

    def olay(self, **e):
        asyncio.run_coroutine_threadsafe(self.gonder(e), self.dongu)

    # ---------- komut kaydı ----------
    def basla(self, neden="istemci"):
        with self.kilit:
            if self.kayit or not self.konusuyor:  # uyanınca süren konuşma komutun başıdır, atılmaz
                self._al()
            self.kayit, self.kayit_t = True, self.t
        self.olay(t="listening", why=neden)

    def bitir(self, gonder=True):
        with self.kilit:
            if not self.kayit:
                return
            ses, dolu = self._al()
            self.kayit = False
        if not gonder or dolu < 0.15:
            self.olay(t="idle")
            return
        threading.Thread(target=self._komut, args=(ses,), daemon=True).start()

    def _al(self) -> tuple[np.ndarray, float]:
        x, dolu = (np.concatenate(self.parca) if self.parca else np.zeros(0, np.int16)), self.dolu
        self.parca, self.konusuyor, self.sessiz, self.ust_uste, self.dolu = [], False, 0.0, 0, 0.0
        return x, dolu

    def _komut(self, ses):
        try:
            r = stt.cevir(wav(ses))
            yazi = r["text"]
            if self.uyandirma:  # "Çırak… Çırak ışığı aç" denirse söz ikinci kez komuta karışmasın
                uyandi, kalan = ayikla(yazi, ayarlar.uyandirma_sozu())
                yazi = kalan if uyandi and kalan else yazi
            self.olay(t="final", text=yazi, ms=r["ms"])
        except Exception as e:
            self._hata(e)

    def _hata(self, e):
        log.warning("ses tanıma hatası: %s", e)
        self.olay(t="error", text=str(e) if isinstance(e, stt.Hazir_Degil) else "Ses tanıma şu an çalışmıyor.")

    # ---------- uyandırma ----------
    def _ara(self, ses):
        """Tek iş parçacığı çalışır; yetişemezse aradaki eski parçalar atlanır, en yenisi denenir."""
        while ses is not None:
            try:
                r = stt.cevir(wav(ses))
                uyandi, kalan = ayikla(r["text"], ayarlar.uyandirma_sozu())
            except Exception as e:
                self.uyandirma = self.mesgul = False
                self._hata(e)
                return
            with self.kilit:
                ses, self.bekleyen = self.bekleyen, None
                bos = not self.kayit
                if uyandi or ses is None:
                    self.mesgul = False
            if not uyandi:
                continue
            if bos:
                self.alkis_acik = self.t + 6
                self.olay(t="wake")
                if kalan:
                    self.olay(t="final", text=kalan, ms=r["ms"])
                elif ses is not None:  # komut, biz sözü çözerken söylenip bitmiş
                    self.olay(t="listening", why="uyandırma")
                    self._komut(ses)
                else:
                    self.basla("uyandırma")
            return

    def _parca_bitti(self):
        ses, dolu = self._al()
        if dolu < 0.2:  # tıkırtı
            return
        if self.mesgul:
            self.bekleyen = ses
            return
        self.mesgul = True
        threading.Thread(target=self._ara, args=(ses,), daemon=True).start()

    # ---------- alkış ----------
    def _alkis(self, x):
        g = np.abs(x.astype(np.int32))
        tepe, rms, a = int(g.max()), float(np.sqrt(np.mean(g.astype(np.float64) ** 2)) + 1), self.alkis
        if not (tepe > 12000 and tepe > 10 * a["zemin"] and tepe > 6 * rms):
            a["zemin"] = 0.97 * a["zemin"] + 0.03 * rms
            return
        if self.t - a["son"] < 0.12 or self.t - a["oldu"] < 15:
            return
        a["son"] = self.t
        if 0.15 < self.t - a["ilk"] < 0.9:
            a["ilk"] = -9.0
            if self.t < self.alkis_acik:  # tek başına alkış bir şey açmaz; önce uyandırma sözü denmiş olmalı
                a["oldu"], self.alkis_acik = self.t, -1.0
                self.bitir(gonder=False)
                self.olay(t="clap")
        else:
            a["ilk"] = self.t

    # ---------- akış ----------
    def besle(self, veri: bytes):
        x = np.frombuffer(veri[:len(veri) // 2 * 2], dtype=np.int16)
        if not len(x):
            return
        with self.kilit:
            sure = len(x) / SR
            self.t += sure
            rms = float(np.sqrt(np.mean(x.astype(np.float64) ** 2)))
            if self.t - self.son_seviye > 0.08:
                self.son_seviye = self.t
                self.olay(t="level", v=round(min(1.0, max(0.0, (20 * np.log10(max(rms, 1)) - 30) / 45)), 3))
            self._alkis(x)
            if not self.kayit and not self.uyandirma:
                return
            if rms > max(350.0, self.gurultu * 3):
                self.ust_uste += 1
                self.sessiz = 0.0
                if self.konusuyor or self.ust_uste > 1:
                    self.dolu += sure
            else:
                self.ust_uste = 0
                self.sessiz += sure
                self.gurultu = 0.95 * self.gurultu + 0.05 * rms
            if not self.konusuyor and self.ust_uste >= 2:
                self.konusuyor = True
                self.parca = [self.once]
            if self.konusuyor:
                self.parca.append(x)
            self.once = np.concatenate([self.once, x])[-int(SR * ONCE):]
            if self.kayit:
                gecen = self.t - self.kayit_t
                if (self.konusuyor and self.sessiz > SUS) or (not self.konusuyor and gecen > 6) or gecen > 20:
                    self.bitir()
            elif self.konusuyor and (self.sessiz > SUS or sum(map(len, self.parca)) > EN_UZUN * SR):
                self._parca_bitti()
