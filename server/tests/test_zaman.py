import json
from datetime import datetime

import pytest

from cirak import araclar, llm, store, zaman

AKSAM = datetime(2026, 12, 28, 20, 30)
SABAH = datetime(2026, 12, 28, 7, 15)
YILSONU = datetime(2026, 12, 31, 23, 10)  # perşembe


@pytest.mark.parametrize("cumle, zaman_, yazi", [
    ("yarın akşam 7'de faturayı hatırlat", {"gun": "yarın", "saat": "19:00"}, "faturayı"),
    ("yarın 9da beni uyar: fatura", {"gun": "yarın", "saat": "09:00"}, "fatura"),
    ("Yarın 9'da beni uyar: fatura", {"gun": "yarın", "saat": "09:00"}, "fatura"),
    ("yarın 3'te dişçiyi hatırlat", {"gun": "yarın", "saat": "15:00"}, "dişçiyi"),
    ("20 dakika sonra ocağa bak diye hatırlat", {"dakika_sonra": 20}, "ocağa bak"),
    ("yarım saat sonra çayı hatırlat", {"dakika_sonra": 30}, "çayı"),
    ("bir buçuk saat sonra beni uyar", {"dakika_sonra": 90}, "süre doldu"),
    ("yirmi beş dakika sonra fırını kapat diye uyar", {"dakika_sonra": 25}, "fırını kapat"),
    ("1 saat 20 dakika sonra haber ver", {"dakika_sonra": 80}, "süre doldu"),
    ("bana sabah 7:30'da ilacımı hatırlatır mısın?", {"gun": "bugün", "saat": "07:30"}, "ilacımı"),
    ("akşam sekiz buçukta maçı hatırlat", {"gun": "bugün", "saat": "20:30"}, "maçı"),
    ("öbür gün saat 14:00 toplantıyı hatırlat", {"gun": "öbür gün", "saat": "14:00"}, "toplantıyı"),
    ("bu akşam 21:00'de annemi aramamı hatırlat", {"gun": "bugün", "saat": "21:00"}, "annemi aramamı"),
    ("gece 11'de kapıyı kontrol et diye hatırlat", {"gun": "bugün", "saat": "23:00"}, "kapıyı kontrol et"),
])
def test_hatirlatma(cumle, zaman_, yazi):
    assert zaman.hatirlatma(cumle, SABAH) == {"text": yazi, "ne_zaman": zaman_}


def test_siradaki_saat():
    assert zaman.hatirlatma("9'da uyar: maç", SABAH)["ne_zaman"]["saat"] == "09:00"
    assert zaman.hatirlatma("9'da uyar: maç", AKSAM)["ne_zaman"]["saat"] == "21:00"
    assert zaman.hatirlatma("8'de uyar: ilaç", AKSAM)["ne_zaman"]["saat"] == "08:00"  # ikisi de geçti: yarın sabah


@pytest.mark.parametrize("cumle", [
    "sekize çeyrek kala hatırlat", "faturayı hatırlat", "bunu hatırlıyor musun?", "neyi hatırlatacaksın?",
    "her sabah 8'de ilacımı hatırlat", "20 dakika sonra ışığı aç", "3 Ocak'ta hatırlat", "saat kaç?", "bana bir masal anlat",
    "cumartesi annemi aramayı hatırlat", "cuma ya da cumartesi 5'te hatırlat", "her cuma 5'te çöpü hatırlat", "cuma günleri 5'te çöpü hatırlat",
    "gelecek cuma 5'te hatırlat", "haftaya 9'da hatırlat", "iki gün sonra 10'da hatırlat", "3 ocakta saat 10'da hatırlat", "ayın 15'inde saat 10'da hatırlat",
])
def test_modele_kalanlar(cumle):
    assert zaman.hatirlatma(cumle, SABAH) is None


