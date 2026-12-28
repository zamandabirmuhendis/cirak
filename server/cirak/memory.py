"""Kalıcı hafıza. Hepsi bu bilgisayarda (ya da sunucuda), düz dosya ve SQLite olarak durur; hiçbir şey dışarı gitmez.

  <veri>/hafiza/profil.md               Kullanıcıyı anlatan metin; her konuşmada modele verilir. Hafıza ekranından düzenlenir.
  <veri>/hafiza/sohbetler/YYYY-AA-GG.md Konuşmaların günlük kaydı (insan okuyabilir, yedeklenebilir).
  SQLite: memories (+FTS)               "Aklında olsun" ile kaydedilen tek tek bilgiler (store.py).
  SQLite: convos (+FTS)                 Konuşma kayıtlarının aranabilir kopyası.

Ayarlar'da "Konuşmaları hatırla" kapatılırsa yeni konuşma saklanmaz ve eskiler cevaplara karışmaz.
"""
import logging
import re
import threading
from datetime import datetime
from pathlib import Path

from . import ayarlar, store
from .araclar import simdi as _now
from .config import VERI, bolum
from .dil import kucuk

log = logging.getLogger("cirak.memory")
mcfg = bolum("memory")
DIR = Path(mcfg["dir"]).expanduser() if mcfg.get("dir") else VERI / "hafiza"
PROFILE = DIR / "profil.md"
CHATS = DIR / "sohbetler"
PROFILE_MAX = 1800  # karakter; modelin bağlamı küçük
_lock = threading.Lock()

PROFILE_TEMPLATE = """# Ben
<!-- Asistanın bu metni her konuşmada okur. Kısa yaz; ekledikçe seni daha iyi tanır. -->
- Adım:
- Ne iş yapıyorum:
- Nerede yaşıyorum:

# Hayatımdaki insanlar
-

# Sevdiklerim, alışkanlıklarım
-

# Şu an üzerinde çalıştıklarım
-
"""


# ---------------- profil ----------------

def profile_raw() -> str:
    return PROFILE.read_text(encoding="utf-8") if PROFILE.exists() else PROFILE_TEMPLATE


def save_profile(text: str):
    DIR.mkdir(parents=True, exist_ok=True)
    PROFILE.write_text(text.strip() + "\n", encoding="utf-8")


def profile_for_prompt() -> str:
    """Yorumlar, boş maddeler ve başlıksız boşluklar atılmış, kısaltılmış profil."""
    if not PROFILE.exists():
        return ""
    lines = []
    for ln in re.sub(r"<!--.*?-->", "", PROFILE.read_text(encoding="utf-8"), flags=re.S).splitlines():
        s = ln.strip()
        if not s or re.fullmatch(r"[-*]\s*([^:]*:)?\s*", s):  # boş madde ya da doldurulmamış "- Adım:"
            continue
        lines.append(s)
    # içi boş başlıkları at
    out = [ln for i, ln in enumerate(lines) if not (ln.startswith("#") and (i + 1 == len(lines) or lines[i + 1].startswith("#")))]
    return "\n".join(out)[:PROFILE_MAX]


def profile_mtime() -> float:
    return PROFILE.stat().st_mtime if PROFILE.exists() else 0.0


# ---------------- konuşma kaydı ----------------

def _convos(c):
    c.execute("""CREATE TABLE IF NOT EXISTS convos(id INTEGER PRIMARY KEY, ts TEXT NOT NULL, user TEXT NOT NULL,
        reply TEXT NOT NULL)""")
    c.execute("""CREATE VIRTUAL TABLE IF NOT EXISTS convos_fts USING fts5(user, reply, content='convos',
        content_rowid='id', tokenize='unicode61 remove_diacritics 0')""")
    return c


def log_exchange(user: str, reply: str):
    user, reply = " ".join(user.split()), " ".join(reply.split())  # her konuşma tek bloktur, silerken bulunabilsin
    if not user or not reply:
        return
    now = _now()
    try:
        with _lock:
            CHATS.mkdir(parents=True, exist_ok=True)
            f = CHATS / f"{now:%Y-%m-%d}.md"
            new = not f.exists()
            with f.open("a", encoding="utf-8") as fh:
                if new:
                    fh.write(f"# {now:%d.%m.%Y} konuşmaları\n\n")
                fh.write(f"**{now:%H:%M} Sen:** {user}\n**{ayarlar.al('asistan_adi')}:** {reply}\n\n")
            with store.conn() as c:
                _convos(c)
                rid = c.execute("INSERT INTO convos(ts, user, reply) VALUES(?,?,?)",
                                (now.isoformat(timespec="minutes"), user, reply)).lastrowid
                c.execute("INSERT INTO convos_fts(rowid, user, reply) VALUES(?,?,?)", (rid, user, reply))
    except Exception as e:  # hafıza yazılamazsa sohbet yine de sürsün
        log.warning("konuşma kaydedilemedi: %s", e)


