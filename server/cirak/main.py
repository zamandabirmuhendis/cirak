"""HTTP sunucusu. İstemciler (tarayıcı, telefon, Mac uygulaması) yalnız buradaki uçları kullanır."""
import asyncio
import json
import logging
import mimetypes
import threading
import time
from collections import deque
from contextlib import asynccontextmanager
from pathlib import Path

import requests
from fastapi import FastAPI, HTTPException, Request, Response, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from . import __version__, auth, ayarlar, devices, eklenti, llm, memory, routines, scenes, ses, store, stt, system
from .araclar import simdi
from .config import CONFIG, ROOT, YEREL, bolum
from .devices import ev

if YEREL:
    from . import topluluk, yerel

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")
log = logging.getLogger("cirak")
for uzanti, tur in ((".js", "text/javascript"), (".css", "text/css"), (".woff2", "font/woff2"),
                    (".webmanifest", "application/manifest+json"), (".svg", "image/svg+xml")):
    mimetypes.add_type(tur, uzanti)  # Windows'ta kayıt defteri .js'yi yanlış tanıtabiliyor
WEB = Path(CONFIG.get("web_dir") or ROOT.parent / "clients" / "web")
CSP = ("default-src 'self'; connect-src 'self' ws: wss: http: https:; img-src 'self' data: blob:; media-src 'self' blob:; "
       "object-src 'none'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'")

GECMIS: list[dict] = []
BILDIRIM: deque = deque(maxlen=50)


def bildir(text: str, kind: str = "rutin", **ek):
    son = BILDIRIM[-1]["id"] if BILDIRIM else 0
    BILDIRIM.append({"id": max(int(time.time() * 1000), son + 1), "kind": kind, "text": text, **ek})


async def hatirlatici_dongusu():
    while True:
        try:
            for r in store.pop_due(simdi().strftime("%Y-%m-%dT%H:%M")):
                bildir(r["text"], "hatirlatma", due_at=r["due_at"])
        except Exception as e:
            log.warning("hatırlatıcılar okunamadı: %s", e)
        await asyncio.sleep(15)


@asynccontextmanager
async def omur(app):
    if YEREL and yerel.ozet()["kurulu"]:
        try:
            yerel.BEYIN.baslat()
        except Exception as e:
            log.warning("dil modeli açılamadı: %s", e)
    threading.Thread(target=ses.isit, daemon=True).start()
    isler = [asyncio.create_task(hatirlatici_dongusu()), asyncio.create_task(routines.loop(bildir))]
    yield
    for i in isler:
        i.cancel()


app = FastAPI(title="Çırak", version=__version__, lifespan=omur, docs_url=None, redoc_url=None, openapi_url=None)
app.middleware("http")(auth.middleware)
# İstemciler farklı kökenden bağlanabilir (Mac uygulaması, evdeki sunucuya bağlanan telefon); erişimi eşleştirme jetonu korur
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


@app.middleware("http")
async def basliklar(request: Request, call_next):
    r = await call_next(request)
    if request.url.path.startswith("/app"):
        r.headers["Content-Security-Policy"] = CSP
        r.headers["Cache-Control"] = "no-cache"
    r.headers["X-Content-Type-Options"] = "nosniff"
    r.headers["Referrer-Policy"] = "no-referrer"
    return r


@app.exception_handler(ValueError)
async def deger_hatasi(request, e):
    return JSONResponse({"error": str(e)}, status_code=400)


@app.exception_handler(RuntimeError)
async def olmadi_hatasi(request, e):
    return JSONResponse({"error": str(e)}, status_code=502)


@app.exception_handler(KeyError)
async def yok_hatasi(request, e):
    log.info("bulunamadı: %r", e)
    return JSONResponse({"error": "Böyle bir kayıt yok"}, status_code=404)


if WEB.exists():
    app.mount("/app", StaticFiles(directory=WEB, html=True), name="app")


