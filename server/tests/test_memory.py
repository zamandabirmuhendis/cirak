from fastapi.testclient import TestClient

from cirak import memory, store
from cirak.main import app

c = TestClient(app)


def test_profile_round_trip_and_prompt_trimming(tmp_path, monkeypatch):
    monkeypatch.setattr(memory, "DIR", tmp_path)
    monkeypatch.setattr(memory, "PROFILE", tmp_path / "profil.md")
    assert "# Ben" in c.get("/memory").json()["profile"]  # şablon
    c.put("/memory/profile", json={"text": memory.PROFILE_TEMPLATE.replace("- Adım:", "- Adım: Ahmet")})
    p = memory.profile_for_prompt()
    assert "Adım: Ahmet" in p and "Ne iş yapıyorum" not in p and "<!--" not in p and "# Hayatımdaki" not in p


def test_chats_are_logged_and_recalled(tmp_path, monkeypatch):
    monkeypatch.setattr(memory, "CHATS", tmp_path / "sohbetler")
    memory.log_exchange("Emre'nin doğum günü için hediye ne alayım?", "Kitap alabilirsiniz efendim.")
    files = list((tmp_path / "sohbetler").glob("*.md"))
    assert files and "Emre" in files[0].read_text(encoding="utf-8")
    hits = memory.search_chats("Emre'ye ne almıştık?", skip_recent_min=0)
    assert hits and "Kitap" in hits[0]["reply"]
    cid = memory.recent_chats(1)[0]["id"]
    memory.forget_chat(cid)
    assert "Emre" not in files[0].read_text(encoding="utf-8")


def test_facts_add_search_forget():
    fid = c.post("/memory/fact", json={"text": "Kedimin adı Pamuk."}).json()["id"]
    assert "Kedimin adı Pamuk." in memory.context_for("kedimin adı neydi")
    c.delete(f"/memory/fact/{fid}")
    assert "Pamuk" not in memory.context_for("kedimin adı neydi")


def test_context_budget_drops_old_turns_then_memories(monkeypatch):
    from cirak import llm
    monkeypatch.setattr(llm, "_token", lambda t: len(t) // 2)
    monkeypatch.setattr(llm, "CTX", 900)
    hist = [{"role": "user" if i % 2 == 0 else "assistant", "content": "x" * 400} for i in range(6)]
    user = {"role": "user", "content": "[Şu an: ...]\n[Önceki konuşmalarınız: " + "y" * 600 + "]\nmerhaba"}
    out = llm.sigdir([{"role": "system", "content": "s" * 600}] + hist + [user])
    assert out[0]["content"].startswith("s") and out[-1]["content"].endswith("merhaba")
    assert len(out) < 8 and "[Önceki" not in out[-1]["content"]


def test_forget_all_chats(tmp_path, monkeypatch):
    monkeypatch.setattr(memory, "CHATS", tmp_path / "sohbetler")
    memory.log_exchange("deneme sorusu", "deneme cevabı")
    assert c.delete("/memory/chats").json()["ok"]
    assert memory.recent_chats() == [] and not list((tmp_path / "sohbetler").glob("*.md"))
