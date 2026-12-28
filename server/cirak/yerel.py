"""Bilgisayarda (Mac, Windows, Linux) tek başına çalışma: ilk kurulum, indirmeler ve dil modeli süreci.

Jetson'da bu dosya devreye girmez; orada servisleri systemd yönetir. Burayı `python -m cirak.baslat` açar.
İndirmeler yalnız kullanıcı kurulum ekranında "İndir ve kur" dediğinde başlar ve özetleri (sha256) denetlenir.
"""
import hashlib
import json
import logging
import os
import platform
import shutil
import subprocess
import sys
import tarfile
import threading
import time
import zipfile
from pathlib import Path

import requests

log = logging.getLogger("cirak.yerel")
KATALOG = json.loads((Path(__file__).parent / "modeller.json").read_text(encoding="utf-8"))
UYGULAMA = "Çırak"


def veri_dizini() -> Path:
    if os.environ.get("CIRAK_VERI"):
        return Path(os.environ["CIRAK_VERI"]).expanduser()
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / UYGULAMA / "sunucu"
    if os.name == "nt":
        return Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local") / UYGULAMA
    return Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share") / UYGULAMA.lower()


VERI = veri_dizini()
SECIM = VERI / "kurulum.json"


def platform_anahtari() -> str:
    s, m = platform.system().lower(), platform.machine().lower()
    m = {"x64": "amd64"}.get(m, m)
    if s == "windows" and m == "amd64":
        vulkan = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "vulkan-1.dll"
        return "windows-amd64-vulkan" if vulkan.exists() else "windows-amd64"
    return f"{s}-{m}"


def bellek_gb() -> float:
    try:
        import psutil
        return round(psutil.virtual_memory().total / 1024 ** 3, 1)
    except Exception:
        return 0.0


def beyin(bid: str) -> dict | None:
    return next((b for b in KATALOG["beyinler"] if b["id"] == bid), None)


def onerilen(gb: float | None = None) -> str:
    """Belleğe sığan en büyük model. Hiçbiri sığmıyorsa en küçüğü (ekran ayrıca uyarır)."""
    gb = bellek_gb() if gb is None else gb
    sirali = sorted((b for b in KATALOG["beyinler"] if not b.get("deneysel")), key=lambda b: b["en_az_gb"])
    uyan = [b for b in sirali if gb + 0.6 >= b["en_az_gb"]]  # 8 GB'lık bilgisayar sistemde 7,7 görünebilir
    return (uyan or sirali[:1])[-1]["id"]