async def govde(request: Request) -> dict:
    try:
        d = await request.json()
    except ValueError:
        raise ValueError("Gövde JSON olmalı") from None
    if not isinstance(d, dict):
        raise ValueError("Gövde bir JSON nesnesi olmalı")
    return d


# ---------------- genel ----------------

@app.get("/")
def kok():
    return Response(status_code=307, headers={"Location": "/app/"})


@app.get("/health")
def health():
    return {"ok": True, "name": ayarlar.al("asistan_adi"), "version": __version__, "auth": bool(auth.TOKENS), "yerel": YEREL}


@app.get("/auth/check")
def auth_check():
    return {"ok": True}


@app.get("/acilis")
def acilis():
    """Arayüzün açılırken istediği her şey."""
    return {"surum": __version__, "yerel": YEREL, "ayarlar": ayarlar.hepsi(), "uyandirma_sozu": ayarlar.uyandirma_sozu(),
            "cihazlar": [ev.disari(c) for c in ev.liste], "sahneler": scenes.all_public(), "sesler": ses.liste(),
            "alkis_sahnesi": (scenes.clap_scene() or {}).get("id"), "uzak_adres": bolum("server").get("remote_url", "")}


@app.get("/ayarlar")
def ayarlar_al():
    return ayarlar.hepsi()


@app.put("/ayarlar")
async def ayarlar_yaz(request: Request):
    return ayarlar.yaz(await govde(request))


@app.get("/system")
def sistem():
    return {**system.stats(), "surum": __version__, "beyin": llm.durum()}


# ---------------- bilgisayarda ilk kurulum ----------------

if YEREL:
    @app.get("/kurulum")
    def kurulum_durum():
        return yerel.ozet()

    @app.post("/kurulum")
    async def kurulum_baslat(request: Request):
        s = await asyncio.to_thread(yerel.secimi_dogrula, await govde(request))
        try:
            yerel.KURULUM.baslat(s)
        except RuntimeError as e:
            return JSONResponse({"error": str(e)}, status_code=409)
        return {"ok": True}

    @app.get("/modeller")
    def modeller(grup: str = "", ara: str = ""):
        """Hugging Face'teki hazır modeller. grup: bilge | qwen | turkce; ara: serbest arama."""
        return topluluk.ara(grup, ara)

    @app.get("/modeller/{yazan}/{ad}")
    def model_ayrinti(yazan: str, ad: str):
        return topluluk.ayrinti(f"{yazan}/{ad}")

    @app.post("/kapat")
    def kapat():
        """Bilgisayarda Çırak'ı tamamen kapatır (Ayarlar › Hakkında, kurulum dosyasının güncellemesi)."""
        app.state.kapat()
        return {"ok": True}

    @app.post("/kurulum/dur")
    def kurulum_dur():
        yerel.KURULUM.dur = True
        return {"ok": True}


# ---------------- sohbet ----------------

class Soz(BaseModel):
    message: str


@app.post("/chat")
def chat(b: Soz):
    try:
        return {"reply": llm.sohbet(GECMIS, b.message[:4000])["reply"]}
    except requests.RequestException:
        return JSONResponse({"error": llm.ulasilamadi()}, status_code=503)


@app.post("/chat/stream")
def chat_stream(b: Soz):
    """Satır satır JSON: {"t":"delta","text"}… sonra {"t":"done",…} ya da {"t":"error","text"}"""
    def uret():
        try:
            for o in llm.sohbet_akisi(GECMIS, b.message[:4000]):
                yield json.dumps(o, ensure_ascii=False) + "\n"
        except requests.RequestException as e:
            log.warning("dil modeli: %s", e)
            yield json.dumps({"t": "error", "text": llm.ulasilamadi()}, ensure_ascii=False) + "\n"
        except Exception:
            log.exception("sohbet hatası")
            yield json.dumps({"t": "error", "text": "Beklenmedik bir hata oldu."}, ensure_ascii=False) + "\n"
    return StreamingResponse(uret(), media_type="application/x-ndjson")


