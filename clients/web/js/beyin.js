/* Dil modeli: bilgisayarda ilk kurulum, ilerleme ve model seçimi. Jetson'da kurulum yoktur, yalnız durum gösterilir. */
import {D, dene, dinle, gb, h, istek, kimlik, secenekler, simge, yay} from "./cekirdek.js";

export const B = {k: null};   // GET /kurulum'un son cevabı
let t = 0;

async function bak() {
  clearTimeout(t);
  let ara = 15000;
  try {
    if (D.durum === "bagli") {
      if (D.yerel) {
        B.k = await istek("/kurulum");
        const a = B.k.durum.asama;
        D.beyin = a === "hazir" ? "hazir" : a === "aciliyor" ? "aciliyor" : B.k.kurulu ? "kapali" : "kurulu_degil";
        if (a === "kuruluyor" || a === "aciliyor") ara = 1200;
      } else D.beyin = (await istek("/system")).beyin;
      yay("beyin");
    }
  } catch { /* bağlantı döngüsü ilgilenir */ }
  t = setTimeout(bak, ara);
}
dinle("baglanti", (d) => { if (d === "bagli") bak(); });
export const beyinBak = bak;

export const kuruluyor = () => B.k?.durum.asama === "kuruluyor";
/** İlerleme çubuğu; indirme sürdükçe kendini yeniler. */
export function ilerleme() {
  const cubuk = h("progress", {max: 1, value: 0, "aria-label": "Kurulum ilerlemesi"}), yazi = h("p.ilerleme-yazi", {role: "status"});
  const dur = h("button.sade.kucuk", {type: "button", onclick: () => dene(async () => { await istek("/kurulum/dur", {yontem: "POST"}); await bak(); })}, "Durdur");
  const kutu = h("div.ilerleme", h("div", yazi, cubuk), dur);
  const ciz = () => {
    const d = B.k?.durum; if (!d) return;
    const pay = d.toplam ? d.inen / d.toplam : 0, iniyor = d.asama === "kuruluyor" && d.inen < d.toplam;
    if (iniyor) cubuk.value = pay; else cubuk.removeAttribute("value");
    cubuk.hidden = !["kuruluyor", "aciliyor"].includes(d.asama);
    dur.hidden = d.asama !== "kuruluyor";
    kutu.classList.toggle("sorun", d.asama === "hata");
    yazi.textContent = d.asama === "hata" ? d.hata : d.asama === "hazir" ? "Model hazır, sohbet edebiliriz." : d.asama === "aciliyor" ? "Model açılıyor…"
      : iniyor ? `${d.yazi}: ${gb(d.inen)} / ${gb(d.toplam)}` : d.yazi;
  };
  ciz();
  dinle("beyin", () => { if (kutu.isConnected) ciz(); });
  return kutu;
}

const sayi = (n) => n >= 1000 ? Math.round(n / 1000).toLocaleString("tr-TR") + " bin" : String(n);
const disBag = (url, yazi) => h("a", {href: url, target: "_blank", rel: "noopener"}, yazi);
const atifYaz = (a) => a && h("p.aciklama", a.yazi + " — ", disBag(a.url, a.url.replace("https://", "")));
const SEKME = [["oneri", "Önerilen"], ["hazir", "Hazır modeller"], ["kendi", "Kendi dosyam"]];
const GRUP = [["bilge", "Bilge modelleri"], ["qwen", "Qwen"], ["turkce", "Türkçe"]];