@pytest.mark.parametrize("cumle, beklenen, yazi", [
    ("cumartesi on birde annemi aramayı hatırlat", "2027-01-02 11:00", "annemi aramayı"),
    ("Cumartesi günü saat 11:30'da annemi ara diye hatırlat", "2027-01-02 11:30", "annemi ara"),
    ("cumartesi on bir otuzda maçı hatırlat", "2027-01-02 11:30", "maçı"),
    ("pazartesi sabah 8'de çöpü hatırlat", "2027-01-04 08:00", "çöpü"),
    ("cuma akşamı yedide maçı hatırlat", "2027-01-01 19:00", "maçı"),
    ("cuma günü 5'te hatırlat", "2027-01-01 17:00", "süre doldu"),
    ("cuma gecesi 1'de kombiyi hatırlat", "2027-01-02 01:00", "kombiyi"),
    ("haftaya salı 10'da toplantıyı hatırlat", "2027-01-05 10:00", "toplantıyı"),
    ("haftaya cumartesi 10'da toplantıyı hatırlat", "2027-01-09 10:00", "toplantıyı"),
    ("önümüzdeki pazar 10'da kahvaltıyı hatırlat", "2027-01-03 10:00", "kahvaltıyı"),
    ("perşembe 23:30'da ilacı hatırlat", "2026-12-31 23:30", "ilacı"),
    ("perşembe 9'da dişçiyi hatırlat", "2027-01-07 09:00", "dişçiyi"),  # bugünün günü, saati geçti
    ("yarın 9'da pazara gitmeyi hatırlat", "2027-01-01 09:00", "pazara gitmeyi"),
    ("yarın değil öbür gün 10'da maçı hatırlat", "2027-01-02 10:00", "maçı"),
    ("yarın yirmi on beşte diziyi hatırlat", "2027-01-01 20:15", "diziyi"),
    ("persembe aksam 8'de uyar: ilac", "2027-01-07 20:00", "ilac"),  # Türkçe harfsiz yazılmış
])
def test_gun_adi(cumle, beklenen, yazi):
    a = zaman.hatirlatma(cumle, YILSONU)
    assert a["text"] == yazi and f"{zaman.vakit(a['ne_zaman'], YILSONU):%Y-%m-%d %H:%M}" == beklenen


def test_haftaya_haftanin_her_gununden():
    pzt, paz = datetime(2026, 12, 28, 12), datetime(2027, 1, 3, 12)
    fark = lambda gun, now: (zaman.vakit({"gun": gun, "saat": "10:00"}, now).date() - now.date()).days  # noqa: E731
    assert (fark("salı", pzt), fark("haftaya salı", pzt), fark("pazartesi", pzt), fark("haftaya pazartesi", pzt)) == (1, 8, 7, 7)
    assert (fark("pazartesi", paz), fark("haftaya pazartesi", paz), fark("haftaya pazar", paz)) == (1, 8, 7)


def test_cevap_ve_liste_gunu_yazar(istemci, monkeypatch):
    monkeypatch.setattr(llm, "simdi", lambda: YILSONU)
    for r in store.pending_reminders():
        store.delete_reminder(r["id"])
    sor = lambda s: istemci.post("/chat", json={"message": s}).json()["reply"]  # noqa: E731
    assert sor("cumartesi on birde annemi aramayı hatırlat") == "Tamam, annemi aramayı hatırlatacağım: 2 Ocak Cumartesi 11:00."
    assert [r["due_at"] for r in store.pending_reminders()] == ["2027-01-02T11:00"]
    assert sor("hatırlatmalarım neler?") == "1 hatırlatıcın var: 2 Ocak Cumartesi 11:00 annemi aramayı."
    store.delete_reminder(store.pending_reminders()[0]["id"])


@pytest.mark.parametrize("cumle, ne_zaman, uygun", [
    ("cumartesi on bir annemi ara diye hatırlat", {"gun": "yarın", "saat": "13:00"}, False),      # 31 Aralık'ta görülen hata
    ("cumartesi on bir annemi ara diye hatırlat", {"gun": "cumartesi", "saat": "13:00"}, False),
    ("cumartesi on bir annemi ara diye hatırlat", {"gun": "yarın", "saat": "11:00"}, False),
    ("cumartesi on bir annemi ara diye hatırlat", {"gun": "cumartesi", "saat": "11:00"}, True),
    ("cumartesi annemi aramayı hatırlat", {"gun": "öbür gün", "saat": "09:00"}, True),             # aynı gün
    ("haftaya cumartesi sekize çeyrek kala hatırlat", {"gun": "cumartesi", "saat": "07:45"}, False),
    ("yarın sekize çeyrek kala hatırlat", {"gun": "yarın", "saat": "07:45"}, True),
    ("yarın sekize çeyrek kala hatırlat", {"gun": "yarın", "saat": "08:15"}, False),
    ("yarın akşam dördü on geçe hatırlat", {"gun": "yarın", "saat": "16:10"}, True),
    ("yarın akşam sekize çeyrek kala hatırlat", {"gun": "yarın", "saat": "07:45"}, False),
    ("cumartesi sabahı annemi aramayı hatırlat", {"gun": "cumartesi", "saat": "13:00"}, False),
    ("3 ocakta saat 10'da hatırlat", {"gun": "pazar", "saat": "10:00"}, True),
    ("3 ocakta saat 10'da hatırlat", {"gun": "yarın", "saat": "10:00"}, False),
    ("iki gün sonra 10'da hatırlat", {"gun": "yarın", "saat": "10:00"}, False),
    ("haftaya bugün 10'da hatırlat", {"gun": "yarın", "saat": "10:00"}, False),
    ("beş dakikaya kadar çayı hatırlat", {"dakika_sonra": 5}, True),
    ("iki saate kadar aramayı hatırlat", {"dakika_sonra": 20}, False),
    ("birazdan çayı hatırlat", {"dakika_sonra": 10}, True),
    ("yarın sabah bir ekmek almamı hatırlat", {"gun": "yarın", "saat": "09:00"}, True),
    ("faturayı hatırlat", {"gun": "yarın", "saat": "09:00"}, True),
])
def test_modelin_zamani_denetlenir(cumle, ne_zaman, uygun):
    assert zaman.uyusuyor(cumle, zaman.vakit(ne_zaman, YILSONU), YILSONU) is uygun