def secim() -> dict:
    try:
        return json.loads(SECIM.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def secim_yaz(d: dict):
    VERI.mkdir(parents=True, exist_ok=True)
    gecici = SECIM.with_suffix(".tmp")
    gecici.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    gecici.replace(SECIM)


# ---------------- indirme ----------------

class Iptal(Exception):
    pass


def _ozet(yol: Path) -> str:
    h = hashlib.sha256()
    with yol.open("rb") as f:
        while parca := f.read(1 << 20):
            h.update(parca)
    return h.hexdigest()


def indir(url: str, hedef: Path, sha256: str | None = None, bayt: int | None = None, ilerleme=lambda n: None,
          dur=lambda: False):
    """Yarım kalan indirmeyi sürdürür. Özet ya da boy tutmazsa dosyayı kabul etmez."""
    hedef.parent.mkdir(parents=True, exist_ok=True)
    parca = hedef.with_name(hedef.name + ".part")
    n = parca.stat().st_size if parca.exists() else 0
    if bayt and n > bayt:
        parca.unlink()
        n = 0
    if not bayt or n < bayt:
        with requests.get(url, headers={"Range": f"bytes={n}-"} if n else {}, stream=True, timeout=(15, 60)) as r:
            r.raise_for_status()
            if n and r.status_code != 206:  # sunucu kaldığı yerden vermedi: baştan
                n = 0
            with parca.open("ab" if n else "wb") as f:
                ilerleme(n)
                for blok in r.iter_content(1 << 18):
                    if dur():
                        raise Iptal()
                    f.write(blok)
                    n += len(blok)
                    ilerleme(n)
    if bayt and parca.stat().st_size != bayt:
        raise RuntimeError(f"{hedef.name} eksik indi, yeniden dene")
    if sha256 and _ozet(parca) != sha256:
        parca.unlink()
        raise RuntimeError(f"{hedef.name} bozuk indi, yeniden dene")
    parca.replace(hedef)


def paketi_ac(arsiv: Path, hedef: Path):
    """Arşivi boş bir klasöre açar; klasörün dışına yazmaya çalışan arşivi reddeder."""
    gecici = hedef.with_name(hedef.name + ".yeni")
    shutil.rmtree(gecici, ignore_errors=True)
    gecici.mkdir(parents=True)
    kok = gecici.resolve()

    def icinde(ad):
        if not (kok / ad).resolve().is_relative_to(kok):
            raise RuntimeError("arşivde beklenmeyen dosya yolu var")

    if arsiv.suffix == ".zip":
        with zipfile.ZipFile(arsiv) as z:
            for ad in z.namelist():
                icinde(ad)
            z.extractall(gecici)
    else:
        with tarfile.open(arsiv) as t:
            for u in t.getmembers():
                icinde(u.name)
                if u.issym() or u.islnk():
                    icinde(str(Path(u.name).parent / u.linkname) if u.issym() else u.linkname)
            t.extractall(gecici, **({"filter": "data"} if hasattr(tarfile, "data_filter") else {}))
    shutil.rmtree(hedef, ignore_errors=True)
    gecici.replace(hedef)


# ---------------- yerler ----------------

def llama_yolu() -> Path | None:
    kok = VERI / "llama" / KATALOG["llama_surum"]
    ad = "llama-server.exe" if os.name == "nt" else "llama-server"
    bulunan = next(iter(sorted(kok.rglob(ad))), None) if kok.exists() else None
    return bulunan or (Path(p) if (p := shutil.which("llama-server")) else None)


def _hf_yolu(s: dict) -> Path:
    return VERI / "modeller" / "topluluk" / s["depo"].replace("/", "__") / Path(s["dosya"]).name


def beyin_yolu(s: dict | None = None) -> Path | None:
    s = secim() if s is None else s
    if s.get("beyin") == "kendi":
        p = Path(s.get("dosya", ""))
        return p if p.is_file() else None
    if s.get("beyin") == "hf":
        p = _hf_yolu(s)
        return p if p.is_file() else None
    b = beyin(s.get("beyin", ""))
    p = VERI / "modeller" / b["dosya"] if b else None
    return p if p and p.is_file() else None


def kulak_yolu() -> Path | None:
    d = VERI / "modeller" / "kulak"
    return d if all((d / f["dosya"]).is_file() for f in KATALOG["kulak"]["dosyalar"]) else None


def gerekenler(s: dict) -> list[dict]:
    """Seçime göre henüz inmemiş parçalar."""
    out = []
    if not llama_yolu():
        p = KATALOG["llama"].get(platform_anahtari())
        if not p:
            raise RuntimeError("Bu işlemci için hazır paket yok. llama.cpp'yi kendin kurarsan (llama-server) devam edebilirsin.")
        out.append({"ad": "Çalıştırıcı (llama.cpp)", "bayt": p["mb"] * 1_000_000, "tur": "llama", "p": p})
    b = beyin(s.get("beyin", ""))
    if b and not beyin_yolu(s):
        out.append({"ad": b["ad"], "bayt": b["bayt"], "tur": "beyin", "p": b})
    if s.get("beyin") == "hf" and not beyin_yolu(s):
        out.append({"ad": s["ad"], "bayt": s["bayt"], "tur": "hf", "p": s})
    if not kulak_yolu():
        out.append({"ad": "Ses tanıma (Whisper)", "bayt": sum(f["bayt"] for f in KATALOG["kulak"]["dosyalar"]), "tur": "kulak"})
    return out


# ---------------- dil modeli süreci ----------------

def _pencereyle_kapansin(p: subprocess.Popen):
    """Windows: konsol penceresi çarpıyla kapatılırsa llama-server arkada kalmasın (iş nesnesi, kapanınca sonlandır)."""
    import ctypes
    from ctypes import wintypes

    class Temel(ctypes.Structure):
        _fields_ = [("a", ctypes.c_int64), ("b", ctypes.c_int64), ("LimitFlags", wintypes.DWORD),
                    ("c", ctypes.c_size_t), ("d", ctypes.c_size_t), ("e", wintypes.DWORD),
                    ("f", ctypes.c_size_t), ("g", wintypes.DWORD), ("h", wintypes.DWORD)]

    class Genis(ctypes.Structure):
        _fields_ = [("temel", Temel), ("io", ctypes.c_uint64 * 6), ("m", ctypes.c_size_t * 4)]

    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.CreateJobObjectW.restype = wintypes.HANDLE
    k.CreateJobObjectW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR]
    k.SetInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
    k.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
    global _is_nesnesi
    if not _is_nesnesi:
        _is_nesnesi = k.CreateJobObjectW(None, None)
        g = Genis()
        g.temel.LimitFlags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        k.SetInformationJobObject(_is_nesnesi, 9, ctypes.byref(g), ctypes.sizeof(g))
    if not k.AssignProcessToJobObject(_is_nesnesi, int(p._handle)):
        log.warning("llama-server iş nesnesine eklenemedi: %s", ctypes.get_last_error())


