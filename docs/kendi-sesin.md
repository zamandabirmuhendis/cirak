# Kendi sesin

Çırak'ı dört türlü sesle konuşturabilirsin.

| Yol | Ne gerekir |
| --- | --- |
| Cihazının kendi sesi | Hiçbir şey. İlk açılışta bu ses konuşur. |
| Hazır Türkçe ses | Tek düğme. Yaklaşık 100 MB iner. |
| Bulduğun bir ses dosyası | İki dosya: `ad.onnx` ve `ad.onnx.json` |
| Kendi sesin | Kısa bir kayıt, ücretsiz bir Kaggle hesabı ve bir gece |

## Ses eklemek

Mac'te, Windows'ta ve telefonda aynıdır: **Ayarlar › Ses › Ses ekle**.

- **Hazır bir ses kullan:** **İndir ve dinle** de. Ses iner, Çırak hemen onunla konuşur.
- **Kendi ses dosyamı ekle:** iki dosyayı birlikte seç, sese bir ad ver ve **Ekle ve dinle** de.

İlk seste, sesleri okuyan küçük bir program da kendiliğinden iner (35 MB). Bu bir kez olur.

Çırak artık o sesle konuşur. Eski sesine aynı yerden dönersin. Eklediğin sesi istediğin zaman silebilirsin.

Çırak **Piper** biçimindeki sesleri okur. Başka sesler [Piper'ın ses sayfasında](https://huggingface.co/rhasspy/piper-voices/tree/main). Türkçe olmayan bir ses Türkçeyi yabancı aksanla okur. mp3 ya da wav dosyası bir ses kaydıdır, konuşan bir ses değildir; ondan ses yapmak için aşağıdaki yolu izle.

## Kendi sesini yapmak

Bilgisayarına bir şey kurmazsın; iş Kaggle'ın ücretsiz bilgisayarında yapılır.

1. **Kaydet.** Sessiz bir odada 10–15 saniye doğal konuş. Dosyayı `ref.wav` adıyla kaydet.
2. **Kaggle'a gir.** Hesabını telefonunla doğrula; ekran kartı ve internet ancak öyle açılır.
3. **Kaydını yükle.** Yeni bir *Dataset* oluştur ve **özel** bırak.
4. **Defteri aç.** [cirak_ses_egitimi.ipynb](../training/voice/cirak_ses_egitimi.ipynb) dosyasını Kaggle'a yükle. *Add Input* ile kaydını ekle, *Accelerator* bölümünden bir GPU seç, interneti aç.
5. **Çalıştır.** *Save Version › Save & Run All* de. Bilgisayarını kapatabilirsin.
6. **İndir ve ekle.** Bitince *Output* sekmesinden iki dosyayı indir, Çırak'a ekle.

Ne olur? Önce büyük bir ses modeli senin sesinle binden çok Türkçe cümle okur. Sonra küçük bir model bu kayıtlardan öğrenir. Çırak'a bu küçük model gelir; bu yüzden bilgisayarında hızlı konuşur.

Tahminimiz ilk bölüm için 1–2 saat, eğitim için 8–10 saat. Kaggle bir çalıştırmayı 12 saatte durdurur. Yetişmezse çıktıyı *Add Input* ile yeniden ekle, kaldığı yerden sürer.

## İzin ve lisans

- Yalnız kendi sesini ya da açık izin aldığın birinin sesini kullan. Ünlü birinin ya da bir oyuncunun sesini izinsiz kopyalama.
- Hazır Türkçe ses ve defterin başlangıcı aynı sestir: `dfki`. O sesin lisansı (CC BY-NC-SA 4.0) ticari kullanıma kapalıdır. Çıkan ses de kişisel kullanım içindir.
- Ses motoru Piper'ın lisansı GPL-3.0'dır. Çırak'ın parçası değildir, sen isteyince ayrı iner.
