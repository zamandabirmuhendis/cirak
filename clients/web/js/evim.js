/* Evim: cihazlar, sahneler ve hatırlatmalar. */
import {D, anahtar, bildir, buyukBas, dene, dinle, h, istek, onayla, pencere, secenekler, simge, yay, yenile, zaman} from "./cekirdek.js";
import {alanlar, dosyaSec, girdi} from "./form.js";
import {sahneBaslat} from "./sohbet.js";

const TUR = [["isik", "Işık"], ["priz", "Priz"], ["ekran", "Ekran"], ["fan", "Vantilatör"], ["diger", "Diğer"]];
let kok, eski = "";

async function cevir(c, acik) {
  await istek(`/cihazlar/${c.id}/durum`, {yontem: "POST", govde: {acik}});
  c.acik = acik; yay("durum");
}
const durumu = (c) => c.acik === true ? "Açık" : c.acik === false ? "Kapalı" : "Durumu bilinmiyor";
export function cihazDugmesi(c) {
  return h("div.cihaz" + (c.acik ? ".acik" : ""), h("span.cihaz-simge", simge(c.tur)), h("div.cihaz-ad", h("b", c.ad), h("small", durumu(c))),
    anahtar(c.acik, (a) => cevir(c, a), c.ad));
}

export function kur(k) { kok = k; ciz(); yenile().catch(() => {}); }
function ciz() {
  if (!kok) return;
  eski = JSON.stringify([D.cihazlar, D.sahneler, D.hatirlatmalar]);
  const odalar = Map.groupBy ? [...Map.groupBy(D.cihazlar, (c) => c.oda || "")] : Object.entries(D.cihazlar.reduce((o, c) => ((o[c.oda || ""] ??= []).push(c), o), {}));
  odalar.sort((a, b) => !a[0] - !b[0] || a[0].localeCompare(b[0], "tr"));
  kok.replaceChildren(h("div.sayfa",
    h("header.sayfa-bas", h("h1", "Evim"), h("button.ana", {type: "button", onclick: () => cihazEkle()}, simge("arti"), "Cihaz ekle")),
    D.cihazlar.length ? odalar.map(([oda, liste]) => h("section", h("h2", oda || (odalar.length > 1 ? "Odası yok" : "Cihazlar")), h("div.kartlar", liste.map((c) => {
      const e = cihazDugmesi(c);
      e.append(h("button.ikon.kucuk", {type: "button", title: "Düzenle", "aria-label": c.ad + " cihazını düzenle", onclick: () => cihazDuzenle(c)}, simge("kalem")));
      return e;
    })))) : h("div.bos-kutu", h("p", "Akıllı priz, lamba, Home Assistant ya da kendi yaptığın bir devre: hepsini buradan ekleyebilirsin. Sonra “ışığı aç” demen yeter."),
      h("button.sade", {type: "button", onclick: denemeEkle}, "Cihazım yok, denemek istiyorum")),
    h("section", h("div.baslik-satir", h("h2", "Sahneler"), h("button.sade", {type: "button", onclick: () => sahneDuzenle(null)}, simge("arti"), "Yeni sahne")),
      h("p.aciklama", "Bir cümleyle birden çok iş. “İyi geceler” dersin, her şey kapanır."),
      h("div.kartlar", D.sahneler.map((x) => h("div.kart.sahne-kart", h("div", h("b", x.ad), h("small", (x.cumleler || []).filter((c) => !c.startsWith("re:")).slice(0, 2).map((c) => `“${c}”`).join(", ") + (x.alkis ? " ya da çift alkış" : ""))),
        h("div.kart-dugmeler", h("button.ikon.kucuk", {type: "button", title: "Çalıştır", "aria-label": x.ad + " sahnesini çalıştır", onclick: () => sahneBaslat(x.id, x.ad)}, simge("oynat")),
          h("button.ikon.kucuk", {type: "button", title: "Düzenle", "aria-label": x.ad + " sahnesini düzenle", onclick: () => sahneDuzenle(x)}, simge("kalem"))))))),
    h("section", h("h2", "Hatırlatmalar"), D.hatirlatmalar.length ? h("ul.liste", D.hatirlatmalar.map((r) => h("li", h("div", h("b", buyukBas(r.text)), h("small", zaman(r.due_at))),
      h("button.ikon.kucuk", {type: "button", title: "Sil", "aria-label": r.text + " hatırlatmasını sil", onclick: () => dene(async () => { await istek("/reminders/" + r.id, {yontem: "DELETE"}); await yenile(); })}, simge("cop")))))
      : h("p.aciklama", "Bekleyen yok. “Yarım saat sonra çayı hatırlat” diyebilirsin."))));
}
dinle("durum", () => { if (kok?.isConnected && JSON.stringify([D.cihazlar, D.sahneler, D.hatirlatmalar]) !== eski) ciz(); });
dinle("sahneler", ciz);

