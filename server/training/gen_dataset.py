"""Çırak'ın ince ayar verisini üretir:  python -m training.gen_dataset [--sohbet 300] [--ev 40] [--tohum 7]

Çıktı: training/data/cirak_train.jsonl ve cirak_val.jsonl. Her satır {"messages": [sistem, kullanıcı, asistan]} biçimindedir;
sistem metni uygulamanın o anki isteminin aynısıdır (cirak/istem.py), böylece model gerçekte ne görecekse onu görerek öğrenir.

- Cihazlar, adlar, konuşma tarzı ve model künyesi "ev"den eve değişir. Model tek bir evi ezberlemez, istemdeki listeyi okumayı öğrenir.
- Araç örnekleri kalıplardan üretilir; doğru cevabı baştan bellidir.
- Sohbet cevaplarını o an açık olan dil modeli yazar (--sohbet 0 ile kapanır). Kimlik, saat ve hatıra cevapları hesaplanır.
- eval/cases.yaml'deki cümleler eğitime girmez; test seti temiz kalır.
"""
import argparse
import json
import os
import random
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

import yaml

os.environ["CIRAK_VERI_KLASORU"] = tempfile.mkdtemp(prefix="cirak-veri-")  # cirak yüklenmeden önce ayarlanmalı

from cirak import araclar, ayarlar, dil, istem, llm  # noqa: E402
from cirak.config import CONFIG  # noqa: E402
from cirak.devices import ev  # noqa: E402

HERE = Path(__file__).parent
R = random.Random()

# ---------------- sözlük ----------------
ONCE = ["", "", "", "{a} ", "{a}, ", "lütfen ", "hey {a} ", "şey, ", "bi ", "acil "]
SONRA = ["", "", "", " lütfen", " hadi", " be", " rica etsem", " şimdi", "!", "."]

# ad, başka adları, tür, "neyi" hâli
CIHAZLAR = [
    ("Işık", ["lamba"], "isik", "ışığı"), ("Salon lambası", ["salon ışığı"], "isik", "salon lambasını"),
    ("Mutfak ışığı", [], "isik", "mutfak ışığını"), ("Balkon ışığı", [], "isik", "balkon ışığını"),
    ("Gece lambası", ["abajur"], "isik", "gece lambasını"), ("Masa lambası", [], "isik", "masa lambasını"),
    ("Vantilatör", ["pervane"], "fan", "vantilatörü"), ("Monitör", ["ekran"], "ekran", "monitörü"),
    ("Televizyon", ["tv"], "ekran", "televizyonu"), ("Kahve makinesi", [], "diger", "kahve makinesini"),
    ("Isıtıcı", ["soba"], "diger", "ısıtıcıyı"), ("Klima", [], "fan", "klimayı"), ("Bilgisayar", [], "diger", "bilgisayarı"),
    ("Şarj aleti", [], "priz", "şarj aletini"), ("Akvaryum", [], "diger", "akvaryumu"), ("Müzik seti", ["hoparlör"], "diger", "müzik setini"),
    ("Lehim istasyonu", ["havya"], "priz", "lehim istasyonunu"), ("Yazıcı", ["3D yazıcı"], "priz", "yazıcıyı"),
    ("Modem", [], "priz", "modemi"), ("Priz 2", ["ikinci priz"], "priz", "ikinci prizi"), ("Priz 3", ["üçüncü priz"], "priz", "üçüncü prizi"),
]
ODALAR = ["", "", "Salon", "Mutfak", "Yatak odası", "Çalışma odası"]
HEPSI = ["her şeyi", "hepsini", "tüm cihazları", "bütün cihazları", "evdeki her şeyi", "ne varsa hepsini", "tümünü"]
AC = ["aç", "açar mısın", "açsana", "açıver", "açabilir misin", "çalıştır", "aç bakalım"]
KAPAT = ["kapat", "kapatır mısın", "kapatsana", "kapatıver", "kapatabilir misin", "kapat artık"]
YAK, SONDUR = ["yak", "yakar mısın", "yaksana"], ["söndür", "söndürür müsün", "söndürsene"]
AC_DOLAYLI = ["{d} açılsın", "{d} açık olsun"]
KAPAT_DOLAYLI = ["{d} kapansın", "{d} kapalı kalsın"]
DURUM = ["{d} açık mı", "{d} kapalı mı", "{d} açık mı kaldı", "{d} çalışıyor mu"]
DURUM_GENEL = ["hangi cihazlar açık", "neler açık şu an", "evde açık bir şey var mı", "cihazların durumu nedir", "her şey kapalı mı",
               "açık kalan bir şey var mı", "bir şey açık unuttum mu"]
