"""Hugging Face'ten model seçme. İnternet yerine küçük bir taklit sunucu kullanılır."""
import hashlib
import json

import pytest

from cirak import istem, topluluk, yerel

GGUF = b"GGUF" + b"\0" * 5000
OZET = hashlib.sha256(GGUF).hexdigest()
BILGE = ["gguf", "tr", "base_model:BILGEM-AI/Bilge-9B-base", "base_model:quantized:BILGEM-AI/Bilge-9B-base", "license:other"]


def m(depo, etiket, **ek):
    return {"id": depo, "downloads": 1500, "lastModified": "2026-12-20T10:00:00.000Z", "tags": etiket, "private": False, "gated": False, "sha": "a" * 40, **ek}


MODELLER = [m("ali/Ali-Bilge-9B-Sohbet-GGUF", BILGE), m("veli/bilge-9b-base-gguf", BILGE), m("oya/Bilge-Embedding-1B-GGUF", BILGE),
            m("can/bilge-14b-GGUF", ["gguf", "license:other"]), m("ece/Baska-9B-GGUF", ["gguf", "license:apache-2.0"]),
            m("nur/Kapali-Bilge-9B-GGUF", BILGE, gated="manual"), m("ahu/Kisitli-GGUF", ["gguf", "license:cc-by-nc-4.0"])]
AGAC = [{"path": "x-Q8_0.gguf", "size": 9_600_000_000, "lfs": {"oid": "b" * 64}}, {"path": "x-Q4_K_M.gguf", "size": len(GGUF), "lfs": {"oid": OZET}},
        {"path": "x-compat-Q4_K_M.gguf", "size": 5, "lfs": {"oid": "c" * 64}}, {"path": "x-Q5_K_M-00001-of-00002.gguf", "size": 5, "lfs": {"oid": "c" * 64}},
        {"path": "mmproj-Q8_0.gguf", "size": 5, "lfs": {"oid": "c" * 64}}, {"path": "README.md", "size": 5}]


@pytest.fixture
def hf(sunucu, monkeypatch):
    def cevapla(yontem, yol, govde, baslik):
        yol = yol.split("?")[0]
        if yol == "/api/models":
            return 200, MODELLER
        if "/tree/" in yol:
            return 200, AGAC
        return next(((200, x) for x in MODELLER if yol == "/api/models/" + x["id"]), (404, {}))
    adres, gelen = sunucu(cevapla)
    monkeypatch.setattr(topluluk, "API", adres + "/api/models")
    topluluk._bellek.clear()
    yield gelen
    topluluk._bellek.clear()


def test_liste_yalniz_kullanilabilir_modelleri_gosterir(hf):
    assert [x["depo"] for x in topluluk.ara("bilge")] == ["ali/Ali-Bilge-9B-Sohbet-GGUF"]
    a = topluluk.ara("bilge")[0]
    assert a["ad"] == "Ali-Bilge-9B-Sohbet" and a["lisans"] == "Bilge Topluluk Lisansı" and a["guncel"] == "2026-12-20"
    assert [x["depo"] for x in topluluk.ara(soz="9b")] == ["ali/Ali-Bilge-9B-Sohbet-GGUF", "ece/Baska-9B-GGUF"]
    assert len(hf) == 2  # aynı istek ikinci kez gitmez


def test_ayrinti_uygun_dosyayi_basa_koyar(hf):
    a = topluluk.ayrinti("ali/Ali-Bilge-9B-Sohbet-GGUF")
    assert [d["tur"] for d in a["dosyalar"]] == ["Q4_K_M", "Q8_0"] and a["dosyalar"][1]["en_az_gb"] == 16
    assert a["temel"] == "BILGEM-AI/Bilge-9B-base" and a["atif"]["yazi"] == "Built with Bilge"
    for kotu in ("ahu/Kisitli-GGUF", "nur/Kapali-Bilge-9B-GGUF"):
        with pytest.raises(ValueError, match="lisansı"):
            topluluk.ayrinti(kotu)
    with pytest.raises(ValueError):
        topluluk.ayrinti("../../etc")


def test_bellek_tahmini():
    assert [topluluk.bellek_ihtiyaci(int(g * 1e9)) for g in (2.5, 5.53, 5.97, 9.6)] == [8, 12, 12, 16]


def test_secilen_model_iner_ve_dogru_tanitilir(hf, tmp_path, monkeypatch):
    monkeypatch.setattr(yerel, "VERI", tmp_path)
    monkeypatch.setattr(yerel, "SECIM", tmp_path / "kurulum.json")
    s = yerel.secimi_dogrula({"beyin": "hf", "depo": "ali/Ali-Bilge-9B-Sohbet-GGUF", "dosya": "x-Q4_K_M.gguf"})
    assert s["ozet"] == OZET and s["sha"] == "a" * 40
    assert [i["tur"] for i in yerel.gerekenler(s) if i["tur"] == "hf"] == ["hf"]
    istenen = []

    def indir(url, hedef, *a):
        istenen.append(url)
        hedef.parent.mkdir(parents=True)
        hedef.write_bytes(GGUF)
    monkeypatch.setattr(yerel, "indir", indir)
    yerel.KURULUM._indir({"tur": "hf", "p": s}, 0)
    assert istenen == [f"https://huggingface.co/ali/Ali-Bilge-9B-Sohbet-GGUF/resolve/{'a' * 40}/x-Q4_K_M.gguf"]
    assert yerel.beyin_yolu(s).is_file() and not [i for i in yerel.gerekenler(s) if i["tur"] == "hf"]
    yerel.secim_yaz(s)
    assert yerel.ozet()["topluluk"]["yazan"] == "ali"
    n = len(hf)
    assert yerel.secimi_dogrula({"beyin": "hf", "depo": s["depo"], "dosya": s["dosya"]}) == s and len(hf) == n  # inmişse internet gerekmez
    monkeypatch.setattr(istem, "YEREL", True)
    assert istem.kunye("Çırak")[1] == ("Dil modelim Ali-Bilge-9B-Sohbet, onu Hugging Face'te ali yayımladı. Temeli BILGEM-AI/Bilge-9B-base. "
                                       "Ben de onunla senin için çalışan Çırak.")
    json.dumps(s)


def test_olmayan_dosya_ve_internet_yok(hf, monkeypatch):
    with pytest.raises(ValueError):
        topluluk.sec("ali/Ali-Bilge-9B-Sohbet-GGUF", "yok.gguf")
    monkeypatch.setattr(topluluk, "API", "http://127.0.0.1:9/api")
    with pytest.raises(RuntimeError, match="ulaşamadım"):
        topluluk.ara("qwen")