@app.delete("/chat")
def chat_sifirla():
    GECMIS.clear()
    return {"ok": True}


# ---------------- ev ----------------

@app.get("/status")
def durum():
    d = ev.durum()
    return {"time": simdi().isoformat(), "cihazlar": [{**ev.disari(c), "acik": d.get(c["id"])} for c in ev.liste],
            "hatirlatmalar": store.pending_reminders()}


@app.get("/cihazlar")
def cihazlar():
    return [ev.disari(c) for c in ev.liste]


@app.post("/cihazlar")
async def cihaz_ekle(request: Request):
    return ev.ekle(await govde(request))


@app.put("/cihazlar/{cid}")
async def cihaz_degistir(cid: str, request: Request):
    return ev.degistir(cid, await govde(request))


@app.delete("/cihazlar/{cid}")
def cihaz_sil(cid: str):
    ev.sil(cid)
    return {"ok": True}


class Durum(BaseModel):
    acik: bool


@app.post("/cihazlar/{cid}/durum")
def cihaz_ayarla(cid: str, b: Durum):
    if not (c := ev.al(cid)):
        raise KeyError(cid)
    if hata := ev.ayarla([c], b.acik):
        return JSONResponse({"error": f"{c['ad']}: {hata[c['ad']]}"}, status_code=502)
    return {"acik": b.acik}


@app.get("/suruculer")
def suruculer():
    eklenti.etkin()  # eklentilerin getirdiği cihaz türleri de listeye girsin
    return [{"id": S.KIMLIK, "ad": S.AD, "aciklama": S.ACIKLAMA, "arama": S.ARAMA, "alanlar": [a.disari() for a in S.ALANLAR]}
            for S in devices.SURUCULER.values()]


@app.post("/suruculer/{sid}/ara")
async def cihaz_ara(sid: str, request: Request):
    S = devices.SURUCULER[sid]
    ayar = ev.ayar_denetle(S, (await govde(request)).get("ayar") or {}, eksik_olur=True)
    try:
        return await asyncio.to_thread(S.ara, ayar)
    except (ValueError, RuntimeError) as e:
        return JSONResponse({"error": str(e)}, status_code=400)
    except requests.RequestException:
        return JSONResponse({"error": "Bu adrese ulaşamadım. Adresi ve anahtarı kontrol et."}, status_code=502)


@app.delete("/reminders/{rid}")
def hatirlatma_sil(rid: int):
    store.delete_reminder(rid)
    return {"ok": True}


@app.get("/scenes")
def sahneler():
    return scenes.all_public()


@app.put("/scenes")
async def sahneler_yaz(request: Request):
    d = await request.json()
    if not isinstance(d, list) or not all(isinstance(x, dict) for x in d):
        raise ValueError("Sahne listesi bekleniyordu")
    scenes.save(d)
    scenes.muzik_topla()
    return scenes.all_public()


def _sahne(sid: str) -> dict:
    if not (sc := scenes.by_id(sid)):
        raise KeyError(sid)
    return sc


@app.post("/scene/{sid}/run")
def sahne_calistir(sid: str):
    """Cümle söylemeden, düğmeyle ya da alkışla."""
    sc = _sahne(sid)
    sonra = sc.get("cihaz_zamani") == "sozden_sonra"
    hatalar = {} if sonra else llm.sahne_cihazlari(sc)
    if sc.get("gecmisi_sil"):
        GECMIS.clear()
    return {"id": sid, "sozler": scenes.sozler(sc), "istemci": sc.get("istemci") or [], "muzik": bool(scenes.muzik(sid)),
            "cihaz_sonra": sonra, "hatalar": hatalar}


