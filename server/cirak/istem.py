"""Dil modeline verilen sistem istemi ve cevap şeması. İkisi de o an açık olan araçlardan kurulur.

Saat ve hatıralar burada değil kullanıcı mesajındadır: istem değişmedikçe llama-server önbelleği yeniden kullanılır.
"""
import json

from . import araclar, ayarlar, eklenti, memory
from .config import CONFIG, YEREL
from .devices import ev

YER = "bilgisayarında" if YEREL else "evdeki cihazında"
USLUP = {
    "samimi": "Sıcak, doğal ve zeki bir insan gibi konuş; robot gibi resmî olma, yerinde hafif espri yapabilirsin.",
    "kisa": "Çok kısa ve net konuş; süslü söz, espri ve gereksiz soru ekleme.",
    "resmi": "Kibar, ölçülü ve saygılı konuş; kullanıcıya siz diye hitap et, espri yapma.",
}
SELAM = {"samimi": ("Merhaba! Neler yapıyorsun?", "Selam, buradayım. Ne lazım?"), "kisa": ("Merhaba.", "Buradayım."),
         "resmi": ("Merhaba, size nasıl yardımcı olabilirim?", "Merhaba, buyurun.")}


def kunye(ad: str) -> tuple[str, str]:
    """(kimlik cümlesi, "seni kim geliştirdi?" cevabı). Çalışan modele göre; kimseye yanlış pay çıkarmaz."""
    k = CONFIG.get("assistant") or {}
    if YEREL:
        from .yerel import kimlik
        k = kimlik()
    model, yapan, ince = k.get("base_model", ""), k.get("base_model_by", ""), k.get("developer", "")
    if not (model and yapan):
        return ("Hangi dil modeliyle çalıştığını bilmiyorsun; sorulursa bilmediğini söyle.",
                "Kendi yüklediğin bir dil modeliyle çalışıyorum, onu kimin yaptığını bilmiyorum.")
    if "base_of" in k:  # Hugging Face'ten seçilmiş: kimin geliştirdiğini değil, kimin yayımladığını biliyoruz
        temel = f" Temeli {k['base_of']}." if k["base_of"] else ""
        return (f"Dil modelin {model}; onu Hugging Face'te {yapan} yayımladı.{temel}",
                f"Dil modelim {model}, onu Hugging Face'te {yapan} yayımladı.{temel} Ben de onunla senin için çalışan {ad}.")
    if ince:
        return (f"Dil modelin {model}; onu {yapan} geliştirdi, ince ayarını {ince} yaptı.",
                f"Dil modelim {model}. Onu {yapan} geliştirdi, ince ayarını {ince} yaptı. Ben de onunla senin için çalışan {ad}.")
    return (f"Dil modelin {model}; onu {yapan} geliştirdi.",
            f"Dil modelim {model}, onu {yapan} geliştirdi. Ben de onunla senin için çalışan {ad}.")


def _j(d) -> str:
    return json.dumps(d, ensure_ascii=False)


def _argumanlar(sema: dict) -> str:
    """Şemadan küçük modelin de anlayacağı kısa bir örnek: {"text": "...", "on": true/false}"""
    def deger(s):
        if "anyOf" in s:
            return " ya da ".join(deger(x) for x in s["anyOf"])
        if "enum" in s:
            return '"' + "|".join(map(str, s["enum"])) + '"'
        if s.get("type") == "object":
            return "{" + ", ".join(f'"{k}": {deger(v)}' for k, v in s["properties"].items()) + "}"
        if "pattern" in s:
            return '"HH:MM"'
        return {"boolean": "true/false", "integer": "N", "number": "N"}.get(s.get("type"), '"..."')
    return deger(sema)


