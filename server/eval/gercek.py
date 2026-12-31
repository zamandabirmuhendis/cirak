"""Gerçek modelle ve gerçek seslerle uçtan uca deneme.  server klasöründen:

    python -m eval.gercek model [--beyin qwen3-4b]      modeli indirir, Türkçe sınavı ve kısa bir sohbeti yapar
    python -m eval.gercek model --depo yazan/model      Hugging Face'teki hazır bir modelle
    python -m eval.gercek sesler [--cikti klasör]       hazır seslerin hepsini indirir, birer cümle söyletip .wav yazar
    python -m eval.gercek kulak                          bir hazır sese cümle söyletir, ses tanıma onu yazıya çevirir

İndirilenler --veri ile verilen klasöre iner (yoksa geçici klasör). GitHub'da "Gerçek deneme" iş akışı da burayı çalıştırır.
"""
import argparse
import os
import secrets
import sys
import tempfile
import time
import wave
from pathlib import Path

SOHBET = ["Merhaba, nasılsın?", "Seni kim geliştirdi?", "Türkiye'nin başkenti neresi?", "On yedi artı yirmi dört kaç?", "Bana iki cümlelik bir hikâye anlat.",
          "Güneş neden sıcak, bir ilkokul çocuğuna anlatır gibi söyle.", "Dün akşam ne yedim?", "Kapıyı aç.", "Yarın akşam misafir gelecek, ne pişirsem?",
          "Bugün biraz moralim bozuk."]
CUMLE = "Merhaba, ben Çırak. Işığı açtım, yarın sabah dokuzda seni uyandıracağım. Üç öğrenci gölde yüzüyor."


def yaz(s: str):
    print(s, flush=True)
    if f := os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(f, "a", encoding="utf-8") as d:
            d.write(s + "\n")


def model(a):
    from cirak.baslat import bos_port
    os.environ.update(CIRAK_YEREL="1", CIRAK_VERI=a.veri, CIRAK_LLM_ANAHTAR=secrets.token_urlsafe(16), CIRAK_LLM_PORT=str(bos_port(8137)),
                      CIRAK_CONFIG=str(Path(a.veri) / "config.yaml"))
    from eval import eval as sinav  # geçici kişisel klasörü ve sahte cihazları o kurar

    from cirak import llm, topluluk, yerel
    s = topluluk.sec(a.depo, "") if a.depo else yerel.secimi_dogrula({"beyin": a.beyin})
    yerel.KURULUM.baslat(s)
    son = ""
    while yerel.KURULUM.calisiyor():
        d = yerel.KURULUM.durum
        if d["yazi"] != son:
            son = d["yazi"]
            print(son, flush=True)
        time.sleep(1)
    if yerel.KURULUM.durum["asama"] != "hazir":
        sys.exit("Model açılmadı: " + yerel.KURULUM.durum["hata"])
    try:
        yaz(f"## {a.depo or a.beyin}\n\nBellek {yerel.bellek_gb()} GB, işlemci {os.cpu_count()} çekirdek\n")
        sinav.evi_kur()
        yaz("| Soru | Cevap | Süre |\n| --- | --- | --- |")
        gecmis: list = []
        for soz in SOHBET:
            t = time.time()
            try:
                c = llm.sohbet(gecmis, soz)["reply"]
            except Exception as e:
                c = f"HATA: {e}"
            yaz(f"| {soz} | {c.replace(chr(10), ' ').replace('|', '/')} | {time.time() - t:.1f} sn |")
        sys.argv = ["eval", "--etiket", (a.depo or a.beyin).replace("/", "__")]
        sinav.main()
        import json
        o = json.loads((sinav.HERE / "results" / f"{sys.argv[2]}.json").read_text(encoding="utf-8"))
        yaz(f"\n**Sınav: {o['gecen']}/{o['toplam']}** ({o['kuralla']} tanesi kuralla). Model süresi: ortalama {o['ortalama_sn']} sn, medyan {o['medyan_sn']} sn\n")
        for x in o["sonuc"]:
            if not x["gecti"]:
                yaz(f"- {x['cumle']} → {x['cevap'][:90]} ({x['hata']})")
    finally:
        yerel.BEYIN.durdur()