GOREV = ["ilacımı al", "annemi ara", "çöpü çıkar", "faturayı öde", "toplantıya katıl", "çamaşırları as",
         "bulaşık makinesini boşalt", "kediyi besle", "bitkileri sula", "Ahmet'e mesaj at", "spora git",
         "kargoyu al", "su iç", "kitap oku", "dişçiyi ara", "e-postalara bak", "fırını kapat", "kombiyi aç",
         "markete git", "ödevi teslim et", "arabayı yıka", "vitaminimi al", "babamı ara", "doğum gününü kutla"]
SAATLER = [("sabah 7'de", "07:00"), ("sabah 8'de", "08:00"), ("sabah 9'da", "09:00"), ("9'da", "09:00"),
         ("öğlen 12'de", "12:00"), ("öğleden sonra 3'te", "15:00"), ("akşam 6'da", "18:00"),
         ("akşam 7'de", "19:00"), ("akşam 8'de", "20:00"), ("akşam 9'da", "21:00"), ("gece 11'de", "23:00"),
         ("10:30'da", "10:30"), ("14:15'te", "14:15"), ("17:45'te", "17:45"), ("21:00'de", "21:00"),
         ("saat 13:00'te", "13:00"), ("08:20'de", "08:20"), ("22:30'da", "22:30"), ("öğlen", "12:00")]
GUNLER = [("bugün", "bugün"), ("yarın", "yarın"), ("öbür gün", "öbür gün"), ("", "bugün")]
SONRAKI = [("5 dakika sonra", 5), ("on dakika sonra", 10), ("15 dakika sonra", 15), ("çeyrek saat sonra", 15),
       ("20 dakika sonra", 20), ("yarım saat sonra", 30), ("40 dakika sonra", 40), ("45 dakika sonra", 45),
       ("bir saat sonra", 60), ("1 saat sonra", 60), ("bir buçuk saat sonra", 90), ("iki saat sonra", 120),
       ("3 saat sonra", 180), ("birazdan, 10 dakika sonra", 10)]
HATIRLAT = ["hatırlat", "bana hatırlat", "hatırlatır mısın", "hatırlatıcı kur", "beni uyar", "haber ver",
         "bir hatırlatma ekle", "unutmayayım, hatırlat"]

LISTE = ["hatırlatıcılarımı göster", "neler hatırlatacaksın", "kurduğum hatırlatmalar neler",
          "bekleyen hatırlatıcı var mı", "yarın için ne kurmuştum", "hatırlatma listemi oku",
          "bugün ne hatırlatacaksın", "kaç hatırlatıcım var", "planladığım hatırlatmalar ne",
          "hatırlatıcılar", "unutmamam gereken şeyler neydi"]

YAPTIM = [("spor yaptım", "spor", ""), ("bugün koşuya çıktım", "koşu", ""), ("5 km yürüdüm", "yürüyüş", "5 km"),
        ("1 litre su içtim", "su", "1 litre"), ("bir bardak su içtim", "su", "1 bardak"),
        ("30 sayfa kitap okudum", "kitap", "30 sayfa"), ("meditasyon yaptım", "meditasyon", ""),
        ("ilacımı aldım", "ilaç", ""), ("vitaminimi içtim", "vitamin", ""), ("ingilizce çalıştım", "ders", "ingilizce"),
        ("yarım saat yoga yaptım", "yoga", "30 dk"), ("erken yattım", "uyku", "erken"),
        ("sağlıklı kahvaltı yaptım", "beslenme", "kahvaltı"), ("bisiklete bindim", "bisiklet", ""),
        ("45 dakika yüzdüm", "yüzme", "45 dk"), ("şınav çektim, 3 set", "spor", "şınav 3 set"),
        ("odamı topladım", "ev işi", "oda"), ("gitar çalıştım", "müzik", "gitar")]
