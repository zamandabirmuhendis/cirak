"""Tuya / Smart Life Wi-Fi prizler ve lambalar, ev ağı üzerinden. Bulut kullanmaz.

Cihaz numarası ve yerel anahtar bir kez Tuya'nın geliştirici sayfasından alınır: docs/cihazlar.md
"""
import threading
import time

from ..alan import Alan
from .base import Surucu

_baglantilar: dict = {}  # aynı üçlü prizin çıkışları tek bağlantıyı paylaşır
_kilit = threading.Lock()


class Tuya(Surucu):
    KIMLIK = "tuya"
    AD = "Tuya / Smart Life"
    ACIKLAMA = "Smart Life ya da Tuya uygulamasıyla kurulan Wi-Fi prizler. Ev ağından yönetilir, buluta çıkmaz."
    ARAMA = "Ağdaki Tuya cihazlarını bul"
    ALANLAR = [
        Alan("device_id", "Cihaz numarası", zorunlu=True, ortak=True),
        Alan("ip", "IP adresi", "Ev ağındaki adresi.", zorunlu=True, ortak=True, ornek="192.168.1.40"),
        Alan("local_key", "Yerel anahtar", "Tuya geliştirici sayfasından bir kez alınır.", zorunlu=True, gizli=True, ortak=True),
        Alan("version", "Protokol sürümü", tur="secim", varsayilan="3.3", secenekler=["3.1", "3.3", "3.4", "3.5"], ortak=True),
        Alan("cikis", "Çıkış numarası", "Tekli prizde 1. Üçlü prizde 1, 2 ya da 3.", tur="sayi", varsayilan=1),
    ]

    def __init__(self, ayar):
        super().__init__(ayar)
        self.cikis = str(int(ayar.get("cikis") or 1))
        anahtar = (ayar["device_id"], ayar["ip"], ayar["local_key"], str(ayar.get("version") or "3.3"))
        with _kilit:
            if anahtar not in _baglantilar:
                import tinytuya
                d = tinytuya.OutletDevice(anahtar[0], anahtar[1], anahtar[2])
                d.set_version(float(anahtar[3]))
                d.set_socketPersistent(True)
                d.set_socketTimeout(3)
                _baglantilar[anahtar] = (d, threading.Lock())
        self.dev, self.kilit = _baglantilar[anahtar]

    def yaz(self, acik):
        # Prizin Wi-Fi'si arada kopuyor ve art arda komutlarda cevap kaybolabiliyor: doğrula, gerekirse yeniden dene
        with self.kilit:
            for _ in range(4):
                r = self.dev.set_value(self.cikis, bool(acik))
                if isinstance(r, dict) and "Error" not in r and (r.get("dps") or {}).get(self.cikis) == bool(acik):
                    return
                time.sleep(0.25)
                if self._dps().get(self.cikis) == bool(acik):
                    return
                self.dev.set_socketPersistent(False)
                self.dev.set_socketPersistent(True)
        raise RuntimeError("priz cevap vermedi")

    def _dps(self) -> dict:
        st = self.dev.status()
        return (st.get("dps") or {}) if isinstance(st, dict) else {}

    def oku(self):
        with self.kilit:
            v = self._dps().get(self.cikis)
        return v if isinstance(v, bool) else None

    @classmethod
    def ara(cls, ayar):
        import tinytuya
        bulunan = tinytuya.deviceScan(verbose=False, maxretry=6) or {}
        return [{"ad": f"Tuya cihazı {ip}", "ayar": {"device_id": d.get("gwId", ""), "ip": ip, "version": str(d.get("version") or "3.3")}}
                for ip, d in bulunan.items()]
