# Güvenlik

Çırak mikrofonunu, cihazlarını ve hafızanı kullanır. Bu yüzden varsayılan ayarları kapalı tarafta tuttuk.

## Nasıl korunur?

**Kendi bilgisayarında** sunucu yalnız o bilgisayara açıktır (`127.0.0.1`). Evdeki başka bir cihaz bağlanamaz. Açtığın bir web sitesi de Çırak'a istek gönderemez; adres ve köken denetlenir.

**Evdeki sunucuda** (Jetson) her cihaz bir eşleştirme jetonuyla bağlanır. Kurulum betiği ilk jetonu üretir.

- Yeni jeton: `.venv/bin/python -m cirak.pair --url http://<adres>:8100`
- Bir cihazı çıkarmak için jetonunu `server/config.yaml` içinden sil ve servisi yeniden başlat.
- Jeton listesi boşsa aynı ağdaki herkes bağlanabilir. Açılan bir web sitesi ve internetten gelen istekler jetonsuz hiç kabul edilmez.

**İnternete doğrudan açma.** Modeminden 8100 numaralı kapıyı yönlendirme. Evden uzakta kullanmak için [Tailscale](docs/kurulum.md#evden-uzakta) kullan.

## Bilmen gerekenler

- **Eklenti, bilgisayarında çalışan bir programdır.** Yalnız okuduğun ve güvendiğin eklentiyi aç. Klasöre konan dosya sen açmadan çalışmaz.
- Cihaz anahtarların (Tuya, Home Assistant) veri klasöründe durur ve arayüze geri gönderilmez. Bu klasörü kimseyle paylaşma.
- Konuşmaların ve hafıza şifrelenmeden, düz dosya olarak saklanır. Diskini şifrelemek iyi bir fikirdir.
- Dil modelinin kapısı (8000) yalnız makinenin kendisine açıktır ve jeton sormaz. Ağa açma.

## Açık bildirmek

Bir açık bulursan herkese açık kayıt açma. Bu depoda **Security › Report a vulnerability** ile özel olarak yaz. Nasıl tekrarlandığını ve hangi sürümde gördüğünü ekle. Düzeltme çıkınca, istersen adınla teşekkür ederiz.

Güvenlik düzeltmeleri yalnız son sürüme gelir.