YAPTIM_SONU = ["", "", " kaydet", ", not al", ", bunu günlüğe yaz", " bunu kaydeder misin"]

SOHBET = ["selam", "günaydın", "iyi akşamlar", "naber", "ne yapıyorsun", "kendini tanıt",
        "nerede çalışıyorsun", "beni duyuyor musun", "sağ ol", "eyvallah", "harikasın", "iyi geceler",
        "canım sıkılıyor", "bana bir tavsiye ver", "motivasyon lazım", "bugün nasıl geçti sence",
        "dünyanın en yüksek dağı hangisi", "su kaç derecede kaynar", "ışık hızı ne kadar",
        "İstanbul'un nüfusu ne kadar", "kuantum bilgisayar nedir kısaca", "yapay zeka nedir",
        "Jetson nedir", "bir bilmece sor", "kısa bir şiir söyle", "bir fıkra anlat", "pi sayısı kaç",
        "ingilizcede elma ne demek",
        "akşam yemeğine ne yapsam", "uykum gelmiyor ne yapayım", "çay mı kahve mi", "en sevdiğin renk ne",
        "Atatürk kimdir kısaca", "Türkiye'nin en uzun nehri hangisi", "Ay'a ilk kim gitti",
        "DNA nedir", "elektrik nasıl üretilir", "neden gökyüzü mavi", "bir kelime oyunu oynayalım",
        "bana bir film öner", "kitap öner", "dolar ne kadar", "bugün maç var mı",
        "kaç dil konuşuyorsun", "teşekkür ederim", "tamam", "anladım", "peki"]
SAAT_SORUSU = ["saat kaç", "saat kaç oldu", "şu an saat kaç", "bugün günlerden ne", "bugün ayın kaçı", "hangi aydayız", "bugünün tarihi ne",
               "yarın hangi gün"]
KIMLIK = ["seni kim yaptı", "seni kim geliştirdi", "yapımcın kim", "hangi modelsin", "hangi yapay zekâ modelini kullanıyorsun", "kim tarafından geliştirildin"]
AD_SORUSU = ["adın ne", "senin adın ne", "sen kimsin", "ismin ne", "kiminle konuşuyorum"]
BILGI = [  # söylenen, saklanacak bilgi, sonradan sorulan soru, cevap
    ("köpeğimin adı Karabaş", "Köpeğinin adı Karabaş.", "köpeğimin adı neydi", "Köpeğinin adı Karabaş."),
    ("arabamın plakası 34 ABC 12", "Arabasının plakası 34 ABC 12.", "plakam neydi", "Plakan 34 ABC 12."),
    ("babamın doğum günü 12 Mayıs", "Babasının doğum günü 12 Mayıs.", "babamın doğum günü ne zaman", "Babanın doğum günü 12 Mayıs."),
    ("kahveyi sütsüz severim", "Kahveyi sütsüz seviyor.", "kahveyi nasıl severim", "Kahveyi sütsüz seversin."),
    ("yedek anahtar komşuda duruyor", "Yedek anahtar komşuda duruyor.", "yedek anahtar nerede", "Yedek anahtar komşuda duruyor."),
    ("fıstığa alerjim var", "Fıstığa alerjisi var.", "neye alerjim vardı", "Fıstığa alerjin var."),
    ("ablam İzmir'de yaşıyor", "Ablası İzmir'de yaşıyor.", "ablam nerede yaşıyor", "Ablan İzmir'de yaşıyor."),
    ("salı günleri spora gidiyorum", "Salı günleri spora gidiyor.", "spora hangi gün gidiyordum", "Salı günleri spora gidiyorsun."),
    ("ayakkabı numaram 42", "Ayakkabı numarası 42.", "ayakkabı numaram kaçtı", "Ayakkabı numaran 42."),
]
AKLINDA = ["aklında olsun, {b}", "bunu unutma, {b}", "şunu bil, {b}", "{b}, aklında tut", "{b}, bunu hatırla"]

