<p align="center"><img src="clients/web/icons/icon-192.png" width="112" alt="Çırak'ın logosu: sarı kepli, iki gözlü bir konuşma balonu"></p>

<h1 align="center">Çırak</h1>

<p align="center"><b>Türkçe konuşan, kendi bilgisayarında çalışan kişisel asistan.</b><br>
Işığı açar, hatırlatır, sohbet eder. Abonelik istemez, konuşmaların evinde kalır.</p>

<p align="center">
<a href="https://github.com/zamandabirmuhendis/cirak/actions/workflows/ci.yml"><img alt="Testler" src="https://github.com/zamandabirmuhendis/cirak/actions/workflows/ci.yml/badge.svg"></a>
<a href="LICENSE"><img alt="Lisans: Apache-2.0" src="https://img.shields.io/badge/lisans-Apache--2.0-3159A6"></a>
<img alt="Python 3.10–3.13" src="https://img.shields.io/badge/python-3.10–3.13-3159A6">
<img alt="Mac, Windows, Jetson" src="https://img.shields.io/badge/çalıştığı%20yer-Mac%20%7C%20Windows%20%7C%20Jetson-FFC145">
</p>

<p align="center"><a href="#kurulum">Kurulum</a> · <a href="docs/README.md">Belgeler</a> · <a href="docs/eklenti-yazma.md">Eklenti yaz</a> · <a href="README.en.md">English</a></p>

![Çırak'ın sohbet ekranı](docs/gorsel/sohbet.png)

## Neler yapar?

| | |
| --- | --- |
| **Konuşur** | "Çırak" de ve ne istediğini söyle. Uyandırma sözünü istediğin gibi değiştirirsin. Yazarak da kullanabilirsin. |
| **Evi yönetir** | Tuya / Smart Life prizler, Home Assistant'taki her cihaz ve web adresiyle çalışan devreler (Shelly, Tasmota, ESP32). |
| **Sahne kurar** | "Eve geldim" dersin; ışık açılır, seni karşılar. Sahneleri uygulamadan kurarsın. |
| **Hatırlatır** | "Yarın 9'da faturayı hatırlat", "her gün 23.00'te ışığı kapat". |
| **Seni tanır** | Ona anlattıklarını hatırlar. Ne bildiğini açıp görür, düzeltir ya da silersin. |
| **Büyür** | Yeni bir beceri tek bir Python dosyasıdır. Kaydedersin, uygulamadan açarsın, hemen çalışır. |

<p align="center">
<img src="docs/gorsel/evim.png" width="66%" alt="Evim ekranı: cihazlar ve sahneler">
<img src="docs/gorsel/telefon.png" width="22%" alt="Telefonda sohbet ekranı">
</p>

## Kurulum

### Kendi bilgisayarında

En az 8 GB bellek ve yaklaşık 5 GB boş yer gerekir. Akıllı priz ya da başka bir cihaz şart değildir.

| | İndir | Sonra |
| --- | --- | --- |
| **Mac** (Apple M serisi) | [Cirak-….dmg](https://github.com/zamandabirmuhendis/cirak/releases/latest) | Çırak'ı Uygulamalar klasörüne sürükle ve aç |
| **Windows** (64 bit) | [Cirak-…-Kurulum.exe](https://github.com/zamandabirmuhendis/cirak/releases/latest) | Çift tıkla, kurulumu izle |

Çırak açılınca seni karşılar: adını sorar, modeli indirir ve gezdirir. İlk kurulumda yaklaşık 3 GB iner; yarıda kalırsa kaldığı yerden sürer. Sonraki açılışlarda internet gerekmez.

Kurulum dosyaları Apple ve Microsoft onaylı değildir, ilk açılışta uyarı çıkar. Nasıl geçileceği ve kaynak koddan çalıştırma: [docs/kurulum.md](docs/kurulum.md).

### Evde bir sunucuda (Jetson)

JetPack 6 kurulu bir Jetson Orin Nano 8 GB üzerinde Çırak hep açık durur; telefon, tablet ve bilgisayar ona bağlanır.

```bash
git clone https://github.com/zamandabirmuhendis/cirak ~/cirak
~/cirak/deploy/jetson/install.sh
```

Betik sonunda bir eşleştirme bağlantısı yazdırır. Bağlantıyı telefonunda açman yeter. Mac uygulaması, telefon ve evden uzakta kullanım: [docs/kurulum.md](docs/kurulum.md).

## Kendine göre değiştir

- **Ayarlardan:** adı, sana hitabı, konuşma tarzı, sesi, rengi, uyandırma sözü, sabah özeti.
- **Kendi sesinle:** ses dosyanı uygulamadan eklersin. Kendi sesini yapmak istersen: [docs/kendi-sesin.md](docs/kendi-sesin.md).
- **Kendi modelinle:** önerilenlerden, insanların Hugging Face'te paylaştığı modellerden ya da kendi `.gguf` dosyalarından seçersin. Kendin eğitmek istersen: [docs/kendi-modelin.md](docs/kendi-modelin.md).
- **Eklentiyle:** aşağıdaki dosya çalışan bir eklentidir.

```python
import random
from cirak.eklenti import Eklenti

e = Eklenti("zar", "Zar", "İstersen senin için zar atar.", ornekler=["zar at"])

@e.kalip(r"\bzar at")
def at(m):
    return f"{random.randint(1, 6)} geldi."
```

Devamı: [Eklenti yazma](docs/eklenti-yazma.md) · [Yeni cihaz markası ekleme](docs/cihaz-surucusu.md)

## Gizlilik

Ses, yazı ve hafıza senin makinende işlenir ve orada kalır. Çırak yalnız şu durumlarda internete çıkar:

- ilk kurulumda modeli, sonra istersen ses motorunu indirirken,
- model seçerken Hazır modeller sekmesini açtığında (Hugging Face'teki liste gelir),
- internet isteyen bir eklentiyi sen açtığında (hava durumu eklentisi şehrini open-meteo.com'a sorar; kapalı gelir),
- evden uzakta kullanmayı sen kurduğunda.

Kullanım verisi toplanmaz. Güvenlik ayrıntıları: [SECURITY.md](SECURITY.md).

## Şu an nerede?

Sürüm 0.5. Bilinen eksikler:

- Mac'te geliştirildi. Windows'ta henüz gerçek bir bilgisayarda denenmedi; denersen [bize yaz](https://github.com/zamandabirmuhendis/cirak/issues/new/choose).
- Hazır gelen küçük model sohbette yanılabilir. Önemli bir bilgiyi ayrıca doğrula. Sık cihaz komutları ve hesap işlemleri modele bırakılmaz, kuralla çalışır.

Sıradakiler: [docs/YOL-HARITASI.md](docs/YOL-HARITASI.md)

## Katkı

Hata bildirimi, fikir, eklenti, cihaz sürücüsü… Hepsi işe yarar. Başlangıç: [CONTRIBUTING.md](CONTRIBUTING.md)

Çırak'ı [Zamanda Bir Mühendis](https://github.com/zamandabirmuhendis) kanalı geliştiriyor. Kodun büyük bölümü Claude ile birlikte yazıldı.

## Lisans

Kod [Apache-2.0](LICENSE) lisanslıdır: kullanabilir, değiştirebilir, dağıtabilirsin. Modellerin ve seslerin kendi lisansları vardır: [NOTICE](NOTICE)

Model listesindeki Bilge-9B için: Built with Bilge — https://bilge.gov.tr/license
