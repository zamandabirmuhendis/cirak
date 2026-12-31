# Kurulum

- [Kendi bilgisayarında](#kendi-bilgisayarında)
- [Jetson'da](#jetsonda)
- [Mac uygulaması](#mac-uygulaması)
- [Telefon](#telefon)
- [Evden uzakta](#evden-uzakta)
- [Sorun giderme](#sorun-giderme)

## Kendi bilgisayarında

| | |
| --- | --- |
| Bilgisayar | Apple M serisi Mac ya da 64 bit Windows 10 / 11 |
| Bellek | En az 8 GB. Dar geliyorsa tarayıcı sekmelerini kapat. |
| Disk | Yaklaşık 5 GB boş yer. Bunun 3 GB kadarı indirilir. |

### Mac

1. [Sürümler](https://github.com/zamandabirmuhendis/cirak/releases/latest) sayfasından `.dmg` dosyasını indir ve aç.
2. Çırak'ı **Uygulamalar** klasörüne sürükle, oradan aç.
3. macOS uyarırsa **Sistem Ayarları › Gizlilik ve Güvenlik › Yine de Aç** de. Uyarı, uygulamanın Apple onayı olmadığı için çıkar.

Çırak menü çubuğunda durur. ⌥Boşluk ile açılır; pencere kapalıyken de uyandırma sözünü dinleyebilir. Tamamen kapatmak için menü çubuğundaki yüze sağ tıkla ve **Çırak'tan çık** de.

### Windows

1. [Sürümler](https://github.com/zamandabirmuhendis/cirak/releases/latest) sayfasından `Kurulum.exe` dosyasını indir ve çift tıkla.
2. Mavi bir uyarı çıkarsa **Ek bilgi › Yine de çalıştır** de. Uyarı, dosyanın imzası olmadığı için çıkar.
3. Kurulum bitince Çırak ayrı bir pencerede açılır. Yönetici izni gerekmez.

Pencereyi kapatınca Çırak arkada çalışmayı sürdürür. Tamamen kapatmak için **Ayarlar › Hakkında › Çırak'ı kapat** de.

### Kaynak koddan

Kodu değiştirmek istiyorsan ya da kurulum dosyası kullanmak istemiyorsan:

1. [Python 3.12 ya da 3.13](https://www.python.org/downloads/) kur (3.10–3.13 çalışır).
2. Depoyu **Code › Download ZIP** ile indir ve klasörü aç.
3. Mac'te `baslat.command`, Windows'ta `baslat.bat` dosyasına çift tıkla. İlk seferde paketler kurulur, sonra tarayıcı açılır.

### Dosyaların nerede?

Ayarların, cihazların, hafızan, seslerin ve model tek klasördedir:

- Mac: `~/Library/Application Support/Çırak/sunucu`
- Windows: `%LOCALAPPDATA%\Çırak`

Bu klasörün kopyası yedeğindir. Uygulamayı kaldırınca bu klasör kalır; tamamen temizlemek istersen onu da sil.

### Ses ve model

Çırak bilgisayarının kendi sesiyle okur. Windows'ta Türkçe ses yoksa **Ayarlar › Saat ve dil › Konuşma** bölümünden ekle. Mac'te daha doğal bir ses için **Sistem Ayarları › Erişilebilirlik** altındaki konuşma ayarlarından Yelda'nın geliştirilmiş sürümünü indir. Kendi ses dosyan: [kendi-sesin.md](kendi-sesin.md). Kendi modelin: [kendi-modelin.md](kendi-modelin.md).

## Jetson'da

Jetson Orin Nano 8 GB, **JetPack 6** ve en az 25 GB boş yer (NVMe önerilir).

```bash
git clone https://github.com/zamandabirmuhendis/cirak ~/cirak
~/cirak/deploy/jetson/install.sh
```

Betik llama.cpp ve whisper.cpp'yi derler, modelleri indirir (yaklaşık 2,8 GB), üç servis kurar ve bir eşleştirme bağlantısı yazdırır. Derleme uzun sürer. Yarıda kalırsa yeniden çalıştır; biten adımı atlar.

| Servis | Adres | İşi |
| --- | --- | --- |
| `cirak-llm` | 127.0.0.1:8000 | dil modeli (llama-server) |
| `cirak-stt` | 127.0.0.1:8300 | ses tanıma (whisper-server) |
| `cirak` | 0.0.0.0:8100 | Çırak'ın kendisi ve arayüzü |

```bash
systemctl --user status cirak cirak-llm cirak-stt   # çalışıyor mu
systemctl --user restart cirak                      # config.yaml değişince
journalctl --user -u cirak -f                       # canlı kayıt
```

Seçenekler:

```bash
CIRAK_GGUF=/yol/model.gguf ~/cirak/deploy/jetson/install.sh             # kendi modelin
WHISPER_SIZE=large-v3-turbo-q5_0 ~/cirak/deploy/jetson/install.sh       # daha doğru ses tanıma, daha çok bellek
sudo bash ~/cirak/deploy/jetson/fan-max.sh                              # fan hep tam hızda
```

Makineyle ilgili ayarlar `server/config.yaml` içindedir. Adın, cihazların ve sahnelerin uygulamanın içinden değişir.

**Sesli okuma.** Betik Piper'ı ve `dfki` adlı Türkçe sesi kurar. Bu sesin lisansı ticari kullanıma kapalıdır. Başka bir sesi Ayarlar'dan eklersin: [kendi-sesin.md](kendi-sesin.md).

### Yeni cihaz eşleştirme

```bash
cd ~/cirak/server && .venv/bin/python -m cirak.pair --url http://<jetson-adresi>:8100
systemctl --user restart cirak
```

Çıkan bağlantıyı yeni cihazda aç. Bir cihazı çıkarmak için jetonunu `config.yaml` içindeki `server.tokens` listesinden sil.

## Mac uygulaması

Kurulum dosyasıyla gelen uygulama her şeyi içinde taşır. Jetson'daki Çırak'a da bağlanabilir: açılışta **Çırak başka bir cihazda kurulu** de ve eşleştirme bağlantısını yapıştır. O zaman Mac'te sunucu çalışmaz.

Uygulamayı kaynaktan derlemek için Xcode Komut Satırı Araçları yeter. Bu küçük sürümün içinde sunucu yoktur; `baslat.command` ile ya da Jetson'da çalışan Çırak'a bağlanır.

```bash
clients/macos/build.sh && open clients/macos/build/Çırak.app
```

### Kurulum dosyalarını hazırlamak

```bash
pip install uv dmgbuild
python deploy/paket/topla.py                                                # Python, paketler, sunucu
PAKET=$PWD/deploy/paket/build/cirak clients/macos/build.sh --release        # Mac: .dmg
```

Windows'ta ikinci adım: `iscc /DSurum=0.5.1 deploy\paket\cirak.iss` ([Inno Setup](https://jrsoftware.org/isinfo.php) gerekir). GitHub'da ikisini de `Sürüm` iş akışı yapar.

## Telefon

Telefon, evdeki sunucuya (Jetson) bağlanır. Eşleştirme bağlantısını telefonunda aç, sonra **Paylaş › Ana Ekrana Ekle** de.

Tarayıcılar mikrofonu yalnız HTTPS sayfada verir. `http://` adresinde yazarak kullanabilirsin. Mikrofon için en kolay yol Tailscale:

```bash
sudo tailscale up
sudo tailscale serve --bg 8100
```

Telefonuna da Tailscale kur ve `https://<jetson-adı>.<tailnet>.ts.net/app/#token=<jeton>` adresini aç.

## Evden uzakta

[Tailscale](https://tailscale.com) cihazlarını özel bir ağda birleştirir; modeminde kapı açman gerekmez.

1. Jetson'a, telefonuna ve bilgisayarına Tailscale kur, aynı hesapla gir.
2. Jetson'un adresini öğren: `tailscale ip -4`.
3. `server/config.yaml` içinde `server.remote_url: http://100.x.y.z:8100` yaz ve `cirak` servisini yeniden başlat.

Uygulamalar bu adresi evdeyken öğrenir. Evdeki adrese ulaşamayınca ona geçer.

Telefona hiçbir şey kurmadan ulaşmak istersen Çırak'a HTTPS bir internet adresi verilebilir. Betik önce eşleştirmeyi zorunlu yapar:

```bash
~/cirak/deploy/jetson/public.sh tailscale     # alan adı gerekmez
~/cirak/deploy/jetson/public.sh cloudflare    # kendi alan adınla
~/cirak/deploy/jetson/public.sh off           # kapat
```

## Sorun giderme

| Belirti | Bak |
| --- | --- |
| "Python bulunamadı" (yalnız kaynak kod) | Python 3.12 ya da 3.13 kur, dosyaya yeniden çift tıkla. |
| "Model açılıyor" uzun sürüyor | İlk açılış diske bağlıdır. Bellek dolduysa öteki programları kapat. |
| "Uyanıyorum" ekranında kalıyor | `~/Library/Application Support/Çırak/sunucu.log` dosyasındaki son satırlara bak. |
| Ses eklenmiyor | İki dosyayı birlikte seç; ikisi de aynı sese ait olmalı. |
| Mikrofon çalışmıyor | Tarayıcının ya da Çırak'ın mikrofon iznine bak. Telefonda adres HTTPS olmalı. |
| "Çırak" deyince uyanmıyor | Ayarlar › Uyandırma açık mı bak. Kısa ve sık geçen sözler yerine iki üç heceli, belirgin bir söz seç. |
| Kendi kendine uyanıyor | Uyandırma sözünü daha az kullanılan bir sözle değiştir. |
| Sözün yarıda kesiliyor | Jetson'da `config.yaml` içindeki `wake.end_silence` değerini 1.0 yap. |
| Priz cevap vermiyor | Adresi değişmiş olabilir. Modeminde prize sabit adres ver. |
| Jetson'da bellek yetmiyor | Masaüstünü kapat: `sudo systemctl set-default multi-user.target` ve yeniden başlat. |

Çözülmediyse [kayıt aç](https://github.com/zamandabirmuhendis/cirak/issues/new/choose). Sürümünü Ayarlar › Hakkında bölümünde bulursun.
