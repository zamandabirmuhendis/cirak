"""Çırak'ın beyni. Bir cümle sırayla şuralara sorulur: sahne → eklenti kalıbı → cihaz kuralı → dil modeli.

Modelin cevabı JSON şemasıyla zorlanır: ya {"cevap": "..."} ya da {"arac": "...", "argumanlar": {...}}.
"""
import json
import logging
import os
import re
import time
from datetime import datetime

import requests

from . import araclar, ayarlar, dil, eklenti, fastpath, istem, kayit, memory, scenes, system, zaman
from .araclar import AYLAR, simdi
from .config import YEREL, bolum
from .devices import ev

log = logging.getLogger("cirak.llm")
cfg = bolum("llm")
ADRES = (f"http://127.0.0.1:{os.environ['CIRAK_LLM_PORT']}/v1" if YEREL and os.environ.get("CIRAK_LLM_PORT")
         else str(cfg.get("base_url", "http://127.0.0.1:8000/v1")).rstrip("/"))
http = requests.Session()
if YEREL and os.environ.get("CIRAK_LLM_ANAHTAR"):  # llama-server'a yalnız bu süreç ulaşsın
    http.headers["Authorization"] = "Bearer " + os.environ["CIRAK_LLM_ANAHTAR"]
GUNLER = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"]
ANLAMADIM = "Bunu anlayamadım, tekrar söyler misin?"
ZAMAN_SOR = {"celiski": "Zamanı tam anlayamadım, o yüzden kurmadım. Hangi gün, saat kaçta? Mesela: cumartesi on birde.",
             "zaman": "Ne zaman hatırlatayım? Mesela: yarın dokuzda.", "saat": "Saat kaçta hatırlatayım?"}

CTX = int(cfg.get("context", 4096))
CEVAP_TOKEN = 220
ARA_DK = float(cfg.get("session_gap_min", 30))  # bu kadar sessizlikten sonra yeni konuşma başlar
_son = {"t": 0.0}
_yarim = {"soz": "", "text": ""}  # zamanı sorulan hatırlatma: ilk cümle ve ne hatırlatılacağı


def simdi_satiri(n: datetime) -> str:
    h = n.hour
    vakit = "gece" if h < 5 else "sabah" if h < 11 else "öğle" if h < 14 else "öğleden sonra" if h < 18 else "akşam" if h < 22 else "gece"
    return f"[Şu an: {n.day} {AYLAR[n.month - 1]} {n.year} {GUNLER[n.weekday()]}, saat {n:%H:%M} ({vakit})]"


def durum() -> str:
    """hazir | aciliyor | kurulu_degil | kapali"""
    if YEREL:
        from . import yerel
        if not yerel.beyin_yolu():
            return "kurulu_degil"
    try:
        r = http.get(ADRES.removesuffix("/v1") + "/health", timeout=2)
        return "hazir" if r.ok else "aciliyor" if r.status_code == 503 else "kapali"
    except requests.RequestException:
        return "aciliyor" if YEREL and yerel.BEYIN.calisiyor() else "kapali"


def ulasilamadi() -> str:
    return {"kurulu_degil": "Bunu cevaplayabilmem için dil modelinin kurulması gerekiyor. Ayarlar'dan başlatabilirsin.",
            "aciliyor": "Dil modelim henüz açılıyor, birazdan yeniden dener misin?"}.get(
                durum(), "Dil modelime ulaşamıyorum. Ayarlar'daki durum bölümüne bakabilirsin.")


# ---------------- bağlam bütçesi: sığmazsa önce eski turlar, sonra hatıra satırları düşer ----------------

def _token(yazi: str) -> int:
    try:
        return len(http.post(ADRES.removesuffix("/v1") + "/tokenize", json={"content": yazi}, timeout=5).json()["tokens"])
    except Exception:
        return len(yazi) // 2  # yedek: Türkçede kabaca 2-3 harf/token, temkinli tarafta kal


def sigdir(msgs: list) -> list:
    """msgs = [sistem, *geçmiş, kullanıcı]"""
    butce = CTX - CEVAP_TOKEN - 120
    say = lambda: _token("\n".join(m["content"] for m in msgs)) + 6 * len(msgs)  # noqa: E731
    n = say()
    while n > butce and len(msgs) > 2:
        msgs = [msgs[0]] + msgs[3 if len(msgs) > 3 else 2:]
        n = say()
    if n > butce:
        u = msgs[-1]["content"].split("\n")
        msgs = msgs[:-1] + [{"role": "user", "content": "\n".join(s for s in u if not s.startswith(("[Önceki", "[Bildiklerin")))}]
        n = say()
    if n > butce:
        log.warning("istem bağlama sığmıyor (%s > %s token); profil çok uzun olabilir", n, butce)
    return msgs


