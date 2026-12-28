"""Form alanı tanımı. Sürücüler ve eklentiler ayarlarını bununla anlatır, arayüz formu bundan kendiliğinden çizer."""
from dataclasses import asdict, dataclass, field


@dataclass
class Alan:
    ad: str                      # koddaki adı
    baslik: str                  # ekranda görünen adı
    aciklama: str = ""
    tur: str = "yazi"            # yazi | sayi | secim | evet
    zorunlu: bool = False
    gizli: bool = False          # parola gibi: arayüze geri gönderilmez
    varsayilan: object = ""
    secenekler: list = field(default_factory=list)
    ortak: bool = False          # aynı bağlantıyı kullanan öteki cihazlarda da aynıdır (adres, anahtar)
    ornek: str = ""

    def disari(self) -> dict:
        return asdict(self)

    def cevir(self, deger):
        """Arayüzden gelen değeri doğru türe çevirir; olmazsa ValueError."""
        if self.tur == "evet":
            return bool(deger)
        s = str("" if deger is None else deger).strip()
        if not s:
            if self.zorunlu:
                raise ValueError(f"{self.baslik} boş kalamaz")
            return self.varsayilan
        if self.tur == "sayi":
            try:
                n = float(s.replace(",", "."))
            except ValueError:
                raise ValueError(f"{self.baslik} sayı olmalı") from None
            return int(n) if n == int(n) else n
        if self.tur == "secim" and s not in [str(x) for x in self.secenekler]:
            raise ValueError(f"{self.baslik} için geçersiz seçim")
        return s[:500]
