"""Home Assistant: oradaki her lamba, priz ve anahtar Çırak'tan da yönetilir. Marka fark etmez."""
import requests

from ..alan import Alan
from .base import Surucu

ALANLAR_HA = ("light", "switch", "fan", "input_boolean", "media_player", "climate")


class HomeAssistant(Surucu):
    KIMLIK = "homeassistant"
    AD = "Home Assistant"
    ACIKLAMA = "Evinde Home Assistant çalışıyorsa oradaki cihazları kullan."
    ARAMA = "Home Assistant'taki cihazları getir"
    ALANLAR = [
        Alan("url", "Adres", zorunlu=True, ortak=True, ornek="http://192.168.1.10:8123"),
        Alan("token", "Erişim jetonu", "Home Assistant'ta Profil > Güvenlik > Uzun ömürlü erişim jetonları.",
             zorunlu=True, gizli=True, ortak=True),
        Alan("varlik", "Varlık", zorunlu=True, ornek="light.salon"),
    ]

    def _iste(self, yontem: str, yol: str, **k):
        return _iste(self.ayar, yontem, yol, **k)

    def yaz(self, acik):
        self._iste("POST", f"/api/services/homeassistant/turn_{'on' if acik else 'off'}", json={"entity_id": self.ayar["varlik"]})

    def oku(self):
        s = self._iste("GET", f"/api/states/{self.ayar['varlik']}").json().get("state")
        return None if s in (None, "unavailable", "unknown") else s not in ("off", "standby", "idle")

    @classmethod
    def ara(cls, ayar):
        out = []
        for v in _iste(ayar, "GET", "/api/states").json():
            eid = v.get("entity_id", "")
            if eid.split(".")[0] in ALANLAR_HA:
                out.append({"ad": (v.get("attributes") or {}).get("friendly_name") or eid, "ayar": {"varlik": eid}})
        return sorted(out, key=lambda x: x["ad"].lower())


def _iste(ayar: dict, yontem: str, yol: str, **k):
    url = str(ayar.get("url", "")).rstrip("/")
    if not url.startswith(("http://", "https://")):
        raise ValueError("Adres http:// ya da https:// ile başlamalı")
    # yönlendirme izlenmez: jeton başka bir adrese gitmesin
    r = requests.request(yontem, url + yol, headers={"Authorization": f"Bearer {ayar.get('token', '')}"}, timeout=5,
                         allow_redirects=False, **k)
    if r.status_code in (401, 403):
        raise RuntimeError("Home Assistant erişim jetonunu kabul etmedi")
    if r.status_code != 200 and r.status_code != 201:
        raise RuntimeError(f"Home Assistant {r.status_code} cevabı verdi")
    return r
