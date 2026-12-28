# Kendi modelin

Çırak'ın beyni değiştirilebilir. Üç yol var.

## Uygulamadan seçmek

Model seçme ekranında üç sekme var:

- **Önerilen:** bizim seçtiğimiz modeller (aşağıdaki tablo).
- **Hazır modeller:** insanların Hugging Face'te paylaştığı GGUF modelleri. Liste canlıdır; biri yeni bir Bilge ya da Türkçe model yayımlayınca burada görünür. İstersen adıyla ararsın. Yalnız lisansı serbest kullanıma açık olanlar listelenir.
- **Kendi dosyam:** bilgisayarındaki `.gguf` dosyası.

Çırak bu modelleri dağıtmaz. Sen seçince model, yayımlayanın sayfasından iner ve özeti denetlenir. Modeli yapanın adı ve lisansı ekranda durur.

## Önerilenler

| Model | Boyut | Bellek | Not |
| --- | --- | --- | --- |
| Qwen3-4B | 2,5 GB | en az 8 GB | Önerilen başlangıç. Apache-2.0. |
| Bilge-9B | 5,5 GB | en az 12 GB | TÜBİTAK BİLGEM'in Türkçe modelinden, DenizDius'un sohbet için ayarladığı [topluluk sürümü](https://huggingface.co/DenizDius/Bilge-9B-Talimat-GGUF). Resmî bir TÜBİTAK yayını değildir. Çırak'la sınavı henüz yapılmadı. |

Bellek sınırı, başka programların da açık olduğu bir bilgisayar içindir. Yalnız Çırak'a ayrılmış 8 GB'lık bir Jetson'da aynı boyda bir modeli çalıştırdık.

Jetson'da Bilge'yi seçmek için: `CIRAK_BEYIN=bilge-9b ~/cirak/deploy/jetson/install.sh`

Built with Bilge — https://bilge.gov.tr/license

## 1. Hazır bir dosya seç

**Ayarlar › Dil modeli** bölümünden bilgisayarındaki bir `.gguf` dosyasını seç. Türkçesi iyi, sohbet için ayarlanmış ("instruct") bir model kullan. Kabaca, dosyanın boyutundan birkaç GB fazla boş bellek gerekir.

Jetson'da:

```bash
CIRAK_GGUF=/yol/model.gguf ~/cirak/deploy/jetson/install.sh
```

"Seni kim geliştirdi?" sorusuna doğru cevap vermesi için `server/config.yaml` içindeki `assistant` bölümüne modelin adını ve yapanını yaz. Boş bırakırsan Çırak bilmediğini söyler, uydurmaz.

## 2. Kendi modelini eğit

Bir modeli Çırak'ın işine göre ince ayarlayabilirsin. Eğitim verisini bu depo üretir:

```bash
cd server
.venv/bin/python -m training.gen_dataset --sohbet 0
```

Çıktı `server/training/data/` içine yazılır. Veri, Çırak'ın çalışırken modele gönderdiği metnin aynısıyla kurulur; ev, cihazlar, ad ve konuşma tarzı örnekten örneğe değişir. Böylece model tek bir evi ezberlemez.

`--sohbet 300` sohbet örnekleri de ekler. Bunları çalışan bir modele yazdırır; o modelin lisansı çıktısıyla eğitime izin vermelidir.

Eğitimden sonra modeli GGUF biçimine çevir (llama.cpp'nin `convert_hf_to_gguf.py` ve `llama-quantize` araçları) ve birinci yoldaki gibi seç.

Başlangıç modelinin lisansını oku. Bilge'den eğitirsen modelinin adı kendi adınla başlamalı ("Bilge-…" olamaz) ve sayfasında "Built with Bilge — https://bilge.gov.tr/license" yazmalı.

## 3. Başka bir sunucu kullan

OpenAI uyumlu ve JSON şeması destekleyen bir sunucun varsa `server/config.yaml` içindeki `llm.base_url` adresini ona çevir. Adres internetteki bir servise giderse konuşmaların da oraya gider.

## Karşılaştır

```bash
cd server
.venv/bin/python -m eval.eval --etiket yeni-model
```

Aynı Türkçe cümleleri sorar, doğru işi yapıp yapmadığına bakar ve sonucu `server/eval/results/` içine yazar. Test cümleleri eğitim verisine girmez.

## Kendi sesin

Çırak'ın okuma sesini de değiştirebilir ya da eğitebilirsin: [kendi-sesin.md](kendi-sesin.md)
