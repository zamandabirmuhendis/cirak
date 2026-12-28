/* Eklentiler: yeni beceriler. Hazır gelenler ve kullanıcının kendi yazdıkları. */
import {D, anahtar, dene, h, istek, onayla, simge, yay} from "./cekirdek.js";
import {alanlar} from "./form.js";
import {sor} from "./sohbet.js";

let kok;
export async function kur(k) {
  kok = k;
  kok.replaceChildren(h("div.sayfa", h("p.aciklama", "Yükleniyor…")));
  try { ciz(await istek("/eklentiler")); } catch (e) { kok.replaceChildren(h("div.sayfa", h("p.form-hata", e.message))); }
}
const tazele = async () => ciz(await istek("/eklentiler"));

function kart(e) {
  const a = e.alanlar.length ? alanlar(e.alanlar, e.ayar, true) : null;
  return h("article.kart.eklenti" + (e.acik ? "" : ".kapali"),
    h("div.ayar-satir", h("div", h("b", e.ad), h("small", e.aciklama || "Açıklaması yok.")), anahtar(e.acik, async (acik) => {
      if (acik && !e.hazir && !await onayla("Bu eklenti açılsın mı?", `${e.id}.py senin eklediğin bir dosya ve ${D.yerel ? "bu bilgisayarda" : "sunucunda"} kod çalıştırır. İçini bilmediğin bir dosyayı açma.`, "Aç", false)) return false;
      if (acik && e.internet && !await onayla("İnternete bağlansın mı?", `${e.ad} çalışmak için internet kullanır. ${e.aciklama}`, "Aç", false)) return false;
      await istek("/eklentiler/" + e.id, {yontem: "PUT", govde: {acik}}); await tazele();
    }, e.ad)),
    e.internet && h("p.rozet", simge("internet"), "İnternet kullanır"),
    e.hata && h("p.form-hata", e.hata),
    e.acik && a && h("form.satir-form.eklenti-ayar", {onsubmit: (o) => { o.preventDefault(); dene(async () => { await istek("/eklentiler/" + e.id, {yontem: "PUT", govde: {ayar: a.oku()}}); await tazele(); }, "Kaydettim."); }}, a.ogeler, h("button.sade", {type: "submit"}, "Kaydet")),
    e.acik && e.ornekler.length > 0 && h("div.oneriler", e.ornekler.map((o) => h("button.oneri", {type: "button", onclick: () => { yay("git", "sohbet"); sor(o); }}, o))));
}
function ciz({liste, klasor}) {
  const hazir = liste.filter((e) => e.hazir), kendi = liste.filter((e) => !e.hazir);
  kok.replaceChildren(h("div.sayfa", h("header.sayfa-bas", h("h1", "Eklentiler")),
    h("p.aciklama", `${D.ad}'a yeni beceriler ekler. Kullanmadığını kapatabilirsin.`),
    h("section", h("div.kartlar.genis-kart", hazir.map(kart))),
    h("section", h("div.baslik-satir", h("h2", "Senin eklentilerin"), h("button.sade", {type: "button", onclick: () => dene(tazele)}, "Yeniden bak")),
      kendi.length ? h("div.kartlar.genis-kart", kendi.map(kart)) : h("div.bos-kutu", h("p", "Biraz Python biliyorsan kendi becerini yazabilirsin: on satırlık bir dosya yeter. Dosyayı aşağıdaki klasöre koy, burada görünür."),
        h("a.sade", {href: "https://github.com/zamandabirmuhendis/cirak/blob/main/docs/eklenti-yazma.md", target: "_blank", rel: "noopener"}, "Nasıl yazılır?")),
      h("p.aciklama.yol", "Klasör: ", h("code", klasor)))));
}
