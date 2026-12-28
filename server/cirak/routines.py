"""Kendiliğinden konuşan rutinler: sabah özeti, gece açık kalan cihaz uyarısı, (isteğe bağlı) eve geliş.

Saatler uygulamadaki Ayarlar'dan gelir. Eve geliş yalnız sunucu kurulumunda, Tailscale ile çalışır (config.yaml: routines.presence_host).
"""
import asyncio
import json
import logging
import subprocess
from datetime import datetime, timedelta, timezone

from . import ayarlar, store
from .araclar import simdi
from .config import bolum
from .devices import ev
from .dil import buyuk_bas, sirala

log = logging.getLogger("cirak.rutin")
GUNLER = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"]


def _seslen(soz: str) -> str:
    kim = ayarlar.al("hitap") or ayarlar.al("ad")
    return f"{soz} {kim}" if kim else soz


def morning_summary(now: datetime) -> str:
    rems = [r for r in store.pending_reminders() if r["due_at"].startswith(now.strftime("%Y-%m-%d"))]
    bugun = now.replace(hour=0, minute=0, second=0, microsecond=0)
    utc = lambda d: d.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")  # noqa: E731  (SQLite UTC yazar)
    dun = list(dict.fromkeys(store.logs_between(utc(bugun - timedelta(days=1)), utc(bugun))))
    s = f"{_seslen('Günaydın')}, bugün {GUNLER[now.weekday()]}. "
    s += (f"Bugün {len(rems)} hatırlatıcın var: " + "; ".join(f"{r['due_at'][11:16]} {r['text']}" for r in rems[:4]) + "."
          if rems else "Bugün için hatırlatıcın yok.")
    return s + (f" Dün kaydettiklerin: {', '.join(dun[:5])}." if dun else "")


def night_check() -> str | None:
    acik = [ev.al(i)["ad"] for i, on in ev.durum().items() if on]
    return f"Saat geç oldu, {sirala(acik)} hâlâ açık. Kapatmamı istersen “hepsini kapat” de." if acik else None


def _online(host: str) -> bool | None:
    try:
        st = json.loads(subprocess.run(["tailscale", "status", "--json"], capture_output=True, timeout=5).stdout)
    except Exception:
        return None
    for p in (st.get("Peer") or {}).values():
        if host.lower() in (p.get("HostName", "") + " " + p.get("DNSName", "")).lower():
            return bool(p.get("Online"))
    return None


async def loop(notify):
    """Her dakika bakar; aynı gün aynı rutini bir kez çalıştırır."""
    yapilan: set[str] = set()
    evde, host = None, bolum("routines").get("presence_host")
    while True:
        now = simdi()
        hm, gun = now.strftime("%H:%M"), now.strftime("%Y-%m-%d")
        try:
            for ad, is_ in (("sabah", lambda: morning_summary(now)), ("gece", night_check)):
                if ayarlar.al(ad) == hm and ad + gun not in yapilan:
                    yapilan.add(ad + gun)
                    if soz := await asyncio.to_thread(is_):
                        notify(soz)
            if host and (on := await asyncio.to_thread(_online, host)) is not None:
                if evde is not None and on != evde:
                    notify(buyuk_bas(_seslen("hoş geldin" if on else "görüşürüz")) + ".")
                    if not on and (soz := await asyncio.to_thread(night_check)):
                        notify(soz)
                evde = on
        except Exception as e:  # bir rutinin hatası döngüyü durdurmasın
            log.warning("rutin hatası: %s", e)
        await asyncio.sleep(61 - simdi().second)