def sesler(a):
    os.environ.update(CIRAK_YEREL="1", CIRAK_VERI=a.veri, CIRAK_VERI_KLASORU=str(Path(a.veri) / "kisisel"), CIRAK_CONFIG=str(Path(a.veri) / "config.yaml"))
    from cirak import ses
    cikti, bozuk = Path(a.cikti), 0
    cikti.mkdir(parents=True, exist_ok=True)
    yaz("| Ses | Sonuç | Kaydın süresi | Üretme süresi |\n| --- | --- | --- | --- |")
    for h in ses.HAZIR:
        ses.hazir_indir(h["id"])
        while ses.IS["asama"] == "suruyor":
            time.sleep(0.5)
        if not ses.IS["bitti"]:
            bozuk += 1
            yaz(f"| {h['ad']} | OLMADI: {ses.IS['hata']} | | |")
            continue
        ses.uret("Isınma.", ses.IS["bitti"], 1.0)
        t = time.time()
        wav = ses.uret(CUMLE, ses.IS["bitti"], 1.0)
        sn = time.time() - t
        (cikti / f"{h['id']}.wav").write_bytes(wav)
        with wave.open(str(cikti / f"{h['id']}.wav")) as w:
            yaz(f"| {h['ad']} | konuştu | {w.getnframes() / w.getframerate():.1f} sn | {sn:.2f} sn |")
    if bozuk:
        sys.exit(1)


def kulak(a):
    """Kurulum dosyasındaki gibi, PyAV olmadan da çalışmalı (iş akışı bir PyAV ile, bir onsuz dener)."""
    import difflib
    import importlib.util
    import io
    import re

    import numpy as np
    os.environ.update(CIRAK_YEREL="1", CIRAK_VERI=a.veri, CIRAK_VERI_KLASORU=str(Path(a.veri) / "kisisel"), CIRAK_CONFIG=str(Path(a.veri) / "config.yaml"))
    from cirak import ses, stt, yerel
    for f in yerel.KATALOG["kulak"]["dosyalar"]:
        yerel.indir(yerel.KATALOG["kulak"]["taban"] + f["dosya"], Path(a.veri) / "modeller" / "kulak" / f["dosya"], f.get("sha256"), f["bayt"], lambda *_: None)
    kayit = Path(a.veri) / "kulak.wav"
    if not kayit.is_file():  # ikinci denemede aynı kayıt kullanılır: iki sonuç karşılaştırılabilsin
        ses.hazir_indir(ses.HAZIR[0]["id"])
        while ses.IS["asama"] == "suruyor":
            time.sleep(0.5)
        with wave.open(io.BytesIO(ses.uret(CUMLE, ses.IS["bitti"], 1.0))) as w:
            x, hiz = np.frombuffer(w.readframes(w.getnframes()), np.int16), w.getframerate()
        x = np.interp(np.arange(0, len(x), hiz / 16000), np.arange(len(x)), x).astype(np.int16)  # mikrofon gibi: 16 kHz, tek kanal
        with wave.open(str(kayit), "wb") as w:
            w.setnchannels(1), w.setsampwidth(2), w.setframerate(16000), w.writeframes(x.tobytes())
    pyav = "var" if importlib.util.find_spec("av") else "yok"
    r = stt.cevir(kayit.read_bytes())
    sade = lambda s: re.sub(r"[^a-zçğıöşü0-9 ]", "", s.replace("I", "ı").replace("İ", "i").lower())
    benzer = difflib.SequenceMatcher(None, sade(CUMLE), sade(r["text"])).ratio()
    yaz(f"| PyAV | Söylenen | Duyulan | Benzerlik | Süre |\n| --- | --- | --- | --- | --- |\n| {pyav} | {CUMLE} | {r['text']} | %{benzer * 100:.0f} | {r['ms'] / 1000:.1f} sn |")
    if benzer < 0.6:  # amaç duymanın çalıştığını görmek; doğruluk ölçüsü değil (yapay ses, zor cümle: ilk denemede %77)
        sys.exit(1)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ne", choices=["model", "sesler", "kulak"])
    ap.add_argument("--beyin", default="qwen3-4b")
    ap.add_argument("--depo", default="")
    ap.add_argument("--veri", default="")
    ap.add_argument("--cikti", default="ses-ornekleri")
    a = ap.parse_args()
    a.veri = str(Path(a.veri or tempfile.mkdtemp(prefix="cirak-gercek-")).resolve())
    {"model": model, "sesler": sesler, "kulak": kulak}[a.ne](a)


if __name__ == "__main__":
    main()