@app.put("/scene/{sid}/muzik")
async def sahne_muzigi_yaz(sid: str, ad: str, request: Request):
    _sahne(sid)
    hedef = scenes.muzik_yolu(sid, ad)
    gecici = await _dosya_al(request, hedef.with_name(hedef.name + ".gelen"), 30_000_000)
    scenes.muzik_koy(sid, gecici, hedef)
    return scenes.all_public()


@app.get("/scene/{sid}/muzik")
def sahne_muzigi(sid: str):
    if not (f := scenes.muzik(sid)):
        raise KeyError(sid)
    return FileResponse(f)


@app.delete("/scene/{sid}/muzik")
def sahne_muzigi_sil(sid: str):
    scenes.muzik_sil(sid)
    return scenes.all_public()


@app.post("/scene/{sid}/devices")
def sahne_cihazlari(sid: str):
    return {"hatalar": llm.sahne_cihazlari(_sahne(sid))}


# ---------------- eklentiler ----------------

@app.get("/eklentiler")
def eklentiler():
    return {"liste": eklenti.liste(), "klasor": str(eklenti.KENDI)}


@app.put("/eklentiler/{eid}")
async def eklenti_degistir(eid: str, request: Request):
    d = await govde(request)
    eklenti.degistir(eid, d.get("acik"), d.get("ayar"))
    return next(e for e in eklenti.liste() if e["id"] == eid)


# ---------------- hafıza ----------------

@app.get("/memory")
def hafiza():
    return {"profile": memory.profile_raw(), "facts": store.all_memories(), "chats": memory.recent_chats(60), "dir": str(memory.DIR)}


@app.put("/memory/profile")
async def hafiza_profil(request: Request):
    text = str((await govde(request)).get("text", ""))
    if len(text) > 20000:
        raise ValueError("Bu metin çok uzun")
    memory.save_profile(text)
    return {"ok": True, "used": len(memory.profile_for_prompt()), "max": memory.PROFILE_MAX}


@app.post("/memory/fact")
async def hafiza_ekle(request: Request):
    text = str((await govde(request)).get("text", "")).strip()
    if not text:
        raise ValueError("Boş bilgi eklenemez")
    return {"id": store.remember(text[:500])}


@app.delete("/memory/fact/{mid}")
def hafiza_sil(mid: int):
    store.forget(mid)
    return {"ok": True}


@app.delete("/memory/chats")
def konusmalari_sil():
    memory.forget_all_chats()
    GECMIS.clear()
    return {"ok": True}


@app.delete("/memory/chat/{cid}")
def konusma_sil(cid: int):
    memory.forget_chat(cid)
    return {"ok": True}


@app.get("/memory/search")
def hafiza_ara(q: str):
    return {"facts": store.recall(q, k=8), "chats": memory.search_chats(q, k=10, skip_recent_min=0)}


# ---------------- ses ----------------

async def _dosya_al(request: Request, hedef: Path, en_cok: int) -> Path:
    """Büyük gövdeyi belleğe doldurmadan diske yazar."""
    hedef.parent.mkdir(parents=True, exist_ok=True)
    n = 0
    try:
        with hedef.open("wb") as f:
            async for parca in request.stream():
                n += len(parca)
                if n > en_cok:
                    raise ValueError(f"Dosya çok büyük, en çok {en_cok // 1_000_000} MB olabilir")
                f.write(parca)
        if not n:
            raise ValueError("Dosya boş geldi")
        return hedef
    except BaseException:
        hedef.unlink(missing_ok=True)
        raise


_bekleyen_ses: dict = {}


@app.get("/sesler")
def sesler():
    return ses.ozet()


@app.post("/sesler/motor")
def ses_motoru():
    ses.motor_kur()
    return ses.ozet()


@app.post("/sesler/hazir/{hid}")
def hazir_ses(hid: str):
    ses.hazir_indir(hid)
    return ses.ozet()


