/* Ayarlar. Kişisel tercihler sunucuda durur ve bütün cihazlarda aynıdır; görünüm ve ses açma bu cihaza özeldir. */
import {D, NATIVE, anahtar, ayarYaz, bildir, cihaz, dene, depo, dinle, h, istek, onayla, secenekler, simge, yay} from "./cekirdek.js";
import {girdi} from "./form.js";
import {B, beyinBak, ilerleme, kuruluyor, modelSecimi} from "./beyin.js";
import {USLUP, baglantiFormu, karsilamaBaslat} from "./karsilama.js";
import {kulakKur} from "./kulak.js";
import {soyle} from "./ses.js";
import {sesEkle} from "./sesekle.js";
import {turBaslat} from "./tur.js";

const RENK = [["mavi", "Mavi"], ["yesil", "Yeşil"], ["mor", "Mor"], ["kiremit", "Kiremit"], ["gri", "Gri"]];
const DEPO = "https://github.com/zamandabirmuhendis/cirak";
let kok;

const satir = (ad, aciklama, oge) => h("div.ayar-satir", h("div", h("b", ad), aciklama && h("small", aciklama)), oge);
const bolum = (id, ad, ...ic) => h("section.ayar-bolum", {id: "ayar-" + id, "aria-label": ad}, h("h2", ad), h("div.kart", ic));
const kaydet = (d) => dene(() => ayarYaz(d));

/** Yazıldıkça değil, alandan çıkınca ya da Enter'a basınca kaydeden kutu. */
function yaziAlani(alan, etiket, oz, aciklama) {
  const g = girdi(etiket, D.ayarlar[alan], oz, aciklama);
  g.g.addEventListener("change", async () => { if (await kaydet({[alan]: g.g.value})) { g.g.value = D.ayarlar[alan]; bildir("Kaydettim."); } });
  return g.oge;
}
function saatAlani(alan, ad, aciklama, varsayilan) {
  const saat = h("input", {type: "time", value: D.ayarlar[alan] || varsayilan, "aria-label": ad + " saati", hidden: !D.ayarlar[alan]});
  saat.addEventListener("change", () => { if (saat.value) kaydet({[alan]: saat.value}); });
  return satir(ad, aciklama, h("div.saat", saat, anahtar(!!D.ayarlar[alan], async (a) => { await ayarYaz({[alan]: a ? saat.value || varsayilan : ""}); saat.hidden = !a; }, ad)));
}

const sesListesi = () => D.sesler.map((x) => h("option", {value: x.id, selected: x.id === D.ayarlar.ses}, x.ad));
dinle("sesler", () => kok?.querySelector(".ses-sec")?.replaceChildren(...sesListesi()));