_is_nesnesi = None


class Beyin:
    """llama-server sürecini açar, bekler ve kapatır."""

    def __init__(self):
        self.p: subprocess.Popen | None = None
        self.kilit = threading.RLock()

    @property
    def port(self) -> int:
        return int(os.environ.get("CIRAK_LLM_PORT", "8000"))

    def baslat(self):
        with self.kilit:
            if self.calisiyor():
                return
            exe, model = llama_yolu(), beyin_yolu()
            if not exe or not model:
                raise RuntimeError("kurulum eksik")
            from .config import bolum
            komut = [str(exe), "-m", str(model), "--host", "127.0.0.1", "--port", str(self.port),
                     "-c", str(bolum("llm").get("context", 4096)), "-np", "1", "--jinja"]
            ortam = dict(os.environ)
            if anahtar := os.environ.get("CIRAK_LLM_ANAHTAR"):
                ortam["LLAMA_API_KEY"] = anahtar  # komut satırında görünmesin
            kayit = (VERI / "llama.log").open("wb")
            ek = {"creationflags": subprocess.CREATE_NO_WINDOW} if os.name == "nt" else {}
            try:
                self.p = subprocess.Popen(komut, stdin=subprocess.DEVNULL, stdout=kayit, stderr=subprocess.STDOUT,
                                          cwd=exe.parent, env=ortam, **ek)
                if os.name == "nt":
                    _pencereyle_kapansin(self.p)
            finally:
                kayit.close()

    def calisiyor(self) -> bool:
        return bool(self.p and self.p.poll() is None)

    def hazir(self) -> bool:
        if not self.calisiyor():
            return False
        try:
            return requests.get(f"http://127.0.0.1:{self.port}/health", timeout=1.5).ok
        except requests.RequestException:
            return False

    def bekle(self, sn=240):
        bitis = time.time() + sn
        while time.time() < bitis:
            if self.p and self.p.poll() is not None:
                raise RuntimeError("Dil modeli açılamadı. Bellek yetmemiş olabilir; öteki programları kapatıp yeniden dene. "
                                   f"Kayıt: {VERI / 'llama.log'}")
            if self.hazir():
                return
            time.sleep(0.5)
        raise RuntimeError("Dil modeli zamanında açılmadı")

    def durdur(self):
        with self.kilit:
            if self.p and self.p.poll() is None:
                self.p.terminate()
                try:
                    self.p.wait(8)
                except subprocess.TimeoutExpired:
                    self.p.kill()
                    self.p.wait(5)
            self.p = None


BEYIN = Beyin()


# ---------------- kurulum işi ----------------

class Kurulum:
    def __init__(self):
        self.kilit = threading.Lock()
        self.is_: threading.Thread | None = None
        self.dur = False
        self.durum = {"asama": "bekliyor", "yazi": "", "inen": 0, "toplam": 0, "hata": ""}

    def calisiyor(self) -> bool:
        return bool(self.is_ and self.is_.is_alive())

    def baslat(self, s: dict):
        with self.kilit:
            if self.calisiyor():
                raise RuntimeError("kurulum zaten sürüyor")
            self.dur = False
            self.durum = {"asama": "kuruluyor", "yazi": "Hazırlanıyor", "inen": 0, "toplam": 0, "hata": ""}
            self.is_ = threading.Thread(target=self._calis, args=(s,), daemon=True)
            self.is_.start()

    def _calis(self, s: dict):
        try:
            isler = gerekenler(s)
            toplam = sum(i["bayt"] for i in isler)
            self.durum["toplam"] = toplam
            VERI.mkdir(parents=True, exist_ok=True)
            if toplam and shutil.disk_usage(VERI).free < toplam * 1.15 + 1e9:
                raise RuntimeError(f"Diskte yer az: yaklaşık {toplam * 1.15 / 1e9 + 1:.1f} GB boş yer gerekiyor")
            biten = 0
            for i in isler:
                self.durum["yazi"] = i["ad"] + " indiriliyor"
                self._indir(i, biten)
                biten += i["bayt"]
                self.durum["inen"] = biten
            if self.dur:
                raise Iptal()
            self.durum["yazi"] = "Model açılıyor"
            BEYIN.durdur()
            secim_yaz(s)
            BEYIN.baslat()
            BEYIN.bekle()
            self.durum.update(asama="hazir", yazi="Hazır")
        except Iptal:
            self.durum.update(asama="bekliyor", yazi="Durduruldu. Yeniden başlatırsan kaldığı yerden sürer.")
        except requests.RequestException as e:
            log.warning("indirme hatası: %s", e)
            self.durum.update(asama="hata", hata="İndirme yarıda kaldı. İnternetini kontrol edip yeniden dene; kaldığı yerden sürer.")
        except Exception as e:
            log.warning("kurulum hatası: %s", e)
            self.durum.update(asama="hata", hata=str(e))

    def _indir(self, i: dict, taban: int):
        def ilerle(n, once=0):
            self.durum["inen"] = taban + once + n
        dur = lambda: self.dur  # noqa: E731
        if i["tur"] == "llama":
            p, surum = i["p"], KATALOG["llama_surum"]
            arsiv = VERI / "indirilen" / p["dosya"]
            indir(f"https://github.com/ggml-org/llama.cpp/releases/download/{surum}/{p['dosya']}", arsiv, p["sha256"],
                  None, ilerle, dur)
            paketi_ac(arsiv, VERI / "llama" / surum)
            arsiv.unlink()
            if not llama_yolu():
                raise RuntimeError("llama-server pakette bulunamadı")
        elif i["tur"] == "hf":
            s = i["p"]
            indir(f"https://huggingface.co/{s['depo']}/resolve/{s['sha']}/{s['dosya']}", _hf_yolu(s), s["ozet"], s["bayt"], ilerle, dur)
        elif i["tur"] == "beyin":
            b = i["p"]
            indir(b["url"], VERI / "modeller" / b["dosya"], b["sha256"], b["bayt"], ilerle, dur)
        else:
            once = 0
            for f in KATALOG["kulak"]["dosyalar"]:
                yol = VERI / "modeller" / "kulak" / f["dosya"]
                if not yol.is_file():
                    indir(KATALOG["kulak"]["taban"] + f["dosya"], yol, f.get("sha256"), f["bayt"],
                          lambda n, o=once: ilerle(n, o), dur)
                once += f["bayt"]