// ---------- cihaz ekleme ve düzenleme ----------
export const denemeEkle = () => dene(async () => {
  for (const [ad, tur, oda] of [["Deneme ışığı", "isik", "Salon"], ["Deneme prizi", "priz", "Salon"]])
    if (!D.cihazlar.some((c) => c.ad === ad)) await istek("/cihazlar", {yontem: "POST", govde: {ad, tur, oda, surucu: "deneme"}});
  await yenile();
}, "İki deneme cihazı ekledim. “Işığı aç” diyebilirsin.");

export async function cihazEkle() {
  let S;
  try { S = await istek("/suruculer"); } catch (e) { bildir(e.message, "hata"); return; }
  const d = pencere("Ne eklemek istiyorsun?", h("div.govde.secim-liste", S.map((x) => h("button.secim", {type: "button", onclick: () => { d.close(); cihazFormu(x, null); }},
    h("div", h("b", x.ad), h("small", x.aciklama)), simge("ileri")))));
}
async function cihazDuzenle(c) {
  try { const S = (await istek("/suruculer")).find((x) => x.id === c.surucu); if (S) cihazFormu(S, c); else bildir("Bu cihazın sürücüsü yüklü değil. Eklentisini açman gerekebilir.", "hata"); }
  catch (e) { bildir(e.message, "hata"); }
}
function cihazFormu(S, c) {
  let tur = c?.tur ?? (S.id === "tuya" ? "priz" : "isik");
  const ad = girdi("Adı", c?.ad, {placeholder: "ör. Salon ışığı", maxLength: 40, required: true}, "Sesle böyle çağıracaksın.");
  const oda = girdi("Odası", c?.oda, {placeholder: "ör. Salon", maxLength: 40});
  const oteki = girdi("Başka adları", (c?.adlar || []).join(", "), {placeholder: "ör. lamba, avize"}, "Virgülle ayır.");
  const a = alanlar(S.alanlar, c?.ayar, !!c), bulunan = h("div.bulunan"), hata = h("p.form-hata", {role: "alert"});
  const ara = S.arama && h("button.sade", {type: "button", onclick: async () => {
    ara.disabled = true; bulunan.replaceChildren(h("p.aciklama", "Bakıyorum, birkaç saniye sürebilir…"));
    try {
      const l = await istek(`/suruculer/${S.id}/ara`, {yontem: "POST", govde: {ayar: a.oku()}});
      bulunan.replaceChildren(l.length ? h("div.secim-liste.kisa", l.map((x) => h("button.secim", {type: "button", onclick: () => { a.yaz(x.ayar); if (!ad.g.value) ad.g.value = x.ad; ad.g.focus(); }}, h("div", h("b", x.ad), h("small", Object.values(x.ayar).join(" · "))))))
        : h("p.aciklama", "Bir şey bulamadım."));
    } catch (e) { bulunan.replaceChildren(h("p.form-hata", e.message)); } finally { ara.disabled = false; }
  }}, S.arama);
  const form = h("form.govde", {onsubmit: async (e) => {
    e.preventDefault(); hata.textContent = "";
    const govde = {ad: ad.g.value, oda: oda.g.value, adlar: oteki.g.value.split(",").map((x) => x.trim()).filter(Boolean), tur, surucu: S.id, ayar: a.oku()};
    try { await istek(c ? "/cihazlar/" + c.id : "/cihazlar", {yontem: c ? "PUT" : "POST", govde}); await yenile(); d.close(); bildir(c ? "Kaydettim." : `${buyukBas(ad.g.value.trim())} eklendi.`); }
    catch (x) { hata.textContent = x.message; }
  }}, h("p.aciklama", S.aciklama), ad.oge, oda.oge, h("div.alan", h("span.etiket", "Türü"), secenekler("Türü", TUR, tur, (v) => { tur = v; }, "satir")),
    S.alanlar.length > 0 && h("h3", "Bağlantı"), a.ogeler, ara, bulunan, h("details", h("summary", "Başka adlar"), oteki.oge), hata,
    h("div.dugmeler", c && h("button.tehlike.solda", {type: "button", onclick: async () => {
      if (await onayla("Cihaz silinsin mi?", `${c.ad} listeden çıkar. Cihazın kendisine bir şey olmaz.`)) { await dene(async () => { await istek("/cihazlar/" + c.id, {yontem: "DELETE"}); await yenile(); }, "Sildim."); d.close(); }
    }}, "Sil"), h("button.ana", {type: "submit"}, c ? "Kaydet" : "Ekle")));
  const d = pencere(c ? c.ad : S.ad, form);
  ad.g.focus();
}