/** Model seçme formu. basladi: kurulum başlayınca çağrılır; ekDugmeler aynı satıra girer. */
export function modelSecimi(basladi, dugme = "İndir ve kur", ekDugmeler = null) {
  const k = B.k, ad = kimlik();
  let sekme = k.secili === "hf" ? "hazir" : k.secili === "kendi" ? "kendi" : "oneri";
  let oneri = k.beyinler.some((b) => b.id === k.secili) ? k.secili : k.onerilen, topluluk = k.topluluk ? {...k.topluluk, bayt: 0} : null;
  const git = h("button.ana", {type: "submit"}), hata = h("p.form-hata", {role: "alert"}), ic = h("div.model-ic");
  const yol = h("input", {type: "text", value: k.dosya, placeholder: "/Users/…/model.gguf", autocomplete: "off", spellcheck: false, "aria-label": "Model dosyasının yolu"});

  const secim = () => sekme === "oneri" ? {beyin: oneri} : sekme === "kendi" ? {beyin: "kendi", dosya: yol.value} : {beyin: "hf", depo: topluluk?.depo, dosya: topluluk?.dosya};
  const dugmeYaz = () => {
    const s = secim(), ayni = k.kurulu && k.secili === s.beyin && (s.beyin !== "hf" || k.topluluk?.dosya === s.dosya && k.topluluk?.depo === s.depo) && s.beyin !== "kendi";
    const bayt = k.ortak_bayt + (sekme === "oneri" ? k.beyinler.find((b) => b.id === oneri)?.bayt ?? 0 : sekme === "hazir" ? topluluk?.bayt ?? 0 : 0);
    git.textContent = ayni ? "Yeniden aç" : bayt && !(sekme === "hazir" && !topluluk) ? `${dugme} (${gb(bayt)})` : sekme === "hazir" ? "Önce bir model seç" : "Kullan";
    git.disabled = sekme === "hazir" && !topluluk;
  };
  const satir = (deger, secili, degis, baslik, aciklama, alt) => h("label.secenek", h("input", {type: "radio", name: ad + sekme, value: deger, checked: secili, onchange: degis}),
    h("span", h("b", baslik), aciklama && h("small", aciklama), alt && h("small.alt", alt)));

  function onerilen() {
    const atif = h("div"), sec = (id) => { oneri = id; atif.replaceChildren(...[atifYaz(k.beyinler.find((b) => b.id === id)?.atif)].filter(Boolean)); dugmeYaz(); };
    ic.replaceChildren(h("div.secenekler.dikey", {role: "radiogroup", "aria-label": "Önerilen modeller"},
      k.beyinler.map((b) => satir(b.id, b.id === oneri, () => sec(b.id), b.ad, b.aciklama, `${gb(b.bayt)} · ${b.lisans} · en az ${b.en_az_gb} GB bellek`))), atif);
    sec(oneri);
  }

  function hazir() {
    const liste = h("div.model-liste", {"aria-live": "polite"}), kutu = h("input", {type: "search", placeholder: "Başka bir model ara", "aria-label": "Model ara", maxLength: 60});
    let sira = 0; const grup = "bilge";
    const getir = async (param) => {
      const bu = ++sira; topluluk = null; dugmeYaz();
      liste.replaceChildren(h("p.aciklama", "Hugging Face'e bakıyorum…"));
      try {
        const l = await istek("/modeller?" + new URLSearchParams(param)); if (bu !== sira) return;
        liste.replaceChildren(l.length ? h("div.secenekler.dikey", {role: "radiogroup", "aria-label": "Hazır modeller"}, l.map((m) => {
          const yer = h("div.model-ayrinti", {hidden: true});
          const e = satir(m.depo, false, () => sec(m, yer), m.ad, `${m.yazan} yayımladı · ${sayi(m.indirme)} indirme`, m.lisans);
          return h("div.model-kart", e, yer);
        })) : h("p.aciklama", "Lisansı serbest kullanıma açık bir model bulamadım. Başka bir söz dene."));
      } catch (x) { if (bu === sira) liste.replaceChildren(h("p.form-hata", {role: "alert"}, x.message), h("button.sade.kucuk", {type: "button", onclick: () => getir(param)}, "Yeniden dene")); }
    };
    async function sec(m, yer) {
      liste.querySelectorAll(".model-ayrinti").forEach((x) => { x.hidden = x !== yer; });
      topluluk = null; dugmeYaz(); hata.textContent = "";
      yer.replaceChildren(h("p.aciklama", "Boyutuna bakıyorum…"));
      try {
        const a = await istek("/modeller/" + m.depo); if (yer.hidden) return;
        const boy = (f) => { topluluk = {depo: a.depo, dosya: f.dosya, bayt: f.bayt}; dugmeYaz(); };
        yer.replaceChildren(...[a.dosyalar.length > 1 ? h("label.alan", h("span.etiket", "Boyut"), h("select", {onchange: (e) => boy(a.dosyalar[e.target.selectedIndex])},
          a.dosyalar.map((f, i) => h("option", `${gb(f.bayt)} · en az ${f.en_az_gb} GB bellek${i ? "" : " (önerilen)"}`)))) : h("p", `${gb(a.dosyalar[0].bayt)} · en az ${a.dosyalar[0].en_az_gb} GB bellek`),
          h("p.aciklama", a.temel && `Temeli: ${a.temel}. `, disBag(a.sayfa, "Modelin sayfası")), atifYaz(a.atif)].filter(Boolean));
        boy(a.dosyalar[0]);
      } catch (x) { if (!yer.hidden) yer.replaceChildren(h("p.form-hata", {role: "alert"}, x.message)); }
    }
    kutu.addEventListener("keydown", (e) => { if (e.key === "Enter") { e.preventDefault(); if (kutu.value.trim()) getir({ara: kutu.value}); } });
    ic.replaceChildren(h("p.aciklama", "İnsanların Hugging Face'te paylaştığı modeller. Yenisi yayımlandıkça burada görünür. Yalnız lisansı serbest kullanıma açık olanlar listelenir."),
      secenekler("Model grubu", GRUP, grup, (g) => { kutu.value = ""; getir({grup: g}); }, "satir.kucuk"), kutu, liste);
    getir({grup});
  }

  function kendi() {
    ic.replaceChildren(h("div.alan.yol-alani", h("span.etiket", "Dosyanın yolu"), yol, h("small", "llama.cpp'nin açabildiği her .gguf dosyası olur. Mac'te dosyayı seçip ⌥⌘C ile, Windows'ta Shift ile sağ tıklayıp Yol olarak kopyala diyerek yolunu alırsın.")));
  }
  const ciz = () => { hata.textContent = ""; ({oneri: onerilen, hazir, kendi})[sekme](); dugmeYaz(); };

  const form = h("form.model-secimi", {onsubmit: async (e) => {
    e.preventDefault(); hata.textContent = ""; git.disabled = true;
    try { await istek("/kurulum", {yontem: "POST", govde: secim()}); await bak(); basladi?.(); }
    catch (x) { hata.textContent = x.message; } finally { git.disabled = false; }
  }}, k.engel && h("p.form-hata", k.engel), secenekler("Model nereden gelsin?", SEKME, sekme, (s) => { sekme = s; ciz(); }, "satir.sekme"),
    ic, hata, h("div.dugmeler", ekDugmeler, git));
  ciz();
  return form;
}