export function kur(k) {
  kok = k;
  const a = D.ayarlar;
  const hiz = h("input", {type: "range", min: "0.7", max: "1.4", step: "0.1", value: String(a.ses_hizi), "aria-label": "Konuşma hızı"});
  hiz.addEventListener("change", async () => { if (await kaydet({ses_hizi: +hiz.value})) dinlet(); });
  const dinlet = () => soyle(`Merhaba${D.ayarlar.ad ? " " + D.ayarlar.ad : ""}, sesim böyle.`, {zorla: true});
  const sesSec = h("select.ses-sec", {"aria-label": "Ses", onchange: async (e) => { if (await kaydet({ses: e.target.value})) dinlet(); }}, sesListesi());
  const gorunum = (alan, liste, ad) => secenekler(ad, liste, depo.al(alan, liste[0][0]), (v) => { depo.yaz(alan, v); window.temaUygula(); }, "satir");

  kok.replaceChildren(h("div.sayfa", h("header.sayfa-bas", h("h1", "Ayarlar")),
    bolum("tanisma", "Sen ve ben",
      h("div.cift", yaziAlani("ad", "Adın", {maxLength: 40}), yaziAlani("asistan_adi", "Benim adım", {maxLength: 24}),
        yaziAlani("hitap", "Hitap", {maxLength: 40, placeholder: "ör. kaptan, efendim"}, "Boş bırakırsan yalnız adını söylerim.")),
      h("div.alan", h("span.etiket", "Konuşma tarzım"), secenekler("Konuşma tarzı", USLUP, a.uslup, (v) => kaydet({uslup: v}), "uclu"))),
    bolum("ses", "Ses",
      satir("Cevapları sesli oku", "Yalnız bu cihaz için.", anahtar(cihaz.sesli, (v) => { depo.yaz("sesli", v ? "1" : "0"); }, "Cevapları sesli oku")),
      satir("Sesim", "Kendi ses dosyanı da ekleyebilirsin.", h("div.saat", sesSec, h("button.ikon.kucuk", {type: "button", title: "Dinle", "aria-label": "Sesi dinle", onclick: dinlet}, simge("oynat")), h("button.sade", {type: "button", onclick: sesEkle}, simge("arti"), "Ses ekle"))),
      satir("Konuşma hızı", "", h("div.kaydirma", h("small", "Yavaş"), hiz, h("small", "Hızlı")))),
    bolum("uyandirma", "Uyandırma",
      satir(`“${D.uyandirma || D.ad}” deyince uyan`, `Mikrofon bu cihazda açık kalır; ses yalnız ${D.yerel ? "bu bilgisayarda" : "kendi sunucunda"} işlenir.`, anahtar(cihaz.uyan, (v) => { depo.yaz("uyan", v ? "1" : ""); kulakKur(); }, "Seslenince uyan")),
      yaziAlani("uyandirma_sozu", "Uyandırma sözü", {maxLength: 24, placeholder: D.ad}, "Boş bırakırsan adımı kullanırım. Günlük konuşmada geçmeyen bir söz seç; yoksa olur olmaz uyanırım.")),
    bolum("rutin", "Gün içinde",
      saatAlani("sabah", "Sabah özeti", "Hatırlatmaları ve listeni sabah söylerim.", "08:30"),
      saatAlani("gece", "Gece kontrolü", "Açık kalan bir cihaz varsa haber veririm.", "23:30")),
    bolum("gorunum", "Görünüm",
      h("div.alan", h("span.etiket", "Tema"), gorunum("tema", [["sistem", "Cihazım gibi"], ["acik", "Açık"], ["koyu", "Koyu"]], "Tema")),
      h("div.alan", h("span.etiket", "Renk"), secenekler("Renk", RENK, a.renk, (v) => kaydet({renk: v}), "satir.renkler")),
      h("div.alan", h("span.etiket", "Yazı boyu"), gorunum("yazi", [["normal", "Normal"], ["buyuk", "Büyük"], ["cok", "Çok büyük"]], "Yazı boyu"))),
    bolum("beyin", "Dil modeli", h("div", {id: "ayar-beyin-ic"})),
    bolum("baglanti", "Bağlantı", satir(D.yerel ? "Bu bilgisayarda çalışıyorum" : "Kendi sunucunda çalışıyorum", D.sunucu, null),
      h("details", h("summary", D.yerel ? "Başka bir cihazdaki Çırak'a bağlan" : "Adresi ya da jetonu değiştir"), baglantiFormu(() => yay("git", "sohbet")), !D.yerel && uzak()),
      depo.al("server") && h("div.dugmeler", h("button.sade", {type: "button", onclick: async () => {
        if (await onayla("Bu cihazın bağlantısı unutulsun mu?", "Adres ve jeton bu cihazdan silinir. Çırak'taki bilgilerine dokunulmaz.", "Unut")) { ["server", "remote", "remote_elle", "token"].forEach((x) => depo.yaz(x, "")); location.reload(); }
      }}, "Bağlantıyı unut"))),
    bolum("hakkinda", "Hakkında",
      satir(`${D.ad} ${D.surum}`, "Açık kaynak, Apache 2.0 lisansı. İçini görebilir, değiştirebilir, paylaşabilirsin.", h("a.sade", {href: DEPO, target: "_blank", rel: "noopener"}, "Kaynak kodu")),
      D.yerel && !NATIVE && satir("Çırak'ı kapat", "Uyandırma sözü, hatırlatmalar ve sabah özeti, yeniden açana kadar çalışmaz.", h("button.sade", {type: "button", onclick: async () => {
        if (await onayla("Çırak kapansın mı?", "Yeniden açmak için Çırak simgesine ya da başlatma dosyasına çift tıkla.", "Kapat", false)) { await istek("/kapat", {yontem: "POST"}).catch(() => {}); window.close(); }
      }}, "Kapat")),
      satir("Tanıtım turu", "Neyin nerede olduğunu yeniden göstereyim.", h("button.sade", {type: "button", onclick: turBaslat}, "Turu başlat")),
      satir("Karşılama", "İlk açılıştaki adımları baştan geçersin. Hiçbir şey silinmez.", h("button.sade", {type: "button", onclick: karsilamaBaslat}, "Yeniden aç")))));
  beyinCiz();
}
function uzak() {
  const g = girdi("Dışarıdayken kullanılacak adres", D.uzak, {placeholder: "https://…", spellcheck: false}, "Evdeki adres cevap vermezse buna bağlanırım.");
  g.g.addEventListener("change", () => { depo.yaz("remote", g.g.value.trim()); depo.yaz("remote_elle", g.g.value.trim() ? "1" : ""); bildir("Kaydettim."); });
  return g.oge;
}

let sonBeyin = "";
function beyinCiz() {
  const ic = document.getElementById("ayar-beyin-ic"); if (!ic) return;
  sonBeyin = D.beyin + (B.k?.durum.asama ?? "");
  if (!D.yerel) { ic.replaceChildren(satir({hazir: "Hazır", aciliyor: "Açılıyor"}[D.beyin] ?? "Cevap vermiyor", "Model sunucunda çalışıyor; oradan değiştirilir.", null)); return; }
  if (!B.k) { ic.replaceChildren(h("p.aciklama", "Bakıyorum…")); beyinBak(); return; }
  const ad = B.k.secili === "kendi" ? B.k.dosya.split(/[\\/]/).pop() : B.k.topluluk ? B.k.topluluk.ad : B.k.beyinler.find((b) => b.id === B.k.secili)?.ad;
  const parca = [];
  if (kuruluyor() || ["hata", "aciliyor"].includes(B.k.durum.asama)) parca.push(ilerleme());
  else if (B.k.kurulu) parca.push(satir(ad, D.beyin === "hazir" ? "Hazır" : "Kapalı", null));
  const atif = B.k.kurulu && (B.k.topluluk ?? B.k.beyinler.find((b) => b.id === B.k.secili))?.atif;
  if (atif) parca.push(h("p.aciklama", atif.yazi + " — ", h("a", {href: atif.url, target: "_blank", rel: "noopener"}, atif.url.replace("https://", ""))));
  if (!kuruluyor()) parca.push(B.k.kurulu ? h("details", h("summary", "Modeli değiştir"), modelSecimi(null, "İndir ve geç")) : modelSecimi());
  parca.push(h("p.aciklama.yol", "Dosyaların yeri: ", h("code", B.k.veri)));
  ic.replaceChildren(...parca);
}

dinle("beyin", () => { if (D.beyin + (B.k?.durum.asama ?? "") !== sonBeyin) beyinCiz(); });