def test_celisen_zaman_sorulur(istemci, model, monkeypatch):
    """Model günü uydurursa hatırlatma kurulmaz; kısa cevap yarım kalanı tamamlar."""
    monkeypatch.setattr(llm, "simdi", lambda: YILSONU)
    for r in store.pending_reminders():
        store.delete_reminder(r["id"])
    sor = lambda s: json.loads(istemci.post("/chat/stream", json={"message": s}).text.splitlines()[-1])  # noqa: E731
    yanlis = {"arac": "add_reminder", "argumanlar": {"text": "annemi arama", "ne_zaman": {"gun": "yarın", "saat": "13:00"}}}
    model.cevaplar = [yanlis]
    o = sor("cumartesi sekize çeyrek kala annemi aramayı hatırlat")
    assert o["reply"] == llm.ZAMAN_SOR["celiski"] and not o["arac"] and store.pending_reminders() == []
    assert sor("Çırak, yedi kırk beşte")["reply"] == "Tamam, 2 Ocak Cumartesi 07:45 için hatırlatacağım: annemi arama."  # gün ilk cümleden
    model.cevaplar = [yanlis, {"cevap": "Yarın hatırlatıyorum, saat 19:00'da."}]
    assert sor("3 Ocak'ta annemi aramayı hatırlat")["reply"] == llm.ZAMAN_SOR["zaman"]
    assert sor("sen seç")["reply"].endswith("Henüz kurmadım. Saat kaçta hatırlatayım?")  # kurmadan "kurdum" diyemez
    assert [r["due_at"] for r in store.pending_reminders()] == ["2027-01-02T07:45"]
    model.cevaplar = [yanlis]
    assert sor("ayın üçünde")["reply"] == llm.ZAMAN_SOR["zaman"]  # soru bir kez yazılır
    assert sor("pazar onda")["reply"] == "Tamam, 3 Ocak Pazar 10:00 için hatırlatacağım: annemi arama."  # soru hâlâ açık
    for r in store.pending_reminders():
        store.delete_reminder(r["id"])


@pytest.mark.parametrize("cumle, ne_zaman, soru", [
    ("yarın faturayı hatırlat", {"gun": "yarın", "saat": "12:10"}, "saat"),                 # 31 Aralık'ta görüldü: saati model uydurmuş
    ("cumartesi annemi aramayı hatırlat", {"gun": "cumartesi", "saat": "12:00"}, "saat"),
    ("cumartesi annemi aramayı hatırlat", {"gun": "yarın", "saat": "12:00"}, "saat"),       # günü biz biliyoruz, saat yeter
    ("yarın sabah ilacımı hatırlat", {"gun": "yarın", "saat": "09:00"}, "saat"),
    ("yarın sabah iki ekmek almamı hatırlat", {"gun": "yarın", "saat": "08:00"}, "saat"),
    ("faturayı hatırlat", {"gun": "bugün", "saat": "23:30"}, "zaman"),
    ("faturayı hatırlat", {"dakika_sonra": 10}, "zaman"),
    ("3 ocakta dişçiyi hatırlat", {"gun": "pazar", "saat": "09:00"}, "zaman"),
    ("yarın sekize çeyrek kala hatırlat", {"gun": "yarın", "saat": "08:15"}, "celiski"),
    ("yarın sekize çeyrek kala hatırlat", {"gun": "yarın", "saat": "07:45"}, ""),
    ("cumartesi on bir annemi ara diye hatırlat", {"gun": "cumartesi", "saat": "11:00"}, ""),
    ("birazdan çayı hatırlat", {"dakika_sonra": 10}, ""),
    ("yarın öğlen ilacımı hatırlat", {"gun": "yarın", "saat": "12:32"}, "saat"),
    ("iki gün sonra faturayı hatırlat", {"dakika_sonra": 2880}, ""),
    ("iki gün sonra faturayı hatırlat", {"gun": "cumartesi", "saat": "09:00"}, "zaman"),
    ("beş dakikaya kadar çayı hatırlat", {"dakika_sonra": 5}, ""),
    ("Iki bucuk saat sonra cayi hatirlat", {"dakika_sonra": 150}, ""),
])
def test_uydurma_saat_kurulmaz(cumle, ne_zaman, soru):
    assert zaman.soru(cumle, zaman.vakit(ne_zaman, YILSONU), YILSONU) == soru