/** Sohbetin üstündeki şerit: model yoksa ne yapılabileceğini söyler. */
export function serit() {
  const kap = document.getElementById("seritler"); if (!kap) return;
  const a = B.k?.durum.asama, cocuk = [];
  if (kuruluyor() || a === "hata" && D.beyin !== "hazir") cocuk.push(h("div.serit", ilerleme(), a === "hata" && h("button.sade.kucuk", {type: "button", onclick: () => yay("git", "ayarlar")}, "Ayarlar'a git")));
  else if (D.beyin === "aciliyor") cocuk.push(h("div.serit", h("p", "Dil modeli açılıyor, birazdan sohbet edebiliriz.")));
  else if (D.beyin === "kurulu_degil") cocuk.push(h("div.serit", h("p", "Şimdilik yalnız hazır işleri yapıyorum: ev, hesap, liste, hatırlatma. Sohbet için bir dil modeli gerekiyor."),
    h("button.sade.kucuk", {type: "button", onclick: () => yay("git", "ayarlar")}, "Modeli kur")));
  else if (D.beyin === "kapali") cocuk.push(h("div.serit", h("p", D.yerel ? "Dil modeli kapalı." : "Dil modeli cevap vermiyor. Işık, hesap ve hatırlatma yine çalışır."),
    D.yerel && B.k && h("button.sade.kucuk", {type: "button", onclick: () => dene(async () => { await istek("/kurulum", {yontem: "POST", govde: {beyin: B.k.secili, dosya: B.k.topluluk?.dosya ?? B.k.dosya, depo: B.k.topluluk?.depo}}); await bak(); })}, simge("oynat"), "Aç")));
  kap.replaceChildren(...cocuk);
}
let son = "";
dinle("beyin", () => { const y = D.beyin + (B.k?.durum.asama ?? ""); if (y !== son) { son = y; serit(); } });