def _istek(gecmis, soz, now, akis: bool, yalniz_cevap=False) -> dict:
    if gecmis and time.time() - _son["t"] > ARA_DK * 60:
        gecmis.clear()  # eski konuşmanın son turları yeni soruya karışmasın
    sistem, sema = istem.al()
    bas = simdi_satiri(now)
    if ayarlar.al("hafiza") and (hatira := memory.context_for(soz)):
        bas += "\n" + hatira
    msgs = sigdir([{"role": "system", "content": sistem}, *gecmis, {"role": "user", "content": f"{bas}\n{soz}"}])
    return {"model": cfg.get("model", "local"), "messages": msgs, "temperature": cfg.get("temperature", 0.5), "max_tokens": CEVAP_TOKEN,
            "stream": akis, "cache_prompt": True, "response_format": {
                "type": "json_schema", "json_schema": {"name": "cirak", "schema": sema["anyOf"][0] if yalniz_cevap else sema}},
            # düşünerek cevaplayan modeller de doğrudan cevap versin; yalnız kendi açtığımız llama-server'a söylenir
            **({"chat_template_kwargs": {"enable_thinking": False}} if YEREL else {})}


# ---------------- modelin bilinen hatalarını düzeltme ----------------

_NE = re.compile(r"\b(ne|neler|neyi|nelerdir|hangi)\b")


def denetle(o: dict, soz: str, now: datetime) -> dict | None:
    """None: araç uydurma görünüyor, yalnız sohbet cevabı istenmeli."""
    if "arac" not in o:
        return o
    t = dil.kucuk(soz)
    if o["arac"] == "add_reminder" and _NE.search(t) and "hatırlat" in t:
        return {"arac": "list_reminders", "argumanlar": {}}
    a = araclar.hepsi().get(o["arac"])
    if not a or (a.ipucu and not a.ipucu.search(t)):
        log.info("araç reddedildi: %s", o["arac"])
        return None
    if o["arac"] == "add_reminder":
        arg = o.get("argumanlar") or {}
        try:
            soru = zaman.soru(soz, zaman.vakit(arg["ne_zaman"], now), now)
        except (KeyError, TypeError, ValueError):
            soru = "celiski"
        if soru:  # yanlış ya da uydurma bir zamana sessizce kurmaktansa sor
            log.info("modelin verdiği zaman kurulmadı: %s", soru)
            _yarim.update(soz=soz, text=str(arg.get("text") or zaman.SOZSUZ))
            return {"cevap": ZAMAN_SOR[soru]}
    return o


def _zamani_soruldu(gecmis: list) -> bool:
    return bool(gecmis) and gecmis[-1]["content"].endswith(tuple(ZAMAN_SOR.values())) and time.time() - _son["t"] <= ARA_DK * 60


def _zaman_cevabi(gecmis: list, soz: str, now: datetime) -> dict | None:
    """Az önce zamanı sorduysak kısa cevabı ("cumartesi on birde", "dokuz") yarım kalan hatırlatmaya bağlar."""
    if not _zamani_soruldu(gecmis):
        return None
    soz = dil.ayikla(soz, ayarlar.uyandirma_sozu())[1] or soz
    if nz := zaman.tamamla(_yarim["soz"], soz, now):
        return {"cevap": araclar.calistir("add_reminder", {"text": _yarim["text"], "ne_zaman": nz}, now)[0]}
    if zaman.gun_cevabi(soz):  # gün geldi, saat hâlâ yok; yeni söylenen gün başa gelir ki o geçerli olsun
        _yarim["soz"] = f"{soz} {_yarim['soz']}"
        return {"cevap": ZAMAN_SOR["saat"]}
    return None


# ---------------- modelsiz yollar ----------------

def sahne_cihazlari(sc: dict) -> dict:
    """'ac' listesindekiler açılır, 'kapat' listesindekiler kapanır. Cihaz cevap vermezse sahne yine sürer."""
    hatalar = {}
    for acik, adlar in ((True, sc.get("ac") or []), (False, sc.get("kapat") or [])):
        if liste := list({c["id"]: c for ad in adlar for c in ev.bul(ad)}.values()):
            hatalar.update(ev.ayarla(liste, acik))
    return hatalar


