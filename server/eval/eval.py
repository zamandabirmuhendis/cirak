"""Çırak'ın test seti:  python -m eval.eval [--ilk 5] [--etiket deneme1] [--hizli-yok | --modelsiz]

server klasöründen çalıştır; dil modeli açık olmalı (varsayılan adres 127.0.0.1:8000). Asistanın tam akışını süreç içinde
çağırır. Geçici bir klasör ve üç sahte cihaz kullanır; gerçek cihazlara, hafızaya ve ayarlara dokunmaz.
--modelsiz: yalnız kurallarla çözülen cümleleri sınar, model istemez.
Sonuç eval/results/<etiket>.json'a da yazılır.
"""
import argparse
import json
import os
import re
import statistics
import tempfile
import time
from datetime import datetime, timedelta
from pathlib import Path

import yaml

os.environ["CIRAK_VERI_KLASORU"] = tempfile.mkdtemp(prefix="cirak-eval-")  # cirak yüklenmeden önce ayarlanmalı

from cirak import araclar, llm, store  # noqa: E402
from cirak.devices import ev  # noqa: E402

HERE = Path(__file__).parent
CIHAZLAR = [("Işık", ["lamba"], "isik"), ("Priz 2", ["ikinci priz", "2 numaralı priz"], "priz"), ("Priz 3", ["üçüncü priz", "3 numaralı priz", "priz üç"], "priz")]


def evi_kur() -> list[str]:
    for c in list(ev.liste):
        ev.sil(c["id"])
    return [ev.ekle({"ad": ad, "adlar": adlar, "tur": tur, "surucu": "deneme", "ayar": {}})["id"] for ad, adlar, tur in CIHAZLAR]


def beklenen_saat(s: str, now: datetime) -> datetime:
    if s.startswith("+") and s.endswith("m"):
        return now + timedelta(minutes=int(s[1:-1]))
    gun, hm = s.split()
    h, m = map(int, hm.split(":"))
    d = (now + timedelta(days=int(gun[1:-1]))).replace(hour=h, minute=m, second=0, microsecond=0)
    return d if d > now else d + timedelta(days=1)  # saat bugün geçtiyse doğru cevap yarındır


