# Cihaz bağlama

Cihazlar uygulamadan eklenir: **Evim › Cihaz ekle**. Gerçek bir cihazın yoksa **Deneme cihazı** ile her şeyi deneyebilirsin.

Her açılıp kapanan nokta ayrı bir cihazdır. Üçlü bir priz üç kez eklenir; adres ve anahtar ikinci eklemede hazır gelir.

## Tuya / Smart Life

Smart Life ya da Tuya uygulamasıyla kurulan Wi-Fi prizler ve anahtarlar. Çırak bunları ev ağından yönetir, komutlar buluta gitmez. Bunun için prizin **yerel anahtarı** gerekir ve anahtar bir kez Tuya'nın geliştirici sayfasından alınır.

1. Prizi Smart Life uygulamasına ekle ve orada çalıştığını gör.
2. [iot.tuya.com](https://iot.tuya.com) adresinde geliştirici hesabı aç ve bir bulut projesi oluştur. Veri merkezini ülkene göre seç.
3. Projede **Devices › Link App Account** bölümünden Smart Life hesabını QR koduyla bağla. Cihazların listede görünür ve **cihaz numarası** yazar.
4. Aşağıdaki komutlardan sana uyanı boş bir klasörde çalıştır. Projenin anahtarlarını sorar, cihazlarının **yerel anahtarını** (`key`) yazar.
   - Mac: `~/Library/Application\ Support/Çırak/sunucu/ortam/bin/python3 -m tinytuya wizard`
   - Windows: `"%LOCALAPPDATA%\Çırak\ortam\Scripts\python.exe" -m tinytuya wizard`
   - Jetson: `~/cirak/server/.venv/bin/python -m tinytuya wizard`
5. Çırak'ta **Evim › Cihaz ekle › Tuya / Smart Life**. **Ağdaki Tuya cihazlarını bul** düğmesi adresi, numarayı ve sürümü doldurur. Sen yerel anahtarı yaz.

Tuya'nın ücretsiz geliştirici aboneliği süreli olabilir; süre bitince sayfadan uzatılır. Anahtarı aldıktan sonra Çırak'ın aboneliğe ihtiyacı kalmaz. Sayfa ara sıra değişir; takılırsan [tinytuya rehberine](https://github.com/jasonacox/tinytuya#setup-wizard---getting-local-keys) bak.

İpuçları:

- Komut o klasöre anahtarlarını içeren dosyalar bırakır (`devices.json`, `tinytuya.json`). İşin bitince sil, kimseyle paylaşma.
- Modeminde prize sabit adres ver. Adres değişirse Çırak onu bulamaz.
- Prizi Smart Life'tan silip yeniden eklersen yerel anahtar değişir.
- Protokol sürümünden emin değilsen "bul" düğmesinin yazdığını kullan.

## Home Assistant

Evinde Home Assistant varsa oradaki lamba, priz, vantilatör ve anahtarlar gelir.

1. Home Assistant'ta **Profil › Güvenlik › Uzun ömürlü erişim jetonları** bölümünden bir jeton oluştur.
2. Çırak'ta **Evim › Cihaz ekle › Home Assistant** seç; adresi ve jetonu yaz.
3. **Home Assistant'taki cihazları getir** de ve listeden seç.

## Web adresiyle çalışan cihaz

Shelly, Tasmota, ESPHome ya da kendi yaptığın bir devre. Açma ve kapatma adresini yazarsın.

| Cihaz | Açma | Kapatma |
| --- | --- | --- |
| Tasmota | `http://<ip>/cm?cmnd=Power%20On` | `http://<ip>/cm?cmnd=Power%20Off` |
| Shelly (1. nesil) | `http://<ip>/relay/0?turn=on` | `http://<ip>/relay/0?turn=off` |
| Shelly (2. nesil ve sonrası) | `http://<ip>/rpc/Switch.Set?id=0&on=true` | `http://<ip>/rpc/Switch.Set?id=0&on=false` |

Durum adresi isteğe bağlıdır. Yazmazsan Çırak son verdiği komutu hatırlar.

## Başka bir marka

[Cihaz sürücüsü](cihaz-surucusu.md) yazmak tek bir sınıftır.
