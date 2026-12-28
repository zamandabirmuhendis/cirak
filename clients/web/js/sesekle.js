/* Ses ekleme penceresi. İki yol vardır: hazır sesi tek düğmeyle indirmek ya da kendi ses dosyasını seçmek.
   Sesleri okuyan program (Piper) ilk sesle birlikte kendiliğinden iner; kullanıcı onu ayrıca kurmaz. */
import {D, ayarYaz, bildir, dene, h, istek, onayla, pencere, yay} from "./cekirdek.js";
import {dosyaSec, girdi} from "./form.js";
import {soyle} from "./ses.js";

const BELGE = "https://github.com/zamandabirmuhendis/cirak/blob/main/docs/kendi-sesin.md";
const bekle = (ms) => new Promise((r) => setTimeout(r, ms));
const mb = (n) => Math.round(n / 1e6);

/** Yeni sesi seçer ve hemen dinletir. */
async function kullan(id, uyari) {
  D.sesler = (await istek("/sesler")).sesler; yay("sesler");
  await ayarYaz({ses: id}); yay("sesler");
  bildir(uyari || "Ekledim, artık bu sesle konuşuyorum.");
  soyle(`Merhaba${D.ayarlar.ad ? " " + D.ayarlar.ad : ""}, yeni sesim böyle.`, {zorla: true});
}

