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

## Kuralla çözülen komutlar (0.5, 28 Aralık 2026)

Sınavdaki 44 cümlenin 23'ü modele gitmeden çözülür. 23'ünün 23'ü geçti. Kalan 21'i model gerektirir ve hazır modelle henüz ölçülmedi.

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
