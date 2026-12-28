# Eklenti yazma

Eklenti, Çırak'a yeni bir beceri kazandıran tek bir Python dosyasıdır. Çekirdeğe dokunman gerekmez.

## İlk eklentin

1. Uygulamada **Eklentiler** ekranını aç. En altta kendi eklentilerinin klasörü yazar.
2. O klasöre `zar.py` adında bir dosya koy:

```python
import random
from cirak.eklenti import Eklenti

e = Eklenti("zar", "Zar", "İstersen senin için zar atar.", ornekler=["zar at"])

@e.kalip(r"\bzar at")
def at(m):
    return f"{random.randint(1, 6)} geldi."
```

3. Eklentiler ekranında Zar'ı aç ve "zar at" de.

Dosyayı değiştirip kaydedersen Çırak onu kendisi yeniler; yeniden başlatman gerekmez. Bir hata yaparsan mesajı eklentinin altında görürsün.

Dosyanın adı eklentinin kimliğiyle aynı olmalıdır: `Eklenti("zar", …)` → `zar.py`. Kimlikte küçük harf, rakam ve `_` kullanılır.

## İki yol: kalıp ve araç

**Kalıp** bir cümleyi doğrudan yakalar. Modele hiç gitmez; hızlıdır ve her seferinde aynı sonucu verir. İşin belli sözlerle isteniyorsa kalıp kullan.

```python
@e.kalip(r"\b(\d+) derece kaç fahrenhayt")
def fahrenhayt(m):
    return f"{int(m[1]) * 9 / 5 + 32:.0f} fahrenhayt."
```

- Düzenli ifade, cümlenin küçük harfe çevrilmiş hâlinde aranır. "I" harfi "ı", "İ" harfi "i" olur.
- İşlevin parametresi eşleşmedir (`re.Match`). Cümlenin tamamı `m.string` içindedir.
- `None` döndürürsen Çırak cümleyi sana ait saymaz, sırayla ötekilere ve modele sorar.
- Kalıbı dar tut. `r"su"` yazarsan "susadım" da sana gelir.

**Araç** modelin seçip çağırdığı bir işlevdir. Cümlenin nasıl kurulacağı belli değilse araç kullan.

```python
@e.arac("bitki_sula", "Kullanıcı bir bitkiyi suladığını söylerse.", ipucu=r"sula|su ver",
        ornek=("menekşeye su verdim", {"bitki": "menekşe"}))
def sula(bitki: str):
    return f"{bitki} sulandı, not ettim."
```

- Parametreler işlevin imzasından okunur: `str`, `int`, `float`, `bool`. Varsayılan değeri olan parametre isteğe bağlıdır.
- `ipucu`, cümlede bulunması gereken sözdür. Yoksa araç çalışmaz. Küçük modeller bazen gereksiz araç çağırır; bu onu durdurur. Yazmanı öneririz.
- Her araç modele giden metni uzatır. Az ve öz tut.

## Ayar istemek

Kullanıcıdan bir bilgi gerekiyorsa alanı tanımla. Form kendiliğinden çizilir.

```python
from cirak.alan import Alan
from cirak.eklenti import Eklenti

e = Eklenti("okul", "Okul", "Ders programını söyler.", ayarlar=[
    Alan("sube", "Şube", "Kapıda yazan ad.", zorunlu=True, ornek="7-A"),
    Alan("anahtar", "Erişim anahtarı", gizli=True),
    Alan("tur", "Program", tur="secim", secenekler=["haftalık", "günlük"], varsayilan="günlük"),
])

@e.kalip(r"\bbugün hangi dersler")
def dersler(m):
    return f"{e.ayar('sube')} için {e.ayar('tur')} programa bakıyorum."
```

`tur`: `yazi`, `sayi`, `secim`, `evet`. `gizli=True` olan değer arayüze geri gönderilmez.

## Dosya saklamak

`e.klasor` yalnız senin eklentine ait bir klasördür. Yoksa kendiliğinden oluşur.

```python
import json

@e.kalip(r"\bkaç bardak su içtim")
def kac(m):
    f = e.klasor / "su.json"
    return f"{json.loads(f.read_text()) if f.exists() else 0} bardak."
```

## İnternet kullanmak

- `Eklenti(..., internet=True)` yaz. Uygulama bunu kullanıcıya gösterir.
- Ne gönderdiğini açıklamanda söyle: "Şehrini open-meteo.com'a sorar."
- Zaman aşımı koy (`timeout=6`) ve bağlantı yoksa anlaşılır bir cümle döndür.

## Yeni cihaz türü eklemek

Bir eklenti yeni bir cihaz markası da getirebilir: `@e.surucu`. Örnek: [cihaz-surucusu.md](cihaz-surucusu.md).

## Güzel cevap nasıl olur?

Cevap sesli okunur. Kısa bir cümle yaz; yıldız, madde işareti ve bağlantı koyma. Bilmediğin bir şey varsa bunu söyle.

## Güvenlik

Eklenti senin yetkilerinle çalışan bir programdır. Dosya klasöre konduğunda Çırak yalnız adını ve açıklamasını okur; sen açmadan çalıştırmaz. Başkasından aldığın eklentiyi açmadan önce oku.

## Paylaşmak

Eklentin herkesin işine yarıyorsa `server/cirak/eklentiler/` klasörüne ekleyip değişiklik gönder. Bir de test yaz; örnekler `server/tests/test_eklentiler.py` içinde.