KISILER = ["", "", "Deniz", "Elif", "Mert", "Zeynep", "Can", "Ayşe"]
HITAPLAR = ["", "", "", "efendim", "kaptan", "hocam", "usta"]
ADLAR = ["Çırak"] * 6 + ["Poyraz", "Jarvis", "Duman", "Pusula"]
KUNYELER = [{}, {"base_model": "Qwen3-4B", "base_model_by": "Alibaba'nın Qwen ekibi"}]


# ---------------- ev ----------------

def ev_kur() -> list[tuple]:
    for c in list(ev.liste):
        ev.sil(c["id"])
    secilen = R.sample(CIHAZLAR, R.choice([1, 2, 2, 3, 3, 4, 5, 6]))
    for ad, adlar, tur, _ in secilen:
        ev.ekle({"ad": ad, "adlar": adlar, "tur": tur, "oda": R.choice(ODALAR), "surucu": "deneme", "ayar": {}})
    ayarlar.yaz({"ad": R.choice(KISILER), "hitap": R.choice(HITAPLAR), "asistan_adi": R.choice(ADLAR), "uslup": R.choice(["samimi", "samimi", "kisa", "resmi"])})
    CONFIG["assistant"] = R.choice(KUNYELER)
    return secilen


def soyle(cekirdek: str) -> str:
    s = (R.choice(ONCE).format(a=ayarlar.al("asistan_adi")) + cekirdek + R.choice(SONRA)).strip()
    if R.random() < .15:  # Türkçe harf kullanmadan yazanlar
        s = s.translate(str.maketrans("ışğüöçİŞĞÜÖÇ", "isguocISGUOC"))
    return s[:1].upper() + s[1:] if R.random() < .4 else s


def arac(ad: str, args: dict) -> str:
    return json.dumps({"arac": ad, "argumanlar": args}, ensure_ascii=False)


def cevap(yazi: str) -> str:
    return json.dumps({"cevap": yazi}, ensure_ascii=False)


# ---------------- örnekler: (kullanıcı sözü, beklenen çıktı) ----------------

def cihaz(evdekiler):
    ac = R.random() < .5
    if R.random() < .2:
        d, hedef, isik = R.choice(HEPSI), "hepsi", False
    else:
        ad, adlar, tur, neyi = R.choice(evdekiler)
        d, hedef, isik = R.choice([neyi, neyi, neyi, *map(dil.kucuk, [ad, *adlar])]), dil.kucuk(ad), tur == "isik"
        if isik and R.random() < .3 and sum(c[2] == "isik" for c in evdekiler) > 1:
            d, hedef = R.choice(["ışıkları", "bütün ışıkları"]), "ışık"
    if R.random() < .15 and hedef not in ("hepsi", "ışık"):
        return soyle(R.choice(AC_DOLAYLI if ac else KAPAT_DOLAYLI).format(d=hedef)), arac("set_plug", {"target": hedef, "on": ac})
    return soyle(f"{d} {R.choice((AC if ac else KAPAT) + ((YAK if ac else SONDUR) if isik else []))}"), arac("set_plug", {"target": hedef, "on": ac})


def durum(evdekiler):
    soru = R.choice(DURUM_GENEL) if R.random() < .4 else R.choice(DURUM).format(d=dil.kucuk(R.choice(evdekiler)[0]))
    return soyle(soru + R.choice(["?", "?", ""])), arac("plug_status", {})