KURULUM = Kurulum()


def ozet() -> dict:
    """Kurulum ekranının gösterdiği her şey."""
    s, gb = secim(), bellek_gb()
    eksik = not (s.get("beyin") and beyin_yolu(s) and kulak_yolu() and llama_yolu())
    d = dict(KURULUM.durum)
    if d["asama"] in ("bekliyor", "hazir") and not eksik and not KURULUM.calisiyor():
        d["asama"] = "hazir" if BEYIN.hazir() else "aciliyor" if BEYIN.calisiyor() else "kapali"
    try:
        ortak = sum(i["bayt"] for i in gerekenler({}))
        engel = ""
    except RuntimeError as e:
        ortak, engel = 0, str(e)
    return {"yerel": True, "kurulu": not eksik, "bellek_gb": gb, "onerilen": onerilen(gb), "secili": s.get("beyin", ""),
            "dosya": s.get("dosya", "") if s.get("beyin") == "kendi" else "",
            "topluluk": {k: s[k] for k in ("depo", "ad", "yazan", "dosya", "lisans", "atif")} if s.get("beyin") == "hf" else None, "ortak_bayt": ortak, "engel": engel, "veri": str(VERI), "durum": d,
            "beyinler": [{**{k: b[k] for k in ("id", "ad", "aciklama", "lisans", "en_az_gb", "bayt")}, "atif": b.get("atif")}
                         for b in KATALOG["beyinler"]]}


def secimi_dogrula(govde: dict) -> dict:
    bid = str(govde.get("beyin", ""))
    if bid == "kendi":
        p = Path(str(govde.get("dosya", "")).strip().strip('"')).expanduser()
        if p.suffix.lower() != ".gguf" or not p.is_file():
            raise ValueError("Bu yolda bir .gguf dosyası bulamadım")
        return {"beyin": "kendi", "dosya": str(p.resolve())}
    if bid == "hf":
        eski = secim()
        if eski.get("beyin") == "hf" and eski["depo"] == govde.get("depo") and eski["dosya"] == govde.get("dosya") and beyin_yolu(eski):
            return eski  # zaten inmiş; yeniden açarken internet gerekmesin
        from . import topluluk
        return topluluk.sec(str(govde.get("depo", "")).strip(), str(govde.get("dosya", "")))
    if not beyin(bid):
        raise ValueError("Böyle bir model yok")
    return {"beyin": bid}


def kimlik() -> dict:
    """Seçili modelin doğru künyesi: asistan 'seni kim yaptı?' sorusuna buna göre cevap verir."""
    s = secim()
    if s.get("beyin") == "hf":
        return {"base_model": s["ad"], "base_model_by": s["yazan"], "developer": "", "base_of": s.get("temel", "")}
    b = beyin(s.get("beyin", ""))
    if b:
        return {"base_model": b["temel_model"], "base_model_by": b["temel_yapan"], "developer": b["ince_ayar"]}
    return {"base_model": "", "base_model_by": "", "developer": ""}
