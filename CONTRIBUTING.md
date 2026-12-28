# Katkı rehberi

Hoş geldin. Kod yazman şart değil: hata bildirmek, bir cihazı denemek ya da belgedeki bir cümleyi düzeltmek de katkıdır. Türkçe ya da İngilizce yazabilirsin.

## Nereden başlamalı?

| Yapmak istediğin | Yol |
| --- | --- |
| Hata bildirmek, fikir söylemek | [Yeni kayıt aç](https://github.com/zamandabirmuhendis/cirak/issues/new/choose) |
| Yeni bir beceri eklemek | [Eklenti yazma](docs/eklenti-yazma.md); çoğu fikir için çekirdeğe dokunman gerekmez |
| Yeni bir cihaz markası eklemek | [Cihaz sürücüsü](docs/cihaz-surucusu.md) |
| Çekirdeği değiştirmek | Önce bir kayıt aç, konuşalım. Sonra [mimariye](docs/mimari.md) bak |
| Güvenlik açığı bildirmek | Herkese açık yazma: [SECURITY.md](SECURITY.md) |

## Geliştirme ortamı

```bash
cd server
python3 -m venv .venv
.venv/bin/pip install -r requirements-bilgisayar.txt pytest httpx
.venv/bin/python -m cirak.baslat
```

Tarayıcıda `http://127.0.0.1:8100` açılır. Model indirmeden de ekranlar, cihaz komutları, sahneler ve eklentiler çalışır. Kişisel verine dokunmadan denemek için `CIRAK_VERI=/bos/bir/klasor` ver.

Arayüzün derleme adımı yoktur. `clients/web` içindeki dosyayı değiştirip sayfayı yenilersin.

## Testler

```bash
cd server
.venv/bin/python -m pytest -q                 # birim testleri, model gerekmez
.venv/bin/python -m eval.eval --modelsiz      # kuralla çözülen Türkçe komutlar
.venv/bin/python -m eval.eval                 # bütün test cümleleri (çalışan bir model gerekir)
```

Mac uygulaması: `clients/macos/build.sh` (Xcode Komut Satırı Araçları yeter).

## Kod tarzı

- Kod ve yazılar Türkçedir. Değişken adlarında Türkçe harf kullanılmaz: `cihaz_ekle`, `calistir`.
- Kısa ve açık yazılır. Yeni bağımlılık eklemeden önce standart kütüphaneye bakılır.
- Yorum "ne"yi değil "neden"i anlatır.
- Çırak'ın söylediği cümleler samimi ve kısadır. Bilmediğini uydurmaz.
- Davranış değiştiren her değişiklik bir testle gelir.

## Değişiklik gönderirken

1. Bir dal aç, tek bir iş yap.
2. Testler geçsin.
3. Ekranda görünen bir değişiklikse ekran görüntüsü ekle.
4. Kullanıcıyı etkiliyorsa [CHANGELOG.md](CHANGELOG.md) dosyasına bir satır yaz.

Gönderdiğin kod [Apache-2.0](LICENSE) ile yayımlanır. Yapay zekâ yardımıyla yazdıysan sorun değil; ne yaptığını anladığından ve denediğinden emin ol. Herkes [davranış kurallarına](CODE_OF_CONDUCT.md) uyar.
