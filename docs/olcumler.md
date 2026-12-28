# Ölçümler

Buraya yalnız gerçekten ölçtüğümüz sayıları yazıyoruz. Her satırda makine, sürüm ve tarih vardır.

## Uyandırma sözü ve ses tanıma (0.5, 28 Aralık 2026)

Apple M2, 8 GB. whisper.cpp, `large-v3-turbo-q5_0`. Ses, Mac'in "Yelda" sesiyle üretildi; gerçek insan sesi ve gürültülü oda henüz denenmedi.

| Deneme | Sonuç |
| --- | --- |
| "Çırak, …" ile başlayan 7 cümle | 7'sinde uyandı |
| Benzer seslerle başlayan 5 cümle ("Bırak…", "Kıraç…", "Çorap…") | hiçbirinde uyanmadı |
| Söz bittikten komut hazır olana kadar | 2,5–2,7 sn (0,7 sn'si sessizliği beklemek) |

Bilgisayarda hazır gelen küçük ses modeli (`faster-whisper-small`) ayrıca ölçülecek.

## Türkçe sınav (0.5, 28 Aralık 2026)

44 günlük cümle: ışık, hatırlatma, not, hafıza, kısa sohbet. 23'ü modele gitmeden kuralla çözülür.

| Model | Doğru | Nerede |
| --- | --- | --- |
| Qwen3-4B (Q4_K_M) | 43 / 44 | GitHub'ın ekran kartsız, 2 çekirdekli bilgisayarı |

- Yanıldığı cümle: "kitap okudum not al". Kaydetti ama türünü yanlış yazdı.
- Bu, kendi hazırladığımız bir sınavdır; genel başarı oranı değildir. Cümleler eğitim verisine girmez.
- Sınav, işin doğru yapılıp yapılmadığına bakar; sohbetin güzelliğini ölçmez. Bu küçük model hikâye ve fıkrada zorlanıyor.
- O bilgisayarda model saniyede 2–3 parça yazabildi. Ekran kartı olan bir bilgisayarda hız henüz ölçülmedi.

## Hazır sesler (0.5, 28 Aralık 2026)

Aynı bilgisayarda, yaklaşık 7 saniyelik bir cümleyi üretme süresi.

| Ses | Süre |
| --- | --- |
| Antalia | 0,56 sn |
| İlkiz | 0,62 sn |
| DFKI | 0,64 sn |
| Cem | 1,99 sn |

## Jetson Orin Nano 8 GB (0.3, 16 Aralık 2026)

Eski bir deneme sürümünden: 9 milyar parametreli bir model (Q4_K_M), `whisper small-q5_1`, Piper. 0.5 sürümü için yeniden ölçülecek.

| Adım | Süre |
| --- | --- |
| Ses tanıma, 4 saniyelik cümle | 0,37–0,45 sn |
| Kuralla çözülen komut | 0,03 sn'den az |
| Sohbette ilk cümle | yaklaşık 1 sn |
| Modelle araç çağırma | yaklaşık 4 sn |
| Modelin yazma hızı | saniyede yaklaşık 10 parça (token) |
| Üç servisin toplam belleği | yaklaşık 6,9 GB |

## Kendin ölç

```bash
cd server && .venv/bin/python -m eval.eval --etiket makinem
```

Sonucunu makinenin adıyla bir kayıt açıp paylaşırsan buraya ekleriz.