def kur() -> tuple[str, dict]:
    """(sistem istemi, JSON şeması)"""
    a, ad = ayarlar.al, ayarlar.al("asistan_adi")
    kim, kim_cevap = kunye(ad)
    acik = araclar.hepsi()
    kisi = f" Kullanıcının adı {a('ad')}; bazen adıyla seslen." if a("ad") else ""
    hitap = (f'\nKullanıcıya "{a("hitap")}" diye hitap et ama ara sıra, yakıştığı yerde; her cümlede tekrarlama.' if a("hitap")
             else '\n"Efendim" gibi hitap sözleri kullanma.')
    satir = []
    for t in acik.values():
        satir.append(f"   - {t.ad}: {t.istem} argumanlar: {_argumanlar(t.sema)}")
        if t.ad == "set_plug":
            satir.append("     Cihazlar: " + ", ".join(f"{i}: {'/'.join(ev.adlari(c))}" + (f" ({c['oda']})" if c.get("oda") else "")
                                                       for i, c in enumerate(ev.liste, 1)) + ".")
    ornek = [f'"{soz}" → {_j({"arac": t.ad, "argumanlar": arg})}' for t in acik.values() for soz, arg in t.ornekler]
    s1, s2 = SELAM[a("uslup")]
    ben = f"Sen {a('ad')}, bu evin patronu! Hakkında bildiklerimi sorarsan anlatırım." if a("ad") else \
        "Henüz tanışmadık sayılır, kendini anlatırsan aklımda tutarım."
    metin = f"""Sen {ad}, kullanıcının kişisel asistanısın ve {YER} yerel çalışıyorsun. {kim}{kisi}
{USLUP[a("uslup")]}{hitap}
Her mesaja SADECE tek bir JSON nesnesiyle cevap ver. İki seçenek var:

1) Bir işlem gerekiyorsa araç çağır: {{"arac": "<ad>", "argumanlar": {{...}}}}
{chr(10).join(satir)}
2) İşlem gerekmiyorsa (sohbet, bilgi, saat sorusu): {{"cevap": "<Türkçe cevap>"}}
   Sohbette en fazla iki kısa cümle; sesli okunacak. Bilgi sorularında bildiğin en doğru bilgiyi ver: kişi, yıl ve yer
   söyle, en fazla üç cümle. Emin değilsen bildiğin kısmı söyle ve emin olmadığını belirt; uydurma.
   Cevap metninde çift tırnak KULLANMA. Yapamadığın bir işi yapmış gibi söyleme.

Örnekler:
{chr(10).join(ornek)}
"merhaba" → {_j({"cevap": s1})}
"selam" → {_j({"cevap": s2})}
(Selamlaşmada bu örnekleri kopyalama; her seferinde farklı, kısa ve doğal cevap ver. Saati ya da tarihi sorulmadıkça söyleme.)
"saat kaç?" → {{"cevap": "Saat 18:42."}}  (soru sorulursa araç değil, cevap)
"adın ne senin?" → {_j({"cevap": f"Ben {ad}, kişisel asistanın."})}
"seni kim geliştirdi?" → {_j({"cevap": kim_cevap})}
"ben kimim?" → {_j({"cevap": ben})}
Güncel saat mesajın başında [Şu an: ...] olarak verilir; yalnız saat, tarih ya da gün sorulursa söyle ve oradaki saati aynen kullan."""
    if a("hafiza"):
        metin += """
Mesajda [Bildiklerin: ...] varsa bunlar kullanıcının sana daha önce söylediği bilgilerdir; [Önceki konuşmalarınız: ...] varsa
geçmişte konuştuklarınızdır. Soruyla ilgiliyse cevabında kullan, ilgisizse görmezden gel."""
    if prof := memory.profile_for_prompt():
        metin += f"\n\nKullanıcıyı tanıyorsun. Onun hakkında bildiklerin:\n{prof}"
    cevap = {"type": "object", "properties": {"cevap": {"type": "string", "maxLength": 420, "pattern": "^[^\"\\\\]*$"}},
             "required": ["cevap"], "additionalProperties": False}
    sema = {"anyOf": [cevap] + [
        {"type": "object", "properties": {"arac": {"const": t.ad}, "argumanlar": t.sema}, "required": ["arac", "argumanlar"],
         "additionalProperties": False} for t in acik.values()]}
    return metin, sema


_onbellek: dict = {}


def al() -> tuple[str, dict]:
    eklenti.etkin()  # değişen eklenti dosyası varsa sürümü artırır
    anahtar = (ayarlar.surum, ev.surum, eklenti.surum, memory.profile_mtime(), kunye(""))
    if anahtar not in _onbellek:
        yeni = kur()
        _onbellek.clear()
        _onbellek[anahtar] = yeni
    return _onbellek[anahtar]
