"""SQLite: hatırlatıcılar, yapılanlar günlüğü ve kaydedilen bilgiler (FTS5 ile aranır)."""
import re
import sqlite3

from .config import VERI, _kok, bolum
from .dil import kucuk

DB = _kok(bolum("storage")["db_path"]) if bolum("storage").get("db_path") else VERI / "cirak.db"


def conn():
    DB.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    c.execute("""CREATE TABLE IF NOT EXISTS reminders(
        id INTEGER PRIMARY KEY, text TEXT NOT NULL, due_at TEXT NOT NULL,
        done INTEGER DEFAULT 0, created_at TEXT DEFAULT CURRENT_TIMESTAMP)""")
    c.execute("""CREATE TABLE IF NOT EXISTS log(
        id INTEGER PRIMARY KEY, kind TEXT NOT NULL, note TEXT,
        at TEXT DEFAULT CURRENT_TIMESTAMP)""")
    return c


def add_reminder(text: str, due_at: str) -> int:
    with conn() as c:
        return c.execute("INSERT INTO reminders(text, due_at) VALUES(?,?)", (text, due_at)).lastrowid


def pending_reminders() -> list[dict]:
    with conn() as c:
        return [dict(r) for r in c.execute("SELECT * FROM reminders WHERE done=0 ORDER BY due_at")]


def delete_reminder(rid: int):
    with conn() as c:
        c.execute("DELETE FROM reminders WHERE id=?", (rid,))


def pop_due(now_iso: str) -> list[dict]:
    with conn() as c:
        rows = [dict(r) for r in c.execute("SELECT * FROM reminders WHERE done=0 AND due_at<=?", (now_iso,))]
        c.executemany("UPDATE reminders SET done=1 WHERE id=?", [(r["id"],) for r in rows])
        return rows


def add_log(kind: str, note: str = "") -> int:
    with conn() as c:
        return c.execute("INSERT INTO log(kind, note) VALUES(?,?)", (kind, note)).lastrowid


def logs_between(bas_utc: str, son_utc: str) -> list[str]:
    with conn() as c:
        return [r["ne"] for r in c.execute("SELECT CASE WHEN kind = 'not' THEN note ELSE kind END AS ne FROM log WHERE at >= ? AND at < ? ORDER BY id", (bas_utc, son_utc))]


# ---------------- kaydedilen bilgiler ----------------

_STOP = {"ve", "ile", "bir", "bu", "şu", "o", "ne", "mi", "mı", "mu", "mü", "da", "de", "ki", "çok", "için", "ben",
         "sen", "benim", "bana", "beni", "çırak", "lütfen", "acaba", "nedir", "neydi", "kim", "nasıl", "hangi", "var", "yok"}


def _mem(c):
    c.execute("""CREATE TABLE IF NOT EXISTS memories(id INTEGER PRIMARY KEY, text TEXT NOT NULL,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP)""")
    c.execute("""CREATE VIRTUAL TABLE IF NOT EXISTS memories_fts USING fts5(text, content='memories', content_rowid='id',
        tokenize='unicode61 remove_diacritics 0')""")
    return c


def remember(text: str) -> int:
    with conn() as c:
        _mem(c)
        rid = c.execute("INSERT INTO memories(text) VALUES(?)", (text.strip(),)).lastrowid
        c.execute("INSERT INTO memories_fts(rowid, text) VALUES(?,?)", (rid, text.strip()))
        return rid


def recall(query: str, k: int = 3) -> list[str]:
    """Sorudaki anlamlı kelimelerin köklerine (ilk 4-5 harf, Türkçe ekler için) önek araması."""
    words = [w for w in re.findall(r"[\wçğıöşüÇĞİÖŞÜ]+", kucuk(query))
             if len(w) > 2 and w not in _STOP]
    if not words:
        return []
    q = " OR ".join(f'"{w[:5] if len(w) > 5 else w}"*' for w in words)
    with conn() as c:
        _mem(c)
        try:
            rows = c.execute("SELECT m.text FROM memories_fts f JOIN memories m ON m.id=f.rowid "
                             "WHERE memories_fts MATCH ? ORDER BY bm25(memories_fts) LIMIT ?", (q, k)).fetchall()
        except Exception:
            return []
    return [r[0] for r in rows]


def all_memories() -> list[dict]:
    with conn() as c:
        _mem(c)
        return [dict(r) for r in c.execute("SELECT * FROM memories ORDER BY id DESC LIMIT 200")]


def forget(mid: int):
    with conn() as c:
        _mem(c)
        row = c.execute("SELECT text FROM memories WHERE id=?", (mid,)).fetchone()
        if row:
            c.execute("INSERT INTO memories_fts(memories_fts, rowid, text) VALUES('delete', ?, ?)", (mid, row["text"]))
            c.execute("DELETE FROM memories WHERE id=?", (mid,))
