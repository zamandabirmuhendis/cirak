# Sahneler

Sahne, bir cümleyle birkaç işi birden yaptırır. "Eve geldim" dersin; ışık açılır ve Çırak seni karşılar.

**Evim › Sahneler** bölümünden kurulur. Üç hazır sahne gelir: Eve geliş, İyi geceler, Film zamanı. İstediğin gibi değiştir.

| Ayar | Ne işe yarar |
| --- | --- |
| Cümleler | Bunlardan biri söylenince sahne başlar. |
| Aç / kapat | Cihaz adı, oda adı, bütün ışıklar ya da hepsi. |
| Cihaz zamanı | Hemen ya da söz bitince. "İyi geceler" önce konuşur, sonra ışığı söndürür. |
| Söylenecekler | Çırak'ın sırayla söylediği cümleler. `{ad}` ve `{hitap}` ayarlarından dolar. |
| Çift alkış | "Çırak" dedikten sonra iki kez alkışlamak da sahneyi başlatır. |
| Müzik ya da ses | Seçtiğin mp3, wav, m4a, ogg ya da flac dosyası kısık sesle çalar, yarım dakikada kısılır. |
| Ekran | Sahneyi başlatan cihazda yapılacaklar (aşağıda). |

| Ekran işi | Mac uygulaması | Tarayıcı ve telefon |
| --- | --- | --- |
| Tam ekran | pencereyi büyütür | sayfayı büyütür |
| Ekranı parlat / karart | ekran parlaklığını değiştirir | sayfayı aydınlatır / karartır |
| Pencereyi kapat | pencere kapanır, dinleme sürer | yok |

## Dosyayla

Değiştirdiğin sahneler veri klasöründeki `sahneler.yaml` dosyasına yazılır. Elle de düzenleyebilirsin; alanların açıklaması [scenes.example.yaml](../server/scenes.example.yaml) içinde. Cümle yerine düzenli ifade yazmak için başına `re:` koy:

```yaml
- id: film
  ad: Film zamanı
  cumleler: ["film zamanı", "re:film (izleyelim|açalım)"]
  kapat: ["ışık"]
  cihaz_zamani: hemen
  soz: ["Işıkları kapattım, iyi seyirler."]
  istemci: [tam_ekran]
```