def denetle(e: dict, r: dict, cagri: list, once: list, sonra: list, now: datetime) -> str | None:
    """None: geçti; yoksa neden kaldığı."""
    arac, adlar = e["tool"], [c["name"] for c in cagri]
    if arac == "none":
        if adlar or once != sonra:
            return f"araç çağrılmamalıydı: {adlar}"
        if e.get("answer_contains", "").lower() not in r["reply"].lower():
            return f"cevapta '{e['answer_contains']}' yok"
        return "cevapta saat yok" if e.get("answer_time") and not re.search(r"\d{1,2}[:.]\d{2}", r["reply"]) else None
    if arac == "set_plug":
        istenen = [e["on"] if i in e["outlets"] else o for i, o in enumerate(once, 1)]
        return None if sonra == istenen else f"cihazlar yanlış: {once} → {sonra}, istenen {istenen}"
    if arac == "plug_status":
        return "soru cihazı değiştirdi" if once != sonra else None if "plug_status" in adlar or r.get("modelsiz") else f"durum okunmadı: {adlar}"
    if arac not in adlar:
        return f"{arac} çağrılmadı: {adlar}"
    c = next(c for c in cagri if c["name"] == arac)
    if arac == "add_reminder":
        saat, istenen = (c["result"] or {}).get("due_at"), beklenen_saat(e["due"], now)
        if not saat or abs((datetime.fromisoformat(saat).replace(tzinfo=now.tzinfo) - istenen).total_seconds()) > 120:
            return f"saat yanlış: {saat}, istenen {istenen:%Y-%m-%dT%H:%M}"
    if arac == "remember" and e.get("contains", "").lower() not in c["args"].get("bilgi", "").lower():
        return f"bilgi eksik: {c['args']}"
    if arac == "log_activity" and e.get("kind_contains", "") not in (c["args"].get("kind", "") + c["args"].get("note", "")).lower():
        return f"tür yanlış: {c['args']}"
    return None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ilk", type=int, default=0, help="yalnız ilk N cümle")
    ap.add_argument("--etiket", default=datetime.now().strftime("%Y%m%d-%H%M"))
    ap.add_argument("--adres", help="dil modelinin adresi, ör. http://127.0.0.1:8000/v1")
    ap.add_argument("--hizli-yok", action="store_true", help="kuralları kapat, her cümleyi modele sor")
    ap.add_argument("--modelsiz", action="store_true", help="modele gitmesi gereken cümleleri atla")
    a = ap.parse_args()
    if a.adres:
        llm.ADRES = a.adres.rstrip("/")
    if a.hizli_yok:
        llm.hizli = lambda soz, now: None

    cagri: list = []
    asil = araclar.calistir

    def yakala(*x, **k):
        cumle, kayit = asil(*x, **k)
        cagri.append(kayit)
        return cumle, kayit
    araclar.calistir = yakala

    vakalar = yaml.safe_load((HERE / "cases.yaml").read_text(encoding="utf-8"))
    sonuc, atlanan = [], 0
    kimlikler = evi_kur()
    for i, v in enumerate(vakalar[:a.ilk or None], 1):
        e = {("on" if k is True else k): x for k, x in v["expect"].items()}  # YAML 1.1 "on" sözünü true sayar
        for n, c in enumerate(kimlikler, 1):  # "aç" için hepsi kapalı, "kapat" için hepsi açık başlar; ötekilerde yalnız ışık açıktır
            ev.ayarla([ev.al(c)], (not e["on"]) if "on" in e else n == 1)
        for m in v.get("memory", []):
            store.remember(m)
        durum = lambda: [ev.durum().get(c) for c in kimlikler]  # noqa: E731
        once, now = durum(), araclar.simdi()
        cagri.clear()
        if a.modelsiz and not (h := llm.hizli(v["msg"], now)):
            atlanan += 1
            continue
        t = time.time()
        try:
            r = {"reply": h["cevap"], "modelsiz": True} if a.modelsiz else llm.sohbet([], v["msg"])
        except Exception as x:  # model düşse de kalanlar sürsün
            r = {"reply": f"HATA: {x}"}
        sn, hata = time.time() - t, denetle(e, r, list(cagri), once, durum(), now)
        sonuc.append({"cumle": v["msg"], "gecti": hata is None, "hata": hata, "cevap": r["reply"], "sn": round(sn, 2),
                      "modelsiz": bool(r.get("modelsiz")), "cagri": list(cagri), "olcum": r.get("olcum")})
        print(f"{'✓' if hata is None else '✗'} {i:2d} {sn:5.1f} sn  {v['msg']:<46} {r['reply'][:60]!r}" + (f"\n          → {hata}" if hata else ""), flush=True)

    gecen, sureler = sum(s["gecti"] for s in sonuc), [s["sn"] for s in sonuc if not s["modelsiz"]] or [0.0]
    ozet = {"etiket": a.etiket, "tarih": datetime.now().isoformat(timespec="seconds"), "gecen": gecen, "toplam": len(sonuc),
            "yuzde": round(100 * gecen / max(1, len(sonuc)), 1), "kuralla": sum(s["modelsiz"] for s in sonuc),
            "ortalama_sn": round(statistics.mean(sureler), 2), "medyan_sn": round(statistics.median(sureler), 2), "sonuc": sonuc}
    (HERE / "results").mkdir(exist_ok=True)
    (HERE / "results" / f"{a.etiket}.json").write_text(json.dumps(ozet, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    print(f"\n{gecen}/{len(sonuc)} geçti (%{ozet['yuzde']}), {ozet['kuralla']} tanesi kuralla" + (f", {atlanan} atlandı" if atlanan else "")
          + f". Model süresi: ortalama {ozet['ortalama_sn']} sn, medyan {ozet['medyan_sn']} sn")


if __name__ == "__main__":
    main()
