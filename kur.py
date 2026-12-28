"""İlk açılışta Python ortamını hazırlar, sonra asistanı başlatır. Yalnız standart kütüphane kullanır.
Mac: baslat.command · Windows: baslat.bat · elle: python3 kur.py"""
import hashlib
import os
import subprocess
import sys
import venv
from pathlib import Path

KOK = Path(__file__).resolve().parent
SUNUCU = KOK / "server"
GEREKLI = SUNUCU / "requirements-bilgisayar.txt"


def veri_dizini() -> Path:
    sys.dont_write_bytecode = True
    # yerel.py'deki yolu kullan; o dosya requests ister, bu yüzden yalnız klasör adı buradan yazılır
    ad = "Çırak"
    if os.environ.get("CIRAK_VERI"):
        return Path(os.environ["CIRAK_VERI"]).expanduser()
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / ad / "sunucu"
    if os.name == "nt":
        return Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local") / ad
    return Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share") / ad.lower()


def main() -> int:
    if not (3, 10) <= sys.version_info[:2] <= (3, 13):
        print(f"Python 3.10–3.13 gerekiyor; bulunan: {sys.version.split()[0]}\n"
              "https://www.python.org/downloads/ adresinden 3.12 ya da 3.13 sürümünü kur, sonra yeniden aç.")
        return 1
    ortam = veri_dizini() / "ortam"
    py = ortam / ("Scripts/python.exe" if os.name == "nt" else "bin/python3")
    isaret = ortam / "kuruldu.txt"
    ozet = hashlib.sha256(GEREKLI.read_bytes()).hexdigest() + f" {sys.version_info[0]}.{sys.version_info[1]}"
    if not py.exists() or not isaret.exists() or isaret.read_text(encoding="utf-8") != ozet:
        print("İlk hazırlık yapılıyor. İnternet hızına göre birkaç dakika sürebilir…", flush=True)
        venv.EnvBuilder(with_pip=True, clear=True).create(ortam)
        if subprocess.call([str(py), "-m", "pip", "install", "-q", "--disable-pip-version-check", "-r", str(GEREKLI)]):
            print("Paketler kurulamadı. İnternet bağlantını kontrol edip yeniden dene.")
            return 1
        isaret.write_text(ozet, encoding="utf-8")
    try:
        return subprocess.call([str(py), "-m", "cirak.baslat", *sys.argv[1:]], cwd=SUNUCU)
    except KeyboardInterrupt:
        return 0


if __name__ == "__main__":
    sys.exit(main())
