import json

import pytest

from cirak import ayarlar, istem, memory


def test_yalniz_degisen_ayar_yazilir():
    ayarlar.yaz({"ad": "  Deniz ", "sabah": "07:45"})
    assert ayarlar.al("ad") == "Deniz"
    assert json.loads(ayarlar.YOL.read_text(encoding="utf-8")) == {"ad": "Deniz", "sabah": "07:45"}


@pytest.mark.parametrize("d", [{"asistan_adi": ""}, {"asistan_adi": "Al"}, {"sabah": "25:00"}, {"uslup": "kaba"}, {"ad": 'x"y'}, {"bilinmeyen": 1}])
def test_hatali_ayar_kabul_edilmez(d):
    with pytest.raises(ValueError):
        ayarlar.yaz(d)


def test_uyandirma_sozu_bossa_asistanin_adi():
    ayarlar.yaz({"asistan_adi": "Poyraz"})
    assert ayarlar.uyandirma_sozu() == "Poyraz"
    ayarlar.yaz({"uyandirma_sozu": "hey ev"})
    assert ayarlar.uyandirma_sozu() == "hey ev"


def test_istem_ayarlara_uyar():
    ayarlar.yaz({"ad": "Deniz", "asistan_adi": "Poyraz", "uslup": "resmi"})
    m, sema = istem.al()
    assert "Sen Poyraz" in m and "Deniz" in m and "siz diye" in m and '"Efendim" gibi hitap sözleri kullanma' in m
    assert "Salon ışığı/lamba (Salon)" in m
    assert {s["properties"]["arac"]["const"] for s in sema["anyOf"][1:]} == {
        "set_plug", "plug_status", "add_reminder", "list_reminders", "log_activity", "remember"}
    ayarlar.yaz({"hitap": "kaptan", "hafiza": False})
    m, sema = istem.al()
    assert '"kaptan"' in m and "remember" not in json.dumps(sema)


def test_kimse_uydurulmaz():
    m, _ = istem.al()
    assert "kimin yaptığını bilmiyorum" in m and "Bilge" not in m and "TÜBİTAK" not in m


def test_hafiza_kapaliysa_konusma_saklanmaz(istemci):
    ayarlar.yaz({"hafiza": False})
    once = len(memory.recent_chats(500))
    istemci.post("/chat", json={"message": "ışığı aç"})
    assert len(memory.recent_chats(500)) == once
