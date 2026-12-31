# Değişiklikler

Biçim [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) örneğine, sürüm numaraları [anlamsal sürümlemeye](https://semver.org/lang/tr/) dayanır.

## [0.5.3] - 2026-12-31

### Güvenlik

- Evdeki sunucuda jeton listesi elle boşaltılmışsa, aynı ağda açılan bir web sitesi Çırak'ın hafızasını okuyabiliyor ve cihazları değiştirebiliyordu. Artık yalnız Çırak'ın kendi arayüzü kabul ediliyor. Kurulum betiği jetonu kendisi ürettiği için varsayılan kurulum etkilenmiyordu; Mac ve Windows uygulaması da etkilenmiyordu.
- Jetson servisi istek adreslerini kayda yazmıyor; adresin içinde jeton olabiliyordu.

### Düzeltildi

- Çok uzun bir sayı ya da boşluk yığını yazılınca Çırak kilitleniyordu.

## [0.5.2] - 2026-12-31

İlk üç düzeltme, videodaki 60 denemelik sınavda çıkan hatalardır. Sınav 0.5.1 ile yapıldı: [docs/olcumler.md](docs/olcumler.md).

### Düzeltildi

- "Bütün ışıkları kapat" yalnız ışıkları kapatıyor; priz, monitör ve öteki cihazlar açık kalıyor.
- Tek cümlede iki ayrı iş yapılıyor: "monitörü aç, ışığı kapat". Bir parçası anlaşılmazsa hiçbiri yapılmıyor, cümle dil modeline gidiyor.
- Dil modeli bir cihazı açmadan "ışıkları açtım" derse Çırak bunu fark edip "bunu aslında yapmadım" diyor.
- İçinde Türkçe harf olan yanlış bir jeton sunucuda hataya yol açmıyor, reddediliyor.

### Değişti

- Kurulum dosyalarından PyAV çıkarıldı. İçindeki FFmpeg derlemesi GPL lisanslı x264 ve x265 taşıyordu ve mikrofon için gerekmiyordu. Uygulama yaklaşık 45 MB küçüldü.

## [0.5.1] - 2026-12-31

### Düzeltildi

- Gün adıyla kurulan hatırlatma doğru güne kuruluyor: "cumartesi on birde", "cuma akşamı yedide", "haftaya salı 10'da". Bu cümleler artık dil modeline sorulmadan, kuralla çözülüyor. Bugünün günü söylenir ve saati geçmişse gelecek hafta sayılır.
- Dil modelinin verdiği zaman cümledeki gün ya da saatle çelişiyorsa hatırlatma kurulmuyor. Çırak zamanı soruyor; "cumartesi on birde" gibi kısa bir cevap yetiyor.
- Saat söylenmediyse Çırak saati uydurmuyor, soruyor: "yarın faturayı hatırlat" → "Saat kaçta hatırlatayım?" → "dokuz".
- Cevapta ve Hatırlatmalar listesinde yarından sonraki günler adıyla yazılıyor: "2 Ocak Cumartesi 11:00".
- Saatler konuşma diliyle okunuyor: "09:00" artık "dokuz sıfır sıfır" değil, "saat dokuz". Ekrandaki yazı aynı kalıyor.
- Mac kurulum penceresinde Çırak'ın simgesi okun yanında duruyor; önceden köşeye kaçıyordu. Alttaki uyarı satırı da artık kesilmiyor.

## [0.5.0] - 2026-12-30

İlk açık sürüm.

### Eklendi

- Mac (`.dmg`) ve Windows (`.exe`) kurulum dosyaları; Python kurmak gerekmez.
- Karşılama ekranı ve tanıtım turu.
- Dört hazır Türkçe ses, uygulamadan ses ekleme ve kendi sesini eğitme defteri.
- Sahnelere müzik ya da ses dosyası.
- Model seçimi: önerilenler, Hugging Face'teki hazır modeller ya da bilgisayarındaki bir `.gguf` dosyası.
- Kişiselleştirme: asistanın adı, hitap, konuşma tarzı, ses, renk, uyandırma sözü, sabah özeti.
- Eğitim istemeyen uyandırma sözü: Ayarlar'dan istediğin söze çevrilir.
- Uygulamadan cihaz ekleme: Tuya / Smart Life, Home Assistant, web adresi, deneme cihazı.
- Uygulamadan sahne kurma.
- Eklentiler: hesap makinesi, alışveriş listesi, hava durumu ve kendi yazdıkların.
- Mac uygulaması: menü çubuğu, ⌥Boşluk kısayolu, bildirimler.
- Jetson Orin Nano kurulumu, eşleştirme jetonu ve evden uzakta kullanım.