// ---------- sahne düzenleyici ----------
const ISTEMCI = [["tam_ekran", "Tam ekran yap"], ["parlaklik_max", "Ekranı parlat"], ["parlaklik_min", "Ekranı karart"], ["uygulamayi_kapat", "Pencereyi kapat"]];
function sahneDuzenle(x) {
  const y = {cumleler: [], ac: [], kapat: [], soz: [], istemci: [], cihaz_zamani: "hemen", ...x ?? {id: "sahne" + Date.now().toString(36), ad: ""}};
  const ozel = y.cumleler.filter((c) => c.startsWith("re:"));
  const alan = (etiket, deger, aciklama, ornek) => { const g = h("textarea", {rows: 3, value: deger, placeholder: ornek}); return {g, oge: h("label.alan", h("span.etiket", etiket), g, h("small", aciklama))}; };
  const ad = girdi("Sahnenin adı", y.ad, {placeholder: "ör. Film gecesi", maxLength: 60, required: true});
  const cumle = alan("Ne deyince başlasın?", y.cumleler.filter((c) => !c.startsWith("re:")).join("\n"), "Her satıra bir cümle.", "film zamanı");
  const soz = alan("Çırak ne desin?", y.soz.join("\n"), "Her satıra bir cümle. {ad} ve {hitap} kendiliğinden dolar.", "İyi seyirler {ad}.");
  const sirali = [...new Set(["ışık", "hepsi", ...D.cihazlar.map((c) => c.ad), ...y.ac, ...y.kapat])];
  const secim = new Map(sirali.map((a) => [a, y.ac.includes(a) ? "ac" : y.kapat.includes(a) ? "kapat" : ""]));
  const satirlar = sirali.map((a) => h("div.uc-hal", h("span", {ışık: "Bütün ışıklar", hepsi: "Her şey"}[a] ?? buyukBas(a)), secenekler(a, [["", "Kalsın"], ["ac", "Aç"], ["kapat", "Kapat"]], secim.get(a), (v) => secim.set(a, v), "satir.kucuk")));
  const kutu = (yazi, acik) => { const g = h("input", {type: "checkbox", checked: !!acik}); return {g, oge: h("label.kutu", g, h("span", yazi))}; };
  const alkis = kutu("Uyandırma sözünden sonra çift alkışla da başlasın", y.alkis), sonra = kutu("Cihazlar, söz bittikten sonra değişsin", y.cihaz_zamani === "sozden_sonra"), sil = kutu("Sohbeti baştan başlat", y.gecmisi_sil);
  const muzikSec = dosyaSec("Müzik ya da ses", (y.muzik ? "Bu sahnenin bir sesi var; yenisini seçersen değişir. " : "") + "Sahne başlayınca kısık sesle çalar, yarım dakikada kendiliğinden kısılır.", {accept: ".mp3,.wav,.m4a,.ogg,.flac,audio/*"}), muzik = muzikSec.g, muzikSil = kutu("Şimdiki ses dosyasını kaldır", false);
  const isler = ISTEMCI.map(([k, yazi]) => [k, kutu(yazi, y.istemci.includes(k))]), hata = h("p.form-hata", {role: "alert"});
  const kaydet = async (liste, sonra) => { D.sahneler = await istek("/scenes", {yontem: "PUT", govde: liste}); await sonra?.(); yay("sahneler"); d.close(); };
  const form = h("form.govde", {onsubmit: async (e) => {
    e.preventDefault(); hata.textContent = "";
    const satir = (g) => g.value.split("\n").map((s) => s.trim()).filter(Boolean), sec = (v) => [...secim].filter(([, x]) => x === v).map(([a]) => a);
    const yeni = {...y, ad: ad.g.value.trim(), cumleler: [...satir(cumle.g), ...ozel], soz: satir(soz.g), ac: sec("ac"), kapat: sec("kapat"), alkis: alkis.g.checked,
      cihaz_zamani: sonra.g.checked ? "sozden_sonra" : "hemen", gecmisi_sil: sil.g.checked, istemci: isler.filter(([, k]) => k.g.checked).map(([k]) => k)};
    const liste = D.sahneler.map((s) => s.id === y.id ? yeni : yeni.alkis ? {...s, alkis: false} : s);
    try {
      const f = muzik.files[0], yol = `/scene/${y.id}/muzik`;
      await kaydet(x ? liste : [...liste, yeni], async () => {
        if (f) D.sahneler = await istek(yol + "?ad=" + encodeURIComponent(f.name), {yontem: "PUT", dosya: f});
        else if (muzikSil.g.checked) D.sahneler = await istek(yol, {yontem: "DELETE"});
      });
      bildir("Kaydettim.");
    } catch (h_) { hata.textContent = h_.message; }
  }}, ad.oge, cumle.oge, h("div.alan", h("span.etiket", "Cihazlar"), h("div.uc-hal-liste", satirlar)), soz.oge,
    muzikSec.oge, y.muzik && muzikSil.oge,
    h("details", h("summary", "Diğer seçenekler"), sonra.oge, alkis.oge, sil.oge, h("p.aciklama", "Açık olan ekranda ayrıca:"), isler.map(([, k]) => k.oge)), hata,
    h("div.dugmeler", x && h("button.tehlike.solda", {type: "button", onclick: async () => {
      if (await onayla("Sahne silinsin mi?", `“${x.ad}” sahnesi silinir.`)) dene(() => kaydet(D.sahneler.filter((s) => s.id !== x.id)), "Sildim.");
    }}, "Sil"), h("button.ana", {type: "submit"}, "Kaydet")));
  const d = pencere(x ? x.ad : "Yeni sahne", form, {genis: true});
}
