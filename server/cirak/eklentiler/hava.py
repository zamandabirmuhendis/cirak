"""Hava durumu. İnternet ister: şehrinin adı ve konumu open-meteo.com'a gider (anahtar ve hesap gerekmez)."""
import time

import requests

from cirak import dil
from cirak.alan import Alan
from cirak.eklenti import Eklenti

e = Eklenti("hava", "Hava durumu", "Bugünün ve yarının havasını söyler. Bilgiyi internetten, open-meteo.com'dan alır.",
            ornekler=["hava nasıl?", "yarın yağmur var mı?"], ayarlar=[Alan("sehir", "Şehir", zorunlu=True, ornek="Rize")],
            internet=True, varsayilan=False)

KOD = {0: "açık", 1: "az bulutlu", 2: "parçalı bulutlu", 3: "kapalı", 45: "sisli", 48: "sisli", 51: "çiseli", 53: "çiseli", 55: "çiseli",
       61: "hafif yağmurlu", 63: "yağmurlu", 65: "kuvvetli yağmurlu", 66: "dondurucu yağmurlu", 67: "dondurucu yağmurlu", 71: "hafif karlı",
       73: "karlı", 75: "yoğun karlı", 77: "karlı", 80: "sağanak yağışlı", 81: "sağanak yağışlı", 82: "kuvvetli sağanak yağışlı",
       85: "kar sağanaklı", 86: "kar sağanaklı", 95: "gök gürültülü", 96: "dolulu", 99: "dolulu"}
_yer: dict = {}
_son: dict = {}


def _getir(sehir: str) -> dict:
    if sehir not in _yer:
        r = requests.get("https://geocoding-api.open-meteo.com/v1/search", params={"name": sehir, "count": 1, "language": "tr"}, timeout=6)
        r.raise_for_status()
        if not (bulunan := r.json().get("results")):
            raise ValueError(f"{sehir} adında bir yer bulamadım")
        _yer[sehir] = (bulunan[0]["latitude"], bulunan[0]["longitude"])
    t, v = _son.get(sehir, (0, None))
    if time.time() - t > 900:
        r = requests.get("https://api.open-meteo.com/v1/forecast", timeout=6, params={
            "latitude": _yer[sehir][0], "longitude": _yer[sehir][1], "current": "temperature_2m,weather_code", "timezone": "auto",
            "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max", "forecast_days": 2})
        r.raise_for_status()
        t, v = time.time(), r.json()
        _son[sehir] = (t, v)
    return v


@e.kalip(r"\bhava(?:lar)? (?:nasıl|durumu|kaç)|\b(?:yağmur|kar) (?:var mı|yağacak mı|yağar mı)|\bdışarısı (?:nasıl|kaç derece|soğuk mu|sıcak mı)")
def hava(m):
    sehir = e.ayar("sehir")
    if not sehir:
        return "Önce Eklentiler ekranından şehrini yaz, sonra havayı söyleyeyim."
    try:
        v = _getir(sehir)
    except requests.RequestException:
        return "Hava durumuna ulaşamadım, internet bağlantısı olmayabilir."
    g, yarin = v["daily"], "yarın" in m.string
    i = 1 if yarin else 0
    s = f"Yarın {dil.buyuk_bas(sehir)}" if yarin else f"{dil.buyuk_bas(sehir)} şu an {v['current']['temperature_2m']:.0f} derece. Bugün hava"
    return (f"{s} {KOD.get(g['weather_code'][i], 'değişken')}, en düşük {g['temperature_2m_min'][i]:.0f}, en yüksek {g['temperature_2m_max'][i]:.0f} "
            f"derece. Yağış ihtimali yüzde {g['precipitation_probability_max'][i] or 0}.")