@app.post("/sesler")
async def ses_basla(request: Request):
    """Ses ekleme iki adımdır: önce ad ve .onnx.json içeriği, sonra .onnx dosyası (PUT /sesler/<id>)."""
    d = await govde(request)
    ad, ayar = str(d.get("ad", "")), d.get("ayar")
    if not isinstance(ayar, dict):
        raise ValueError("Sesin .onnx.json dosyası eksik")
    kid, uyari = ses.kimlik_ver(ad), ses.ayar_denetle(ayar)
    _bekleyen_ses.clear()
    _bekleyen_ses[kid] = (ad, ayar)
    return {"id": kid, "uyari": uyari}


@app.put("/sesler/{kid}")
async def ses_yukle(kid: str, request: Request):
    ad, ayar = _bekleyen_ses[kid]
    gecici = await _dosya_al(request, ses.KLASOR / f"{kid}.gelen", ses.EN_BUYUK)
    try:
        return await asyncio.to_thread(ses.ekle, ad, ayar, gecici)
    finally:
        gecici.unlink(missing_ok=True)
        _bekleyen_ses.pop(kid, None)


@app.delete("/sesler/{kid}")
def ses_sil(kid: str):
    ses.sil(kid)
    return ses.ozet()


@app.get("/tts")
def tts(text: str, voice: str = "", hiz: float = 0):
    try:
        data = ses.uret(text, voice, min(1.6, max(0.6, hiz)) if hiz else 0)
    except Exception as e:
        log.warning("ses üretilemedi: %s", e)
        data = None
    if data is None:
        return Response(status_code=204)  # istemci kendi sesiyle okur
    return Response(data, media_type="audio/wav")


@app.post("/stt")
async def stt_ucu(request: Request):
    """Gövde: ham ses (wav, webm, m4a, ogg…)."""
    data = await request.body()
    if not data or len(data) > 20_000_000:
        raise HTTPException(400, "ses yok ya da çok uzun")
    try:
        return await asyncio.to_thread(stt.cevir, data)
    except Exception as e:
        log.warning("ses tanıma hatası: %s", e)
        return JSONResponse({"error": str(e) if isinstance(e, stt.Hazir_Degil) else "Ses tanıma şu an çalışmıyor."}, status_code=503)


@app.websocket("/ws/listen")
async def ws_dinle(ws: WebSocket):
    """Mikrofon akışı: ikili mesajlar 16 kHz mono int16 PCM; metin mesajları {"t": "listen" | "stop" | "cancel"}."""
    if not auth.ws_izinli(ws):
        await ws.close(code=4401)
        return
    await ws.accept()
    from .dinle import Dinleyici

    async def gonder(e):
        try:
            await ws.send_text(json.dumps(e, ensure_ascii=False))
        except Exception:
            pass

    d = Dinleyici(gonder, ws.query_params.get("wake", "1") != "0", asyncio.get_running_loop())
    await gonder({"t": "ready", "wake": d.uyandirma})
    try:
        while (m := await ws.receive()).get("type") != "websocket.disconnect":
            if m.get("bytes"):
                await asyncio.to_thread(d.besle, m["bytes"])
            elif m.get("text"):
                try:
                    is_ = json.loads(m["text"]).get("t")
                except (ValueError, AttributeError):
                    continue
                if is_ == "listen":
                    d.basla()
                elif is_ in ("stop", "cancel"):
                    d.bitir(gonder=is_ == "stop")
    except WebSocketDisconnect:
        pass


# ---------------- bildirimler ----------------

@app.get("/notifications")
def bildirimler(son: int = 0):
    """`son` numaralı bildirimden sonrakiler. Her istemci kendi yerini tutar, biri okuyunca ötekinden kaybolmaz."""
    return [b for b in BILDIRIM if b["id"] > son]


@app.get("/routines/morning")
def sabah_ozeti():
    return {"text": routines.morning_summary(simdi()), "night": routines.night_check()}
