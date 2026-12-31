"""Erişim denetimi.

Sunucu kurulumunda config.yaml > server.tokens listesindeki jetonlardan biri gerekir (jeton üretmek: python -m cirak.pair).
Liste boşsa jeton sorulmaz; o hâliyle yalnız güvendiğin ev ağında kullan (web sitelerinden gelen istek yine reddedilir).
Bilgisayar kurulumunda yalnız o bilgisayardaki arayüz kabul edilir.
"""
import hmac
import ipaddress
import os
from urllib.parse import urlsplit

from fastapi import Request, WebSocket
from fastapi.responses import JSONResponse

from .config import YEREL, bolum

TOKENS = [str(t) for t in bolum("server").get("tokens") or [] if t]
OPEN_PATHS = ("/health", "/app/")


def token_of(request: Request) -> str:
    h = request.headers.get("authorization", "")
    if h.lower().startswith("bearer "):
        return h[7:].strip()
    return request.query_params.get("token", "")


def valid(tok: str) -> bool:
    return any(hmac.compare_digest(tok.encode(), t.encode()) for t in TOKENS)  # bayt: Türkçe harfli yanlış jeton hata vermesin


# İnternetten gelen istek işaretleri (Tailscale Funnel, Cloudflare Tunnel). Jeton tanımlı değilse bunlar reddedilir:
# eşleştirme kapalı bir Çırak asla internete açık kalmaz.
PUBLIC_HEADERS = ("tailscale-funnel-request", "cf-connecting-ip")


def from_internet(request: Request) -> bool:
    return any(h in request.headers for h in PUBLIC_HEADERS)


# Bilgisayarda jeton yoktur; bunun yerine yalnız bu bilgisayardaki arayüz kabul edilir. Yoksa açık bir web sitesi
# tarayıcı üzerinden 127.0.0.1'e istek atıp hafızayı okuyabilir ya da ışıkları değiştirebilirdi.
_EV = {"127.0.0.1", "localhost"}


def yerel_izinli(headers) -> bool:
    try:
        host = urlsplit("//" + headers.get("host", "")).hostname
        koken = headers.get("origin")
        if host not in _EV:
            return False
        if koken is None:
            return headers.get("sec-fetch-site", "none") in ("none", "same-origin")
        u = urlsplit(koken)
        izinli = {int(os.environ.get("CIRAK_PORT", "8100")), 47800}  # 47800: Mac uygulamasının arayüzü
        return u.scheme == "http" and u.hostname in _EV and u.port in izinli
    except ValueError:
        return False


# Jetonsuz ev sunucusu: ev ağındaki birinin açtığı herhangi bir web sitesi tarayıcı üzerinden buraya istek atabilir. Bu yüzden
# istek ya sunucunun kendi arayüzünden ya da aynı bilgisayardaki Çırak uygulamasından gelmeli. Jeton varsa gerek kalmaz.
def ev_izinli(headers) -> bool:
    try:
        host = urlsplit("//" + headers.get("host", "")).hostname or ""
        if "." in host and not host.endswith((".local", ".lan", ".home", ".home.arpa", ".ts.net")):
            ipaddress.ip_address(host)  # başka bir ad sahibinin eline geçip bu ağa yönlendirilebilir (DNS rebinding): ValueError
        koken = headers.get("origin")
        if koken is None:
            return bool(host) and headers.get("sec-fetch-site", "none") in ("none", "same-origin")
        u = urlsplit(koken)
        return u.netloc == headers["host"] or (u.scheme == "http" and u.hostname in _EV and u.port in (8100, 47800))
    except ValueError:
        return False


def ws_izinli(ws: WebSocket) -> bool:
    if YEREL and not yerel_izinli(ws.headers):
        return False
    if TOKENS:
        return valid(ws.query_params.get("token", ""))
    return (YEREL or ev_izinli(ws.headers)) and not any(h in ws.headers for h in PUBLIC_HEADERS)


async def middleware(request: Request, call_next):
    p = request.url.path
    if YEREL and not yerel_izinli(request.headers):
        # arayüzün açılış sayfasına başka siteden bağlantıyla gelinebilir; veri içermez
        if not (request.method == "GET" and request.headers.get("host", "").split(":")[0] in _EV and (p == "/" or p.startswith("/app/"))):
            return JSONResponse({"error": "bu adresten erişim kapalı"}, status_code=403)
    if not TOKENS and from_internet(request):
        return JSONResponse({"error": "internetten erişim için önce eşleştirme açılmalı (python -m cirak.pair)"}, status_code=403)
    if not TOKENS and not YEREL and not ev_izinli(request.headers) and not (request.method == "GET" and (p == "/" or p.startswith("/app/"))):
        return JSONResponse({"error": "bu adresten erişim kapalı; eşleştirme açılırsa bağlanabilir (python -m cirak.pair)"}, status_code=403)
    if not TOKENS or request.method == "OPTIONS" or p == "/" or p == "/app" or p.startswith(OPEN_PATHS):
        return await call_next(request)
    if not valid(token_of(request)):
        return JSONResponse({"error": "eşleştirme gerekli"}, status_code=401)
    return await call_next(request)