def _query(text: str) -> str | None:
    words = [w for w in re.findall(r"[\wçğıöşüÇĞİÖŞÜ]+", kucuk(text))
             if len(w) > 2 and w not in store._STOP]
    if not words:
        return None
    return " OR ".join(f'"{w[:5] if len(w) > 5 else w}"*' for w in words)


def search_chats(text: str, k: int = 2, skip_recent_min: int = 10) -> list[dict]:
    q = _query(text)
    if not q:
        return []
    cutoff = _now().timestamp() - skip_recent_min * 60  # az önceki konuşmalar zaten sohbet geçmişinde
    with store.conn() as c:
        _convos(c)
        try:
            rows = c.execute("SELECT v.ts, v.user, v.reply FROM convos_fts f JOIN convos v ON v.id=f.rowid "
                             "WHERE convos_fts MATCH ? ORDER BY bm25(convos_fts) LIMIT ?", (q, k + 6)).fetchall()
        except Exception:
            return []
    out = []
    for r in rows:
        try:
            if datetime.fromisoformat(r["ts"]).timestamp() > cutoff:
                continue
        except ValueError:
            pass
        out.append(dict(r))
        if len(out) >= k:
            break
    return out


def recent_chats(limit: int = 30) -> list[dict]:
    with store.conn() as c:
        _convos(c)
        return [dict(r) for r in c.execute("SELECT * FROM convos ORDER BY id DESC LIMIT ?", (limit,))]


def forget_chat(cid: int):
    with store.conn() as c:
        _convos(c)
        row = c.execute("SELECT ts, user, reply FROM convos WHERE id=?", (cid,)).fetchone()
        if row:
            _drop_from_file(row["ts"], row["user"])
            c.execute("INSERT INTO convos_fts(convos_fts, rowid, user, reply) VALUES('delete', ?, ?, ?)",
                      (cid, row["user"], row["reply"]))
            c.execute("DELETE FROM convos WHERE id=?", (cid,))


def _drop_from_file(ts: str, user: str):
    """Günlük dosyadan o konuşmanın bloğunu da çıkar (silinen her yerden silinsin)."""
    f = CHATS / f"{ts[:10]}.md"
    if not f.exists():
        return
    with _lock:
        head, _, body = f.read_text(encoding="utf-8").partition("\n\n")
        blocks = [b for b in body.split("\n\n") if b.strip()]
        tag = f"**{ts[11:16]} Sen:** {user}"
        kept = [b for b in blocks if not b.startswith(tag)]
        f.write_text(head + "\n\n" + "".join(b + "\n\n" for b in kept), encoding="utf-8")


def forget_all_chats():
    """Tüm konuşma kayıtlarını (tablo ve günlük dosyalar) siler. Profil ve 'bunu hatırla' bilgileri kalır."""
    with _lock:
        with store.conn() as c:
            _convos(c)
            c.execute("DELETE FROM convos")
            c.execute("INSERT INTO convos_fts(convos_fts) VALUES('rebuild')")
        for f in CHATS.glob("*.md") if CHATS.exists() else []:
            f.unlink()


# ---------------- soruya göre hatırlama ----------------

def _day(ts: str) -> str:
    try:
        d = datetime.fromisoformat(ts)
    except ValueError:
        return ts
    days = (_now().date() - d.date()).days
    return "bugün" if days == 0 else "dün" if days == 1 else f"{days} gün önce" if days < 7 else f"{d:%d.%m.%Y}"


def context_for(user_msg: str) -> str:
    """Kullanıcı mesajının başına eklenecek hatıra satırları (yoksa boş)."""
    parts = []
    facts = store.recall(user_msg, k=4)
    if facts:
        parts.append("[Bildiklerin: " + " | ".join(facts) + "]")
    chats = search_chats(user_msg, k=int(mcfg.get("recall_chats", 2)))
    if chats:
        parts.append("[Önceki konuşmalarınız: " + " | ".join(
            f"{_day(c['ts'])} kullanıcı: {c['user'][:160]} → sen: {c['reply'][:200]}" for c in chats) + "]")
    return "\n".join(parts)
