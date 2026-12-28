/* Hafıza: Çırak'ın kullanıcı hakkında bildiği her şey. Görülür, düzeltilir, silinir. */
import {D, anahtar, ayarYaz, bildir, dene, h, istek, onayla, simge, zaman} from "./cekirdek.js";

let kok;
export async function kur(k) {
  kok = k;
  kok.replaceChildren(h("div.sayfa", h("p.aciklama", "Yükleniyor…")));
  try { ciz(await istek("/memory")); } catch (e) { kok.replaceChildren(h("div.sayfa", h("p.form-hata", e.message))); }
}
function ciz(m) {
  const profil = h("textarea.not", {rows: 12, value: m.profile, spellcheck: false, "aria-label": "Seni anlatan not"});
  const bilgi = h("input", {type: "text", placeholder: "ör. Kahvemi şekersiz içerim", "aria-label": "Yeni bilgi", maxLength: 300});
  const bilgiler = h("ul.liste"), sohbetler = h("ul.liste.sohbet-listesi"), ara = h("input", {type: "search", placeholder: "Konuşmalarda ara", "aria-label": "Konuşmalarda ara"});
  const silDugmesi = (etiket, is) => h("button.ikon.kucuk", {type: "button", title: "Unut", "aria-label": etiket, onclick: is}, simge("cop"));
  const bilgiCiz = (l) => bilgiler.replaceChildren(...l.length ? l.map((f) => h("li", h("div", f.text), silDugmesi("Unut: " + f.text, () => dene(async () => { await istek("/memory/fact/" + f.id, {yontem: "DELETE"}); await tazele(); }))))
    : [h("li.soluk", "Henüz yok. “Aklında olsun, …” dersen buraya yazarım.")]);
  const sohbetCiz = (l) => sohbetler.replaceChildren(...l.length ? l.map((c) => h("li", h("div", h("small", zaman(c.ts)), h("p", h("b", "Sen: "), c.user), h("p", h("b", D.ad + ": "), c.reply)),
    c.id && silDugmesi("Bu konuşmayı sil", () => dene(async () => { await istek("/memory/chat/" + c.id, {yontem: "DELETE"}); await tazele(); })))) : [h("li.soluk", ara.value ? "Bununla ilgili bir konuşma bulamadım." : "Kayıtlı konuşma yok.")]);
  const tazele = async () => { const y = await istek("/memory"); bilgiCiz(y.facts); sohbetCiz(y.chats); };
  let t = 0;
  ara.addEventListener("input", () => { clearTimeout(t); t = setTimeout(async () => {
    const q = ara.value.trim();
    try { if (q) sohbetCiz((await istek("/memory/search?q=" + encodeURIComponent(q))).chats); else await tazele(); } catch (e) { bildir(e.message, "hata"); }
  }, 300); });
  bilgiCiz(m.facts); sohbetCiz(m.chats);
  kok.replaceChildren(h("div.sayfa", h("header.sayfa-bas", h("h1", "Hafıza")),
    h("p.aciklama", `${D.ad} seninle ilgili ne biliyorsa burada. Hepsi ${D.yerel ? "bu bilgisayarda" : "kendi sunucunda"} durur; istediğini değiştirir ya da silersin.`),
    h("section.kart", h("div.ayar-satir", h("div", h("b", "Konuşmaları hatırla"), h("small", "Kapatırsan yeni konuşmalar saklanmaz, eskiler de cevaplara karışmaz.")), anahtar(D.ayarlar.hafiza, (a) => ayarYaz({hafiza: a}), "Konuşmaları hatırla"))),
    h("section", h("h2", "Seni anlatan not"), h("p.aciklama", "Her konuşmada bunu okurum. Boş bıraktığın satırları görmezden gelirim."), profil,
      h("div.dugmeler", h("button.ana", {type: "button", onclick: () => dene(async () => {
        const r = await istek("/memory/profile", {yontem: "PUT", govde: {text: profil.value}});
        if (r.used >= r.max) bildir(`Not uzun; ilk ${r.max} harfini kullanıyorum.`);
      }, "Kaydettim.")}, "Notu kaydet"))),
    h("section", h("h2", "Aklında tuttukları"), h("form.satir-form", {onsubmit: (e) => { e.preventDefault(); if (bilgi.value.trim()) dene(async () => { await istek("/memory/fact", {yontem: "POST", govde: {text: bilgi.value}}); bilgi.value = ""; await tazele(); }); }},
      bilgi, h("button.sade", {type: "submit"}, "Ekle")), bilgiler),
    h("section", h("h2", "Konuşmalar"), ara, sohbetler, h("div.dugmeler", h("button.tehlike", {type: "button", onclick: async () => {
      if (await onayla("Bütün konuşmalar silinsin mi?", "Kayıtlı konuşmaların hepsi silinir ve geri gelmez. Seni anlatan not ve aklında tuttukları kalır.", "Hepsini sil")) dene(async () => { await istek("/memory/chats", {yontem: "DELETE"}); await tazele(); }, "Konuşmaları sildim.");
    }}, "Bütün konuşmaları sil"))),
    h("p.aciklama.yol", "Dosyaların yeri: ", h("code", m.dir))));
}