def olmayan_cihaz(evdekiler):
    """Evde olmayan bir cihaz istenirse uydurma: söyle."""
    ad, _, _, neyi = R.choice([c for c in CIHAZLAR if c not in evdekiler and c[2] != "isik"])
    return soyle(f"{neyi} {R.choice(AC + KAPAT)}"), cevap(R.choice([
        f"Evde {dil.kucuk(ad)} diye bir cihaz bilmiyorum. Evim ekranından ekleyebilirsin.",
        f"Bende {dil.kucuk(ad)} kayıtlı değil. Evim ekranından eklersen açıp kapatırım."]))


def hatirlatici(_):
    is_, fiil = R.choice(GOREV), R.choice(HATIRLAT)
    if R.random() < .45:
        ne, dk = R.choice(SONRAKI)
        ne_zaman, kalip = {"dakika_sonra": dk}, ["{z} {i} diye {f}", "{i}, {z} {f}", "{z} bana {i} dedirt"]
    else:
        (gun_soz, gun), (saat_soz, saat) = R.choice(GUNLER), R.choice(SAATLER)
        if gun == "bugün" and saat_soz.startswith(("akşam", "gece")) and R.random() < .5:
            gun_soz = "bu"
        ne, ne_zaman = f"{gun_soz} {saat_soz}".strip(), {"gun": gun, "saat": saat}
        kalip = ["{z} {i} diye {f}", "{i}, {z} {f}", "{z} {i}, {f}"]
    return soyle(R.choice(kalip).format(z=ne, i=is_, f=fiil)), arac("add_reminder", {"text": is_, "ne_zaman": ne_zaman})


def hatirlatici_listesi(_):
    return soyle(R.choice(LISTE) + R.choice(["?", ""])), arac("list_reminders", {})


def yaptim(_):
    soz, tur, ayrinti = R.choice(YAPTIM)
    return soyle(soz + R.choice(YAPTIM_SONU)), arac("log_activity", {"kind": tur, "note": ayrinti} if ayrinti else {"kind": tur})


def bilgi_sakla(_):
    b = R.choice(BILGI)
    return soyle(R.choice(AKLINDA).format(b=b[0])), arac("remember", {"bilgi": b[1]})


def bilgi_sor(_):
    """Hatırası varsa ondan cevap ver, yoksa bilmediğini söyle."""
    b = R.choice(BILGI)
    if R.random() < .3:
        return b[2] + "?", cevap("Bunu bana söylememiştin. Söylersen aklımda tutarım.")
    digerleri = [x[1] for x in R.sample([x for x in BILGI if x is not b], R.choice([0, 1, 2]))]
    hatira = [b[1], *digerleri]
    R.shuffle(hatira)
    return f"[Bildiklerin: {' | '.join(hatira)}]\n{b[2]}?", cevap(b[3])


def kimlik(_):
    ad = ayarlar.al("asistan_adi")
    if R.random() < .5:
        return soyle(R.choice(AD_SORUSU) + "?"), cevap(f"Ben {ad}, kişisel asistanın.")
    return soyle(R.choice(KIMLIK) + "?"), cevap(istem.kunye(ad)[1])


def saat_cevabi(soru: str, now: datetime) -> str:
    gun = llm.GUNLER[now.weekday()]
    if "saat" in soru:
        return f"Saat {now:%H:%M}."
    if "yarın" in soru:
        return f"Yarın {llm.GUNLER[(now.weekday() + 1) % 7]}."
    if "ayın kaçı" in soru or "tarih" in soru:
        return f"Bugün {now.day} {araclar.AYLAR[now.month - 1]} {now.year}, {gun}."
    return f"{araclar.AYLAR[now.month - 1]} ayındayız." if "aydayız" in soru else f"Bugün {gun}."


def modele_sor(soz: str, now: datetime) -> str:
    """Açık olan dil modelinin sohbet cevabı."""
    istek = llm._istek([], soz, now, False, yalniz_cevap=True)
    r = llm.http.post(llm.ADRES + "/chat/completions", json=istek, timeout=180)
    r.raise_for_status()
    try:
        return str(json.loads(r.json()["choices"][0]["message"]["content"])["cevap"]).strip()
    except (ValueError, KeyError):
        return ""


