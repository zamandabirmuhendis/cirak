# Mimari

```
 arayüz (tarayıcı, telefon, Mac uygulaması)
   │  yazı: HTTP     ses: WebSocket, 16 kHz
   ▼
 Çırak sunucusu (Python, FastAPI)
   ├─ dinle.py      sesi parçalara ayırır, uyandırma sözünü arar
   ├─ stt.py        sesi yazıya çevirir ──────▶ faster-whisper ya da whisper.cpp
   ├─ llm.py        cümleyi doğru yere gönderir ──▶ llama.cpp
   │    1. sahne mi?         scenes.py
   │    2. eklenti mi?       eklenti.py
   │    3. cihaz komutu mu?  fastpath.py
   │    4. değilse model     istem.py + araclar.py
   ├─ devices/      Tuya, Home Assistant, web adresi
   ├─ memory.py, store.py    hafıza ve hatırlatmalar
   └─ ses.py        yazıyı sese çevirir (Piper) ya da işi cihazın kendi sesine bırakır
```

Aynı sunucu iki yerde çalışır. Bilgisayarda `cirak.baslat` her şeyi tek pencerede açar ve `llama-server`'ı kendisi yönetir (`yerel.py`). Jetson'da üç ayrı servis vardır, ayarlar `config.yaml` içindedir.

## Bir cümlenin yolculuğu

"Çırak, ışığı aç" dedin.

1. Arayüz sesi sunucuya akıtır. Sunucu konuşmayı sessizlikten ayırır.
2. Whisper parçayı yazıya çevirir. İlk sözler uyandırma sözüne benziyorsa Çırak uyanır. Benzemiyorsa yazı atılır, hiçbir yere kaydedilmez.
3. "ışığı aç" bir cihaz komutudur; modele gitmeden çalışır.
4. Cevap ekrana yazılır ve okunur.

"Bana bir hikâye anlat" deseydin cümle modele giderdi. Model her cevabı bir JSON kalıbına uyarak yazar: ya cevap verir ya da bir araç çağırır. Araçtan sonraki cümleyi Çırak kurar; model, yapılmamış bir işi yaptım diyemez.

## Neden böyle?

- **Uyandırma sözü eğitilmiş bir model değildir.** Whisper'ın yazdığı metinde aranır. Böylece adı Ayarlar'dan istediğin söze çevirebilirsin. Bedeli, ayrı bir uyandırma modeline göre daha çok işlemci kullanmasıdır.
- **Sık komutlar kuralla çözülür.** Küçük modeller basit komutlarda bile bazen yanılır. Işık yanlış yanmamalı.
- **Arayüzün derleme adımı yoktur.** Düz HTML, CSS ve JavaScript modülleri. Dosyayı aç, değiştir, yenile.
- **Kişisel her şey tek klasördedir.** Yedeklemek kopyalamaktır, silmek klasörü silmektir.

## Klasörler

```
server/cirak/         sunucu
server/cirak/devices/     cihaz sürücüleri
server/cirak/eklentiler/  hazır eklentiler
server/tests/         testler (model gerekmez)
server/eval/          Türkçe komut sınavı (model gerekir)
server/training/      dil modeli için eğitim verisi
training/voice/       kendi sesini eğitme defteri
clients/web/          arayüz
clients/macos/        Mac uygulaması (Swift); arayüzü clients/web'den alır
deploy/jetson/        kurulum betiği ve servisler
```
