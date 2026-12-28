"""Hazır modeller: insanların Hugging Face'te paylaştığı GGUF modelleri arasından seçmek.

Liste canlıdır; biri yeni bir model yayımlayınca burada kendiliğinden görünür. Yalnız lisansı serbest kullanıma izin veren modeller
gösterilir. Çırak modeli dağıtmaz: kullanıcı onu yayımlayanın sayfasından indirir, lisansı ve sayfası ekranda durur.
İnternete yalnız kullanıcı bu sekmeyi açınca ya da arama yapınca çıkılır; aranan söz dışında bir şey gönderilmez.
"""
import re
import time
from math import ceil

import requests

API = "https://huggingface.co/api/models"
SITE = "https://huggingface.co/"
LISANS = {"apache-2.0": "Apache-2.0", "mit": "MIT", "bsd-3-clause": "BSD-3", "bsd-2-clause": "BSD-2", "cc0-1.0": "CC0", "cc-by-4.0": "CC BY 4.0"}
BILGE = {"yazi": "Built with Bilge", "url": "https://bilge.gov.tr/license"}
GRUPLAR = {"bilge": {"search": "bilge"}, "qwen": {"author": "Qwen"}, "turkce": {"search": "turkish"}}
# sohbet edemeyen ya da burada işe yaramayan türler
OLMAZ = re.compile(r"embed|rerank|translat|-base\b|[-_.]base[-_.]|vision|-vl\b|-vl-|whisper|tts|ocr|guard|coder|reward|math|mmproj|draft|lora|voice|persona|uncensored|abliterat|heretic|\basr\b|thinking", re.I)
TUR = {None, "text-generation", "conversational", "image-text-to-text", "any-to-any"}
# küçükten büyüğe değil, denenecek sırayla: boy ile doğruluk dengesi en iyi olan önce
SIRA = ["Q4_K_M", "Q4_K_S", "IQ4_XS", "Q4_0", "Q5_K_M", "Q5_K_S", "Q6_K", "Q8_0"]
DEPO = re.compile(r"[A-Za-z0-9][\w.-]{0,95}/[A-Za-z0-9][\w.-]{0,95}")
_bellek: dict = {}


def _al(url: str, **param):
    anahtar = (url, tuple(sorted(param.items())))
    t, v = _bellek.get(anahtar, (0, None))
    if time.time() - t > 600:
        try:
            r = requests.get(url, params=param, timeout=(8, 20))
            r.raise_for_status()
            v = r.json()
        except (requests.RequestException, ValueError):
            raise RuntimeError("Hugging Face'e ulaşamadım. İnternetini kontrol edip yeniden dene.") from None
        if len(_bellek) > 60:
            _bellek.clear()
        _bellek[anahtar] = (time.time(), v)
    return v


def _etiket(m: dict, on: str) -> list[str]:
    return [t[len(on):] for t in m.get("tags") or [] if isinstance(t, str) and t.startswith(on)]


def _bilge_mi(m: dict) -> bool:
    return any("bilge-9b" in b.lower() for b in _etiket(m, "base_model:")) or "built-with-bilge" in (m.get("tags") or [])


def _lisans(m: dict) -> dict | None:
    """Gösterilecek lisans; serbest kullanıma izin verdiği bilinmiyorsa None (model listelenmez)."""
    kod = next(iter(_etiket(m, "license:")), "")
    if kod in LISANS:
        return {"ad": LISANS[kod], "atif": None}
    return {"ad": "Bilge Topluluk Lisansı", "atif": BILGE} if kod == "other" and _bilge_mi(m) else None


