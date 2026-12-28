"""Gerçek cihaz yokken denemek için. Yalnız bellekte açılıp kapanır."""
from .base import Surucu


class Deneme(Surucu):
    KIMLIK = "deneme"
    AD = "Deneme cihazı"
    ACIKLAMA = "Gerçek bir şeye bağlı değil. Çırak'ı cihazın olmadan denemek için."

    def __init__(self, ayar):
        super().__init__(ayar)
        self.acik = False

    def yaz(self, acik):
        self.acik = acik

    def oku(self):
        return self.acik
