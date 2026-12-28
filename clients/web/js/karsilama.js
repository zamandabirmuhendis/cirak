/* İlk karşılama ve bağlantı ekranı. Model arkada inerken tanışma sürer; hiçbir adım zorunlu değildir. */
import {D, NATIVE, PAKET, ayarYaz, baglan, baglantiCoz, bildir, cihaz, dene, depo, dinle, h, secenekler, simge, sunucuSec, yay} from "./cekirdek.js";
import {yuz} from "./yuz.js";
import {B, beyinBak, ilerleme, kuruluyor, modelSecimi} from "./beyin.js";
import {girdi} from "./form.js";
import {cihazSesiVar, soyle, sus} from "./ses.js";
import {kulakKur} from "./kulak.js";
import {cihazEkle, denemeEkle} from "./evim.js";
import {turBaslat} from "./tur.js";

const kap = document.getElementById("karsilama");
export const USLUP = [["samimi", "Samimi", "“Hallettim, ışık açık.”"], ["kisa", "Kısa", "“Açık.”"], ["resmi", "Resmî", "“Işığı açtım efendim.”"]];
let adimlar = [], sira = 0;

function goster(govde, {ilk = false} = {}) {
  kap.hidden = false; document.getElementById("uygulama").hidden = true;
  const sayi = adimlar.length;
  kap.replaceChildren(h("div.karsilama" + (ilk ? ".ilk" : ""), h("div.karsilama-yuz", yuz()),
    h("div.karsilama-kart", sayi > 1 && h("p.adim", `Adım ${sira + 1} / ${sayi}`), govde),
    kuruluyor() || ["aciliyor", "hata"].includes(B.k?.durum.asama) ? ilerleme() : null));
  kap.querySelector("h1")?.focus();
}
export function kapat() {
  kap.hidden = true; kap.replaceChildren(); adimlar = [];
  document.getElementById("uygulama").hidden = false;
}
export const acik = () => !kap.hidden;
const baslik = (yazi) => h("h1", {tabIndex: -1}, yazi);
const altDugmeler = (ileri, {yazi = "Devam", sonra} = {}) => h("div.dugmeler", sira > 0 && h("button.sade.solda", {type: "button", onclick: () => git(-1)}, "Geri"),
  sonra && h("button.sade", {type: "button", onclick: () => git(1)}, sonra), h("button.ana", {type: ileri ? "button" : "submit", onclick: ileri || null}, yazi));
function git(n) { sus(); sira = Math.max(0, Math.min(adimlar.length - 1, sira + n)); adimlar[sira](); }

// ---------- adımlar ----------
const modelsiz = () => D.yerel && !!B.k && !B.k.kurulu && !kuruluyor();   // "Şimdilik modelsiz" dendi
const merhaba = () => goster([baslik("Merhaba, ben Çırak"),
  h("p.buyuk", "Türkçe konuşan, kişisel asistanınım. Söylersin yaparım: ışığı açarım, hatırlatırım, hesaplarım, sohbet ederim."),
  h("ul.sozler", h("li", h("b", "Konuştukların sende kalır. "), D.yerel ? "Ben bu bilgisayarın içinde çalışırım, söylediklerini buluta göndermem." : "Ben kendi sunucunda çalışırım, söylediklerini buluta göndermem."),
    h("li", h("b", "Beni kendine göre kurarsın. "), "Adımı, konuşma tarzımı, sesimi ve becerilerimi değiştirebilirsin.")),
  altDugmeler(() => git(1), {yazi: "Tanışalım"})], {ilk: true});

function model() {
  if (!B.k) { goster([baslik("Bir bakayım…"), h("p", "Bilgisayarında nelerin hazır olduğuna bakıyorum.")]); beyinBak().then(() => adimlar[sira] === model && (B.k ? model() : git(1))); return; }
  const baslikAlan = [baslik("Sohbet edebilmem için bir dil modeli gerekiyor")];
  if (kuruluyor() || B.k.kurulu) {
    goster([baslik(B.k.kurulu ? "Dil modeli hazır" : "Dil modeli iniyor"), h("p", B.k.kurulu ? "Bu adım tamam, tanışmaya geçelim." : "Ben arkada indirirken biz tanışmaya devam edelim."), altDugmeler(() => git(1))]);
    return;
  }
  goster([...baslikAlan, h("p", "Bir kez iner, sonra internetsiz de çalışır. İnerken tanışmaya devam ederiz."), modelSecimi(() => git(1), "İndir ve kur",
      [h("button.sade.solda", {type: "button", onclick: () => git(-1)}, "Geri"), h("button.sade", {type: "button", onclick: () => git(1)}, "Şimdilik modelsiz")]),
    h("details", h("summary", "Başka bir cihazda kurulu Çırak'a bağlanacağım"), baglantiFormu())]);
}