def _sistem_cumlesi() -> str:
    s, p = system.stats(), []
    if s.get("temp_c") is not None:
        p.append(f"işlemci {s['temp_c']:.0f} derece")
    if s.get("mem_total_mb"):
        p.append(f"bellek {s['mem_used_mb'] / 1024:.1f} / {s['mem_total_mb'] / 1024:.1f} GB".replace(".", ","))
    if s.get("fan_percent") is not None:
        p.append(f"fan yüzde {s['fan_percent']}")
    son = "Biraz ısındım." if (s.get("temp_c") or 0) >= 80 else "Her şey yolunda."
    return (dil.buyuk_bas(", ".join(p)) + ". " if p else "") + son


def hizli(soz: str, now: datetime) -> dict | None:
    """{"cevap": ..., "sahne": {...}} ya da None (modele git)."""
    uyandi, kalan = dil.ayikla(soz, ayarlar.uyandirma_sozu())  # "Çırak, ışığı aç" yazıyla da gelebilir
    soz = kalan if uyandi and kalan else soz
    soz = re.sub(r"\s{2,}", lambda m: "\n" if "\n" in m[0] else " ", soz)  # boşluk yığını aşağıdaki düzenli ifadeleri kilitliyordu
    if sc := scenes.match(soz):
        sozler, sonra = scenes.sozler(sc), sc.get("cihaz_zamani") == "sozden_sonra"
        if not sonra:  # "sözden sonra" ise istemci sözü bitirince /scene/<id>/devices çağırır
            sahne_cihazlari(sc)
        return {"cevap": sozler[0], "sahne": {"id": sc["id"], "ad": sc.get("ad") or sc["id"], "sozler": sozler[1:],
                                              "istemci": sc.get("istemci") or [], "muzik": bool(scenes.muzik(sc["id"])), "cihaz_sonra": sonra, "sifirla": bool(sc.get("gecmisi_sil"))}}
    if (c := eklenti.cevapla(soz)) is not None:
        return {"cevap": c}
    if fastpath.sistem_sorusu(soz):
        return {"cevap": _sistem_cumlesi()}
    if a := zaman.hatirlatma(soz, now):
        return {"cevap": araclar.calistir("add_reminder", a, now)[0]}
    if zaman.liste_sorusu(soz):
        return {"cevap": araclar.calistir("list_reminders", {}, now)[0]}
    if (k := kayit.coz(soz)) and k[0] in araclar.hepsi():
        return {"cevap": araclar.calistir(*k, now)[0]}
    if cfg.get("fastpath", True) and (isler := fastpath.sirali(soz)):
        return {"cevap": " ".join(araclar.anlat_plug({}, {"adlar": [c["ad"] for c in i["liste"]], "on": i["on"],
                                                          "hatalar": ev.ayarla(i["liste"], i["on"])}, now) for i in isler)}
    if cfg.get("fastpath", True) and (m := fastpath.esle(soz)):
        ad, args = m
        liste = args["liste"]
        if ad == "durum":
            d = ev.durum()
            return {"cevap": araclar.anlat_durum({}, {c["ad"]: d.get(c["id"]) for c in liste}, now)}
        r = {"adlar": [c["ad"] for c in liste], "on": args["on"], "hatalar": ev.ayarla(liste, args["on"])}
        return {"cevap": araclar.anlat_plug({}, r, now)}
    return None


def _kaydet(gecmis, soz, cevap):
    if ayarlar.al("hafiza"):
        memory.log_exchange(soz, cevap)
    _son["t"] = time.time()
    gecmis += [{"role": "user", "content": soz}, {"role": "assistant", "content": cevap}]
    kal = 2 * int(cfg.get("history_turns", 3))
    del gecmis[:len(gecmis) - kal if kal else len(gecmis)]


# ---------------- akış ----------------

_BAS = re.compile(r'^\s*\{\s*"cevap"\s*:\s*"')


def _oku(istek: dict, olcum: dict):
    """Modelin akışını okur; "cevap" metnini geldikçe yield eder, sonunda (ham JSON, söylenen metin) döner."""
    ham, soylenen, kacis, bitti, icinde = "", "", False, False, None
    with http.post(ADRES + "/chat/completions", json=istek, stream=True, timeout=600 if YEREL else 180) as r:
        r.raise_for_status()
        for satir in r.iter_lines():
            satir = satir.decode("utf-8") if satir else ""
            if not satir.startswith("data: ") or satir == "data: [DONE]":
                continue
            d = json.loads(satir[6:])
            if t := d.get("timings"):
                olcum.update({k: round(t[k]) for k in ("prompt_n", "prompt_ms", "predicted_n", "predicted_ms", "cache_n") if t.get(k) is not None})
            parca = ((d.get("choices") or [{}])[0].get("delta") or {}).get("content") or ""
            if not parca:
                continue
            ham += parca
            if icinde is None:  # cevap mı araç mı henüz belli değil
                if m := _BAS.match(ham):
                    icinde, parca = True, ham[m.end():]
                elif '"arac"' in ham:
                    icinde = False
            if not icinde or bitti:
                continue
            cikan = ""
            for c in parca:
                if kacis:
                    cikan, kacis = cikan + {"n": " ", "t": " "}.get(c, c), False
                elif c == "\\":
                    kacis = True
                elif c == '"':
                    bitti = True
                    break
                else:
                    cikan += c
            if cikan:
                soylenen += cikan
                yield cikan
    return ham, soylenen


