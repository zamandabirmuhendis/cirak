# Cihaz sürücüsü

Sürücü, bir markanın nasıl açılıp kapandığını bilen küçük bir sınıftır. Formu, listeyi, oda ve ad işlerini Çırak yapar.

Yazmadan önce bak: cihazın bir web adresiyle açılıp kapanıyorsa **Web adresiyle çalışan cihaz** seçeneği yeter. Home Assistant'ta varsa oradan da gelir. İkisi de [cihaz bağlama](cihazlar.md) sayfasında.

## Örnek

Bu dosya bir eklentidir. `lamba_kutusu.py` adıyla eklenti klasörüne koyup açınca, **Evim › Cihaz ekle** listesinde yeni bir tür çıkar.

```python
import requests
from cirak.alan import Alan
from cirak.devices.base import Surucu
from cirak.eklenti import Eklenti

e = Eklenti("lamba_kutusu", "Lamba kutusu", "Kendi yaptığım ESP32 lambayı bağlar.")

@e.surucu
class LambaKutusu(Surucu):
    KIMLIK = "lamba_kutusu"
    AD = "Lamba kutusu"
    ACIKLAMA = "ESP32 ile yapılmış lamba."
    ALANLAR = [Alan("ip", "IP adresi", zorunlu=True, ornek="192.168.1.70")]

    def yaz(self, acik):
        requests.post(f"http://{self.ayar['ip']}/lamba", json={"acik": acik}, timeout=4).raise_for_status()

    def oku(self):
        return requests.get(f"http://{self.ayar['ip']}/lamba", timeout=4).json()["acik"]
```

## Kurallar

- `yaz(acik)` cihazı açar ya da kapatır. Olmazsa hata fırlat; mesajını kullanıcı görür. Olmadığı hâlde "oldu" deme.
- `oku()` açıksa `True`, kapalıysa `False`, bilinmiyorsa `None` döndürür.
- İkisi de birkaç saniyede bitmeli. Her isteğe zaman aşımı koy.
- `ortak=True` olan alanlar, aynı bağlantıyı kullanan öteki cihazlara taşınır. Üçlü prizin adresi üç kez yazılmaz.
- `ARAMA` doldurup `ara(ayar)` yazarsan ekranda bir "bul" düğmesi çıkar. `[{"ad": "...", "ayar": {...}}]` döndür.

Hazır örnekler `server/cirak/devices/` içinde. En kısası `http.py`, araması olan `homeassistant.py`.

## Çekirdeğe eklemek

Yaygın bir marka için sınıfı `server/cirak/devices/` altına koy ve `devices/__init__.py` içindeki listeye ekle. Gerçek cihazda denediğini değişiklik notunda yaz: model, yazılım sürümü, ne denedin.
