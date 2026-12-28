"""Cihaz sürücüsü arayüzü. Yeni marka eklemek için bu sınıfı uygula ve ALANLAR'ı doldur; arayüz formunu ondan çizer.

Örnek ve ayrıntı: docs/cihaz-surucusu.md
"""
from abc import ABC, abstractmethod
from typing import ClassVar

from ..alan import Alan


class Surucu(ABC):
    KIMLIK: ClassVar[str] = ""          # cihazlar.json'da yazan kısa ad
    AD: ClassVar[str] = ""              # ekranda görünen ad
    ACIKLAMA: ClassVar[str] = ""
    ALANLAR: ClassVar[list[Alan]] = []
    ARAMA: ClassVar[str] = ""           # doluysa arayüzde bu yazıyla bir "bul" düğmesi çıkar

    def __init__(self, ayar: dict):
        self.ayar = ayar

    @abstractmethod
    def yaz(self, acik: bool) -> None:
        """Cihazı açar ya da kapatır. Olmazsa hata fırlatır; mesajı kullanıcı görür."""

    @abstractmethod
    def oku(self) -> bool | None:
        """Açık mı? Bilinmiyorsa None."""

    @classmethod
    def ara(cls, ayar: dict) -> list[dict]:
        """Ağdaki ya da bağlı sistemdeki cihazlar: [{"ad": "...", "ayar": {...}}]"""
        return []
