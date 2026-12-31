"""Hatırlama ve not alma modele bağlı kalmasın; model yapmadığını yaptım diyemesin."""
import pytest

from cirak import fastpath, kayit, store
from cirak.devices import ev


@pytest.mark.parametrize("cumle, sonuc", [
    ("Bunu hatırla: kedimin adı Pamuk", ("remember", {"bilgi": "Kedimin adı Pamuk."})),
    ("unutma, Wi-Fi şifresi buzdolabının üstünde yazıyor", ("remember", {"bilgi": "Wi-Fi şifresi buzdolabının üstünde yazıyor."})),
    ("aklında olsun arabamın plakası 34 ABC 12", ("remember", {"bilgi": "Arabamın plakası 34 ABC 12."})),
    ("İlk okulum Atatürk İlkokulu, bunu unutma", ("remember", {"bilgi": "İlk okulum Atatürk İlkokulu."})),
    ("2 litre su içtim, kaydet", ("log_activity", {"kind": "not", "note": "2 litre su içtim"})),
    ("kitap okudum not al", ("log_activity", {"kind": "not", "note": "kitap okudum"})),
    ("Not al: lehim teli bitti.", ("log_activity", {"kind": "not", "note": "lehim teli bitti"})),
    ("beni unutma", None), ("çöpü dışarı çıkarmayı unutma", None), ("unutma, yarın toplantım var benim", None), ("not al", None),
    ("kedimin adını hatırlıyor musun?", None), ("yarın dokuzda faturayı hatırlat", None), ("kaydettiğin notlar neler", None)])
def test_coz(cumle, sonuc):
    assert kayit.coz(cumle) == sonuc


def test_hatirla_gercekten_kaydeder(istemci):
    assert istemci.post("/chat", json={"message": "bunu hatırla: kedimin adı Pamuk"}).json()["reply"] == "Tamam, aklımda tutacağım."
    kayitli = [x for x in istemci.get("/memory").json()["facts"] if "Pamuk" in x["text"]]
    assert kayitli
    for x in kayitli:
        store.forget(x["id"])
    assert istemci.post("/chat", json={"message": "not al: lehim teli bitti"}).json()["reply"] == "Not aldım: lehim teli bitti."
    assert store.logs_between("2000-01-01", "2100-01-01")[-1] == "lehim teli bitti"


def test_hafiza_kapaliysa_kural_karismaz(istemci):
    istemci.put("/ayarlar", json={"hafiza": False})
    n = len(store.all_memories())
    istemci.post("/chat", json={"message": "bunu hatırla: kedimin adı Duman"})
    assert len(store.all_memories()) == n


def test_model_yapmadigini_yaptim_diyemez(istemci, model):
    model.cevaplar = [{"cevap": "Arabanın rengini kaydettim."}, {"cevap": "Seni nasıl unutayım, aklımdasın."}, {"cevap": "Güzel bir gün, aklımda bir fikir var."}]
    r = istemci.post("/chat", json={"message": "arabam mavi ya, onu bir yere kaydetsen iyi olur"}).json()["reply"]
    assert r.startswith("Arabanın rengini kaydettim. Dur, bunu aslında yapmadım.")
    assert "yapmadım" not in istemci.post("/chat", json={"message": "sakın beni unutma"}).json()["reply"]
    assert "yapmadım" not in istemci.post("/chat", json={"message": "bugün ne yapsak"}).json()["reply"]


def test_hal_bildiren_soz_komutu_bozmaz():
    assert fastpath.esle("uyuyorum, her şeyi kapatır mısın")[1] == {"liste": ev.liste, "on": False}
    assert [c["ad"] for c in fastpath.esle("çok yoruldum, salon ışığını kapat")[1]["liste"]] == ["Salon ışığı"]
    assert fastpath.esle("kettle'ı, salon ışığını kapat") is None  # tanımadığı cihaz varsa karışmaz


@pytest.mark.parametrize("soz,cevap,yalan", [
    ("Çırak, burası çok karanlık oldu.", "Işıklar açıldı.", True), ("burası çok karanlık oldu", "Işıkları açtım, artık aydınlık.", True),
    ("Çırak, ekran gözümü yoruyor.", "Ekran parlaklığını %50'ye düşürdüm. Gözlerin rahat etsin.", True), ("hava bunaltıcı", "Vantilatörü çalıştırdım.", True),
    ("ekran gözümü yoruyor", "Monitörü kapatayım mı?", False), ("burası çok karanlık oldu", "Işığı açmamı ister misin?", False),
    ("az önce ne yaptın?", "Az önce ışığı açtım.", False), ("bana kısa bir hikâye anlat", "Bir gece ışıklar açıldı ve kedi uyandı.", False),
    ("bugün çok yoruldum", "Geçmiş olsun, biraz dinlen.", False)])
def test_model_yapmadigi_isi_anlatirsa_yakalanir(soz, cevap, yalan):
    assert kayit.bos_is(soz, cevap, ["Vantilatör"]) is yalan


def test_yapilmayan_is_soylenir(istemci, model):
    model.cevaplar.append({"cevap": "Işıkları açtım, artık aydınlık."})
    r = istemci.post("/chat", json={"message": "burası çok karanlık oldu"}).json()["reply"]
    assert r.startswith("Işıkları açtım") and "aslında yapmadım" in r