export async function sesEkle() {
  const govde = h("div.govde"), d = pencere("Ses ekle", govde, {genis: true});
  const tazele = async () => ciz(await istek("/sesler"));
  /** Süren indirmeyi bitene kadar gösterir; sonunda sunucunun son durumunu verir. */
  async function izle(yer) {
    const yazi = h("p", {role: "status"}), cubuk = h("progress", {max: 1, "aria-label": "İndirme"});
    yer.replaceChildren(yazi, cubuk);
    for (;;) {
      const o = await istek("/sesler"), i = o.is;
      if (i.asama !== "suruyor") { if (i.hata) throw new Error(i.hata); return o; }
      yazi.textContent = i.yazi + (i.toplam ? `: ${mb(i.inen)} / ${mb(i.toplam)} MB` : "…");
      if (i.toplam) cubuk.value = i.inen / i.toplam; else cubuk.removeAttribute("value");
      await bekle(700);
    }
  }

  /** Hazır seslerin her biri bir satırdır; inmiş olan yeniden inmeden seçilir. */
  function hazir(x) {
    const yer = h("div.ses-is"), hata = h("p.form-hata", {role: "alert"});
    const git = async (baslat) => {
      hata.textContent = "";
      try {
        if (baslat) await istek("/sesler/hazir/" + x.id, {yontem: "POST"});
        const {is} = await izle(yer);
        if (is.bitti) { d.close(); await kullan(is.bitti); } else await tazele();
      } catch (e) { hata.textContent = e.message; yer.replaceChildren(dugme("Yeniden dene")); }
    };
    const dugme = (yazi) => h("button.sade", {type: "button", onclick: () => git(true)}, yazi);
    const secili = x.ses && D.ayarlar.ses === x.ses;
    yer.replaceChildren(!x.ses ? dugme(`İndir ve dinle (${x.mb} MB)`) : secili ? h("p", "Şu an bu sesle konuşuyorum.")
      : h("button.sade", {type: "button", onclick: async () => { d.close(); await dene(() => kullan(x.ses, "Artık bu sesle konuşuyorum.")); }}, "Bu sesi kullan"));
    return {id: x.id, git, oge: h("li.hazir-ses", h("div", h("b", x.ad), h("p", x.aciklama), h("small", "Lisansı ", x.lisans, " ", h("a", {href: x.sayfa, target: "_blank", rel: "noopener"}, "Sayfası")), hata), yer)};
  }

  function dosyadan(o) {
    const ad = girdi("Sesin adı", "", {maxLength: 40, required: true, placeholder: "ör. Benim sesim"});
    const sec = dosyaSec("Ses dosyaları", "Bir ses iki dosyadır; ikisini birlikte seç: ad.onnx ve ad.onnx.json. mp3 ya da wav olmaz, onlar yalnız kayıttır.", {multiple: true, accept: ".onnx,.json", required: true}), dosya = sec.g;
    const hata = h("p.form-hata", {role: "alert"}), yer = h("div.ses-is", h("button.ana", {type: "submit"}, "Ekle ve dinle"));
    dosya.addEventListener("change", () => {
      hata.textContent = "";
      const f = [...dosya.files].find((x) => x.name.endsWith(".onnx"));
      if (f && !ad.g.value) ad.g.value = f.name.replace(/\.onnx$/, "").replace(/^[a-z]{2}_[A-Z]{2}-/, "").replace(/-(x_low|low|medium|high)$/, "").replace(/[-_]+/g, " ");
    });
    const form = h("form.ses-form", {onsubmit: async (e) => {
      e.preventDefault(); hata.textContent = "";
      const l = [...dosya.files], onnx = l.find((f) => f.name.endsWith(".onnx")), json = l.find((f) => f.name.endsWith(".json")), eski = [...yer.childNodes];
      if (!onnx || !json) { hata.textContent = "İki dosyayı birlikte seç: biri .onnx, öteki .onnx.json ile biter."; return; }
      try {
        let ayar; try { ayar = JSON.parse(await json.text()); } catch { throw new Error(".json dosyası okunamadı, bozuk olabilir."); }
        const {id, uyari} = await istek("/sesler", {yontem: "POST", govde: {ad: ad.g.value, ayar}});
        if (!o.motor.var) { await istek("/sesler/motor", {yontem: "POST"}); await izle(yer); }
        yer.replaceChildren(h("p", {role: "status"}, "Ses ekleniyor…"));
        await istek("/sesler/" + id, {yontem: "PUT", dosya: onnx});
        d.close(); await kullan(id, uyari);
      } catch (x) { hata.textContent = x.message; yer.replaceChildren(...eski); }
    }}, sec.oge,
      ad.oge, !o.motor.var && h("small", `İlk seferde sesleri okuyan bir program da iner (${o.motor.mb} MB).`), hata, yer);
    return h("section.kart.ses-yol", h("details", h("summary", "Bilgisayarımdaki ses dosyasını ekle"), form));
  }

  function ciz(o) {
    D.sesler = o.sesler; yay("sesler");
    const hazirlar = o.hazir.map(hazir);
    govde.replaceChildren(...[
      h("section.kart.ses-yol", h("h3", "Hazır bir ses kullan"), h("ul.hazir-sesler", hazirlar.map((x) => x.oge))),
      dosyadan(o),
      h("section.kart.ses-yol", h("h3", "Kendi sesimi yapacağım"), h("p", "Kısa bir kayıttan konuşan bir ses çıkarabilirsin. Ücretsizdir, bir gece sürer. ",
        h("a", {href: BELGE, target: "_blank", rel: "noopener"}, "Adım adım anlatım"))),
      o.eklenen.length > 0 && h("section", h("h3", "Eklediğin sesler"), h("ul.ses-liste", o.eklenen.map((x) => h("li", h("span", h("b", x.ad), h("small", ` ${x.mb} MB`)),
        h("button.sade.kucuk", {type: "button", onclick: async () => {
          if (await onayla("Ses silinsin mi?", `“${x.ad}” bu Çırak'tan silinir. Kendi dosyaların durur.`)) dene(async () => ciz(await istek("/sesler/" + x.id, {yontem: "DELETE"})), "Sildim.");
        }}, "Sil"))))),
    ].filter(Boolean));
    if (o.is.asama === "suruyor") (hazirlar.find((x) => x.id === o.is.hazir) ?? hazirlar[0])?.git(false);  // pencere kapanıp açıldıysa süren indirme kaldığı yerden görünür
  }
  if (!await dene(tazele)) d.close();
}
