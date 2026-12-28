"""Bir adrese istek atınca açılıp kapanan her şey: Shelly, Tasmota, ESPHome, kendi yaptığın ESP32 devresi…"""
import requests

from ..alan import Alan
from .base import Surucu


class Http(Surucu):
    KIMLIK = "http"
    AD = "Web adresiyle çalışan cihaz"
    ACIKLAMA = "Shelly, Tasmota, ESPHome ya da kendi yaptığın devre. Açma ve kapatma adresini yazman yeter."
    ALANLAR = [
        Alan("ac", "Açma adresi", zorunlu=True, ornek="http://192.168.1.50/cm?cmnd=Power%20On"),
        Alan("kapat", "Kapatma adresi", zorunlu=True, ornek="http://192.168.1.50/cm?cmnd=Power%20Off"),
        Alan("durum", "Durum adresi", "İsteğe bağlı. Boşsa son komut hatırlanır.", ornek="http://192.168.1.50/cm?cmnd=Power"),
        Alan("acik_yazisi", "Açıkken cevapta geçen yazı", "Durum adresinin cevabında bu yazı varsa cihaz açık sayılır.", varsayilan="ON"),
        Alan("yontem", "İstek türü", tur="secim", varsayilan="GET", secenekler=["GET", "POST"]),
    ]

    def __init__(self, ayar):
        super().__init__(ayar)
        for k in ("ac", "kapat", "durum"):
            if ayar.get(k) and not str(ayar[k]).startswith(("http://", "https://")):
                raise ValueError("Adres http:// ya da https:// ile başlamalı")
        self.son: bool | None = None

    def yaz(self, acik):
        r = requests.request(self.ayar.get("yontem") or "GET", self.ayar["ac" if acik else "kapat"], timeout=5)
        r.raise_for_status()
        self.son = acik

    def oku(self):
        if not self.ayar.get("durum"):
            return self.son
        r = requests.get(self.ayar["durum"], timeout=4)
        r.raise_for_status()
        return str(self.ayar.get("acik_yazisi") or "ON").lower() in r.text.lower()