function tanisma() {
  const a = D.ayarlar, ad = girdi("Sana nasıl sesleneyim?", a.ad, {maxLength: 40, placeholder: "Adın", autocomplete: "given-name"});
  const hitap = girdi("Bir hitap ister misin?", a.hitap, {maxLength: 40, placeholder: "ör. kaptan, efendim"}, "Boş bırakırsan yalnız adını söylerim.");
  const benim = girdi("Benim adım ne olsun?", a.asistan_adi, {maxLength: 24, required: true}, "Beni bu adla uyandırırsın. En az üç harf olsun.");
  let uslup = a.uslup; const hata = h("p.form-hata", {role: "alert"});
  goster(h("form", {onsubmit: async (e) => {
    e.preventDefault();
    try { await ayarYaz({ad: ad.g.value, hitap: hitap.g.value, asistan_adi: benim.g.value, uslup}); git(1); } catch (x) { hata.textContent = x.message; }
  }}, baslik("Tanışalım"), h("div.cift", ad.oge, benim.oge), h("div.alan", h("span.etiket", "Nasıl konuşayım?"), secenekler("Nasıl konuşayım?", USLUP, uslup, (v) => { uslup = v; }, "uclu")), hitap.oge, hata, altDugmeler(null, {sonra: "Atla"})));
}

function ses() {
  const uyar = !cihazSesiVar() && D.sesler.length < 2;
  goster([baslik("Sesle konuşalım mı?"),
    h("div.alan", h("span.etiket", "Cevaplarımı"), secenekler("Cevaplar", [["1", "Sesli oku", "Yazıyı da görürsün."], ["0", "Yalnız yaz", "Hiç ses çıkarmam."]], cihaz.sesli ? "1" : "0", (v) => { depo.yaz("sesli", v); if (v === "1") ornek(); else sus(); }, "ikili")),
    uyar && h("p.not-kutu", "Bu cihazda Türkçe bir ses bulamadım. Sistem ayarlarından Türkçe ses eklersen onu kullanırım; o zamana kadar yazarım."),
    h("div.alan", h("span.etiket", "Beni nasıl çağıracaksın?"), secenekler("Uyandırma", [["0", "Mikrofona dokunarak", "Mikrofon yalnız o an açılır."], ["1", `“${D.uyandirma || D.ad}” diyerek`, "Mikrofon açık kalır, ses yalnız " + (D.yerel ? "bu bilgisayarda" : "kendi sunucunda") + " işlenir."]],
      cihaz.uyan ? "1" : "0", (v) => { depo.yaz("uyan", v === "1" ? "1" : ""); kulakKur(); }, "ikili"),
      modelsiz() && h("small", "Seni duymam için gereken ses tanıma, dil modeliyle birlikte kurulur. O zamana kadar yazışırız.")),
    altDugmeler(() => git(1))]);
}
const ornek = () => soyle(`Merhaba${D.ayarlar.ad ? " " + D.ayarlar.ad : ""}, sesim böyle.`, {zorla: true});

function ev() {
  const n = D.cihazlar.length;
  goster([baslik("Evinde neleri yöneteyim?"), h("p", "Akıllı priz ve lamba, Home Assistant ya da kendi yaptığın bir devre olur. Sonra da ekleyebilirsin."),
    n > 0 && h("ul.eklenenler", D.cihazlar.map((c) => h("li", simge(c.tur), c.ad))),
    h("div.secim-liste", h("button.secim", {type: "button", onclick: cihazEkle}, h("div", h("b", "Cihaz ekle"), h("small", "Smart Life, Home Assistant ya da adresi olan bir cihaz")), simge("ileri")),
      !n && h("button.secim", {type: "button", onclick: denemeEkle}, h("div", h("b", "Cihazım yok, denemek istiyorum"), h("small", "İki sanal cihaz eklerim; ışığı aç deyip görebilirsin.")), simge("ileri"))),
    altDugmeler(() => git(1), {yazi: n ? "Devam" : "Şimdilik geç"})]);
}
dinle("durum", () => { if (acik() && adimlar[sira] === ev && !document.querySelector("dialog[open]") && kap.querySelectorAll(".eklenenler li").length !== D.cihazlar.length) ev(); });