def rastgele_an() -> datetime:
    return datetime(2026, 1, 1, tzinfo=araclar.TZ) + timedelta(days=R.randrange(0, 1100), minutes=R.randrange(6 * 60, 24 * 60))


PAY = [(cihaz, 500), (durum, 130), (olmayan_cihaz, 60), (hatirlatici, 450), (hatirlatici_listesi, 110), (yaptim, 170), (bilgi_sakla, 120),
       (bilgi_sor, 120), (kimlik, 100), ("saat", 90)]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sohbet", type=int, default=300, help="dil modeline yazdırılacak sohbet cevabı; 0: model gerekmez")
    ap.add_argument("--ev", type=int, default=40, help="kaç farklı ev kurulsun")
    ap.add_argument("--tohum", type=int, default=7)
    ap.add_argument("--adres", help="dil modelinin adresi, ör. http://127.0.0.1:8000/v1")
    a = ap.parse_args()
    R.seed(a.tohum)
    if a.adres:
        llm.ADRES = a.adres.rstrip("/")
    if a.sohbet and llm.durum() != "hazir":
        ap.error("dil modeli açık değil. Modeli başlat ya da --sohbet 0 ile yalnız araç örneklerini üret")
    sade = lambda s: dil.kucuk(s).strip(" ?.!")  # noqa: E731
    yasak = {sade(c["msg"]) for c in yaml.safe_load((HERE.parent / "eval" / "cases.yaml").read_text(encoding="utf-8"))}

    satirlar, gorulen, turler = [], set(), {}
    is_ler = [f for f, n in PAY for _ in range(n)] + ["sohbet"] * a.sohbet
    R.shuffle(is_ler)
    for e in range(a.ev):
        evdekiler = ev_kur()
        sistem = istem.kur()[0]
        for tur in is_ler[e::a.ev]:
            now = rastgele_an()
            if tur == "saat":
                soru = R.choice(SAAT_SORUSU)
                soz, hedef = soyle(soru + "?"), cevap(saat_cevabi(soru, now))
            elif tur == "sohbet":
                soz = soyle(R.choice(SOHBET) + R.choice(["", "?", "", "!"]))
                if not (yazi := modele_sor(soz, now)) or yazi == llm.ANLAMADIM:
                    continue
                hedef = cevap(yazi)
            else:
                if tur in (bilgi_sor, olmayan_cihaz) and ayarlar.al("uslup") == "resmi":
                    continue  # bu kalıpların cevabı "sen" diliyle yazılı
                soz, hedef = tur(evdekiler)
            if sade(soz.split("\n")[-1]) in yasak or (e, soz) in gorulen:
                continue
            gorulen.add((e, soz))
            ad = json.loads(hedef).get("arac", "cevap")
            turler[ad] = turler.get(ad, 0) + 1
            satirlar.append({"messages": [{"role": "system", "content": sistem},
                                          {"role": "user", "content": f"{llm.simdi_satiri(now)}\n{soz}"},
                                          {"role": "assistant", "content": hedef}]})
        print(f"\r{e + 1}/{a.ev} ev, {len(satirlar)} örnek", end="", flush=True)
    R.shuffle(satirlar)
    n = max(50, len(satirlar) // 20)
    (HERE / "data").mkdir(exist_ok=True)
    for ad, parca in (("cirak_val.jsonl", satirlar[:n]), ("cirak_train.jsonl", satirlar[n:])):
        (HERE / "data" / ad).write_text("".join(json.dumps(s, ensure_ascii=False) + "\n" for s in parca), encoding="utf-8")
    print(f"\n{len(satirlar) - n} eğitim, {n} doğrulama örneği. " + ", ".join(f"{k}: {v}" for k, v in sorted(turler.items())))


if __name__ == "__main__":
    main()