def ara(grup: str = "", soz: str = "") -> list[dict]:
    param = {"filter": "gguf", "sort": "downloads", "direction": "-1", "limit": "60", "full": "true"}
    soz = re.sub(r"[^\w .-]", " ", soz).strip()[:60]
    if soz:
        param["search"] = soz
    elif grup in GRUPLAR:
        param |= GRUPLAR[grup]
    else:
        raise ValueError("Böyle bir liste yok")
    out = []
    for m in _al(API, **param):
        depo, lisans = str(m.get("id", "")), _lisans(m)
        if not (lisans and DEPO.fullmatch(depo)) or m.get("gated") or m.get("private") or OLMAZ.search(depo.split("/")[1]):
            continue
        if m.get("pipeline_tag") not in TUR or _buyuk(depo) or grup == "bilge" and not soz and not _bilge_mi(m):
            continue
        out.append({"depo": depo, "ad": _sade_ad(depo), "yazan": depo.split("/")[0], "indirme": int(m.get("downloads") or 0),
                    "lisans": lisans["ad"], "guncel": str(m.get("lastModified", ""))[:10], "sayfa": SITE + depo})
    return out[:24]


def _buyuk(depo: str) -> bool:
    """Ev bilgisayarına sığmayacak kadar büyük: adında 40B ve üstü yazanlar."""
    return any(float(x) >= 40 for x in re.findall(r"(?<![\w.])(\d+(?:\.\d+)?)B(?![a-z])", depo.replace("_", "-"), re.I))


def _sade_ad(depo: str) -> str:
    return re.sub(r"[-_.]?(i1-)?GGUF$", "", depo.split("/")[1], flags=re.I).replace("_", " ")


def ayrinti(depo: str) -> dict:
    """Seçilen modelin inecek dosyaları. En uygun sıkıştırma başta."""
    if not DEPO.fullmatch(depo):
        raise ValueError("Model adı kullanıcı/model biçiminde olmalı")
    m = _al(f"{API}/{depo}")
    lisans = _lisans(m)
    if not lisans or m.get("gated"):
        raise ValueError("Bu modelin lisansı serbest kullanıma açık görünmüyor. Kullanmak istersen sayfasından kendin indirip Kendi dosyam'dan ekle.")
    dosyalar = []
    for f in _al(f"{API}/{depo}/tree/{m['sha']}", recursive="true"):
        yol, ozet = str(f.get("path", "")), (f.get("lfs") or {}).get("oid", "")
        tur = next((s for s in SIRA if re.search(rf"(?<![A-Za-z0-9]){s}(?![A-Za-z0-9_])", yol, re.I)), None)
        if tur and yol.endswith(".gguf") and re.fullmatch(r"[0-9a-f]{64}", ozet) and not re.search(r"-\d{5}-of-|mmproj|compat", yol):
            dosyalar.append({"dosya": yol, "tur": tur, "bayt": int(f["size"]), "ozet": ozet, "en_az_gb": bellek_ihtiyaci(int(f["size"]))})
    dosyalar.sort(key=lambda d: SIRA.index(d["tur"]))
    if not dosyalar:
        raise ValueError("Bu modelde kullanabileceğim tek parça bir .gguf dosyası bulamadım")
    temel = [b for b in _etiket(m, "base_model:") if ":" not in b and b != depo]
    return {"depo": depo, "ad": _sade_ad(depo), "yazan": depo.split("/")[0], "sha": m["sha"], "lisans": lisans["ad"], "atif": lisans["atif"],
            "temel": temel[-1] if temel else "", "sayfa": SITE + depo, "dosyalar": dosyalar[:4]}


def bellek_ihtiyaci(bayt: int) -> int:
    """Kabaca: model, konuşma belleği ve bilgisayarın geri kalanı."""
    gb = bayt / 1e9 * 1.1 + 5
    return next((g for g in (8, 12, 16, 24, 32, 48, 64) if gb <= g + 0.2), ceil(gb))


def sec(depo: str, dosya: str) -> dict:
    """Kurulum için kaydedilecek seçim. Adres ve özet Hugging Face'ten alınır, arayüzden gelene güvenilmez."""
    a = ayrinti(depo)
    d = next((x for x in a["dosyalar"] if x["dosya"] == dosya), a["dosyalar"][0] if not dosya else None)
    if not d:
        raise ValueError("Böyle bir dosya yok")
    return {"beyin": "hf", **{k: a[k] for k in ("depo", "ad", "yazan", "sha", "lisans", "atif", "temel")}, **{k: d[k] for k in ("dosya", "bayt", "ozet")}}