function hazir() {
  const bitir = async (tur) => { if (await dene(() => ayarYaz({tanisildi: true}))) { kapat(); yay("git", "sohbet"); if (tur) turBaslat(); } };
  goster([baslik(D.ayarlar.ad ? `Hazırım ${D.ayarlar.ad}` : "Hazırım"),
    h("p", modelsiz() ? "Şimdilik modelsizim: ev, hesap, liste ve hatırlatma işlerini yaparım. Sohbet etmek istersen modeli Ayarlar'dan kurarsın." : D.beyin === "hazir" || !D.yerel ? "İstersen önce neyin nerede olduğunu göstereyim; bir dakika sürmez." : "Dil modeli arkada hazırlanıyor. O gelene kadar ev, hesap, liste ve hatırlatma işlerini yaparım."),
    h("div.dugmeler", h("button.sade.solda", {type: "button", onclick: () => git(-1)}, "Geri"), h("button.sade", {type: "button", onclick: () => bitir(false)}, "Kendim keşfederim"), h("button.ana", {type: "button", onclick: () => bitir(true)}, "Bana etrafı göster"))]);
}
export function karsilamaBaslat() {
  adimlar = [merhaba, ...D.yerel ? [model] : [], tanisma, ses, ev, hazir]; sira = 0;
  merhaba();
}
dinle("beyin", () => { if (!acik() || !adimlar.length) return;
  const k = kap.querySelector(".karsilama"); if (k && kuruluyor() && !k.querySelector(".ilerleme")) k.append(ilerleme()); });

// ---------- bağlantı ----------
export function baglantiFormu(bitti) {
  const adres = girdi("Bağlantı ya da adres", sessizAdres(), {placeholder: "http://cirak.local:8100", spellcheck: false, inputMode: "url", required: true}, "Sunucuyu kurarken çıkan eşleştirme bağlantısını olduğu gibi yapıştırabilirsin.");
  const jeton = girdi("Eşleştirme jetonu", "", {type: "password", spellcheck: false, placeholder: D.jeton ? "Kayıtlı, değiştirmek için yaz" : ""});
  const hata = h("p.form-hata", {role: "alert"});
  adres.g.addEventListener("input", () => { const c = baglantiCoz(adres.g.value); if (c) { adres.g.value = c.adres; jeton.g.value = c.jeton; } });
  return h("form", {onsubmit: async (e) => {
    e.preventDefault(); hata.textContent = "";
    let a = adres.g.value.trim(); if (!/^https?:\/\//.test(a)) a = "http://" + a;
    const d = e.submitter; if (d) d.disabled = true;
    const oldu = await sunucuSec(a, jeton.g.value || D.jeton);
    if (d) d.disabled = false;
    if (oldu) { bildir("Bağlandım."); bitti?.(); }
    else hata.textContent = D.durum === "jeton" ? "Sunucuyu buldum ama jeton tutmadı. Eşleştirme bağlantısını yeniden kopyala." : "Bu adreste Çırak'ı bulamadım. Sunucu açık mı, aynı ağda mısınız?";
  }}, adres.oge, jeton.oge, hata, h("div.dugmeler", h("button.ana", {type: "submit"}, "Bağlan")));
}
const sessizAdres = () => D.yerel ? "" : D.ev;
export function baglantiEkrani() {
  adimlar = []; sira = 0;
  if (D.durum === "jeton") {
    goster([baslik("Bu cihazı tanımıyorum"), h("p", "Çırak'ı kurduğun cihazda eşleştirme bağlantısını aç ve buraya yapıştır. Bunu bir kez yaparsın."), h("pre", "python -m cirak.pair"), baglantiFormu()], {ilk: true});
    return;
  }
  if (PAKET && (!D.ev || D.ev.includes("//127.0.0.1"))) {
    goster([baslik("Uyanıyorum"), h("p", "Birkaç saniye sürer. İlk açılışta biraz daha uzun olabilir."), h("progress", {"aria-label": "Açılıyor"}),
      h("details", h("summary", "Çırak başka bir cihazda kurulu"), baglantiFormu())], {ilk: true});
    return;
  }
  goster([baslik(D.ev ? "Çırak'a ulaşamıyorum" : "Beni nerede çalıştırdın?"),
    h("p", D.ev ? `${D.ev} cevap vermiyor. Açılmasını bekliyorum; açılınca kendiliğinden bağlanırım.` : "Bu pencere benim yüzüm. Beynim bu bilgisayarda ya da evindeki bir cihazda çalışır."),
    NATIVE && h("div.not-kutu", h("b", "Bu bilgisayarda: "), "indirdiğin klasördeki baslat.command dosyasını aç. Açılınca seni bulurum."),
    h("details", {open: !!D.ev && !NATIVE}, h("summary", "Başka bir cihazda kurulu"), baglantiFormu()),
    h("div.dugmeler", h("button.sade", {type: "button", onclick: () => baglan()}, "Yeniden dene"))], {ilk: true});
}