def _coz(ham: str, soylenen: str) -> dict:
    try:
        o = json.loads(ham)
        if isinstance(o, dict) and ("cevap" in o or "arac" in o):
            return o
    except ValueError:
        log.warning("model geçersiz JSON yazdı")
    return {"cevap": soylenen or ANLAMADIM}


def sohbet_akisi(gecmis: list[dict], soz: str):
    """Olaylar: {"t": "delta", "text"}… ve sonda {"t": "done", "reply", "ms", "sahne"?, "arac"?}"""
    t0, now, olcum = time.time(), simdi(), {}
    h = hizli(soz, now) or _zaman_cevabi(gecmis, soz, now)
    if h:
        yield {"t": "delta", "text": h["cevap"]}
        if (h.get("sahne") or {}).get("sifirla"):
            gecmis.clear()  # iyi geceler, eve dönüş: sohbet baştan başlar
        else:
            _kaydet(gecmis, soz, h["cevap"])
        yield {"t": "done", "reply": h["cevap"], "ms": round((time.time() - t0) * 1000), "sahne": h.get("sahne"), "modelsiz": True}
        return

    def aktar(istek):
        g = _oku(istek, olcum)
        while True:
            try:
                p = next(g)
            except StopIteration as e:
                return e.value
            olcum.setdefault("ilk_ms", round((time.time() - t0) * 1000))
            yield {"t": "delta", "text": p}

    # zaman sorusunun cevabı tek başına "hatırlat" demez; ilk cümleyle birlikte denetlenir
    tam = f"{soz} {_yarim['soz']}" if _zamani_soruldu(gecmis) and not zaman.TETIK.search(dil.kucuk(soz)) else soz
    ham, soylenen = yield from aktar(_istek(gecmis, soz, now, True))
    o = denetle(_coz(ham, soylenen), tam if zaman.zaman_sozu(soz) else soz, now)  # konu değiştiyse soru yinelenmez
    if o is None:  # araç reddedildi: yalnız sohbet cevabı iste
        ham, soylenen = yield from aktar(_istek(gecmis, soz, now, True, yalniz_cevap=True))
        o = _coz(ham, soylenen)
        o = o if "cevap" in o else {"cevap": ANLAMADIM}
    arac = None
    if "arac" in o:
        cevap, arac = araclar.calistir(o["arac"], o.get("argumanlar"), now)
    else:
        cevap = str(o["cevap"]).strip() or ANLAMADIM
        ek = ""
        if cevap in ZAMAN_SOR.values():
            pass
        elif tam != soz and re.search(r"hatırlat|ayarla|kurdu|kuruyor", dil.kucuk(cevap)):  # "sen seç" → "19:00'a ayarladım": kurulmadı
            ek = " Henüz kurmadım. " + ZAMAN_SOR["saat"]
        elif kayit.bos_is(soz, cevap, [a for c in ev.liste for a in ev.adlari(c)]):  # "burası karanlık" → "ışıkları açtım": açılmadı
            ek = " Dur, bunu aslında yapmadım. Kısaca söyler misin? Mesela: ışığı aç."
        elif kayit.bos_soz(soz, cevap):  # araç çağırmadan "yaptım" dedi; kullanıcı yapıldığını sanmasın
            ek = " Dur, bunu aslında yapmadım. Daha kısa söyler misin? Mesela: bunu hatırla, kedimin adı Pamuk."
        if ek:
            cevap += ek
            if soylenen:
                yield {"t": "delta", "text": ek}
    if arac or not soylenen:
        yield {"t": "delta", "text": cevap}
    _kaydet(gecmis, soz, cevap)
    yield {"t": "done", "reply": cevap, "ms": round((time.time() - t0) * 1000), "olcum": olcum, "arac": arac["name"] if arac else None}


def sohbet(gecmis: list[dict], soz: str) -> dict:
    """Akışsız kullanım (ölçüm, testler): son olayı döner."""
    son = {}
    for son in sohbet_akisi(gecmis, soz):
        pass
    return son