def test_saat_yoksa_sorulur(istemci, model, monkeypatch):
    monkeypatch.setattr(llm, "simdi", lambda: YILSONU)
    for r in store.pending_reminders():
        store.delete_reminder(r["id"])
    sor = lambda s: istemci.post("/chat", json={"message": s}).json()["reply"]  # noqa: E731
    uydur = lambda ne: {"arac": "add_reminder", "argumanlar": {"text": ne, "ne_zaman": {"gun": "yarın", "saat": "12:10"}}}  # noqa: E731
    model.cevaplar = [uydur("fatura"), uydur("toplantı")]
    assert sor("cumartesi faturayı hatırlat") == "Saat kaçta hatırlatayım?" and store.pending_reminders() == []
    assert sor("dokuz") == "Tamam, 2 Ocak Cumartesi 09:00 için hatırlatacağım: fatura."
    assert sor("toplantıyı hatırlat") == "Ne zaman hatırlatayım? Mesela: yarın dokuzda."
    assert sor("pazartesi günü") == "Saat kaçta hatırlatayım?"
    assert sor("akşam sekiz buçuk gibi") == "Tamam, 4 Ocak Pazartesi 20:30 için hatırlatacağım: toplantı."
    assert model.cevaplar == []  # kısa cevaplar modele gitmedi
    model.cevaplar = [uydur("fatura"), uydur("fatura"), {"cevap": "Hava güzel."}]
    assert sor("yarın faturayı hatırlat") == "Saat kaçta hatırlatayım?"
    assert sor("neyse, dışarısı nasıl") == "Hava güzel."  # konu değişti: soru yinelenmez, hatırlatma kurulmaz
    assert len(store.pending_reminders()) == 2
    for r in store.pending_reminders():
        store.delete_reminder(r["id"])


def test_kisa_cevap():
    t = lambda ilk, c: zaman.tamamla(ilk, c, YILSONU)  # noqa: E731
    assert t("faturayı hatırlat", "cumartesi on birde olsun") == {"gun": "cumartesi", "saat": "11:00"}
    assert t("cumartesi akşamı yediye çeyrek kala hatırlat", "yedi buçukta") == {"gun": "cumartesi", "saat": "19:30"}
    assert t("3 Ocak'ta faturayı hatırlat", "on birde") is None  # gün hâlâ belirsiz
    assert t("cumartesi faturayı hatırlat", "20 dakika sonra") == {"dakika_sonra": 20}
    assert t("faturayı hatırlat", "yarın 9'da maç var mı") is None
    assert t("yarın sabah ilacımı hatırlat", "9") == {"gun": "yarın", "saat": "09:00"}
    assert t("yarın akşam maçı hatırlat", "sekiz otuz") == {"gun": "yarın", "saat": "20:30"}
    assert t("cumartesi faturayı hatırlat", "yarın on") == {"gun": "yarın", "saat": "10:00"}  # yeni söylenen gün geçerli


def test_model_gun_adini_secebilir():
    gunler = next(a for a in araclar.CEKIRDEK if a.ad == "add_reminder").sema["properties"]["ne_zaman"]["anyOf"][1]["properties"]["gun"]["enum"]
    assert gunler[:3] == ["bugün", "yarın", "öbür gün"] and "cumartesi" in gunler and len(gunler) == 10


def test_modelsiz_sohbette(istemci):
    r = istemci.post("/chat", json={"message": "yarın 9'da beni uyar: fatura"}).json()["reply"]
    assert "yarın 09:00" in r and "fatura" in r
    liste = istemci.post("/chat", json={"message": "hatırlatmalarım neler?"}).json()["reply"]
    assert "hatırlatıcın var" in liste and "yarın 09:00 fatura" in liste


def test_hatirlatma_sozu():
    from cirak.araclar import _hatirlatma_sozu as s
    assert s("faturayı", "yarın 09:00") == "Tamam, faturayı hatırlatacağım: yarın 09:00."
    assert s("annemi aramamı", "bugün 21:00") == "Tamam, annemi aramamı hatırlatacağım: bugün 21:00."
    assert s("toplantı", "yarın 09:00") == "Tamam, yarın 09:00 için hatırlatacağım: toplantı."
    assert s("faturayı ödeyeceğim", "yarın 09:00") == "Tamam, yarın 09:00 için hatırlatacağım: faturayı ödeyeceğim."


def test_hatirlatma_basligi():
    from cirak.araclar import _baslik
    for soz, bas in (("fatura ödemesini", "fatura ödemesi"), ("video yüklemesini", "video yüklemesi"), ("faturayı", "faturayı"),
                     ("köyü", "köyü"), ("basını", "basını"), ("ocağa bak", "ocağa bak")):
        assert _baslik(soz) == bas
