/* Dil modeli: bilgisayarda ilk kurulum, ilerleme ve model seçimi. Jetson'da kurulum yoktur, yalnız durum gösterilir. */
import {D, dene, dinle, gb, h, istek, kimlik, simge, yay} from "./cekirdek.js";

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

/** Model seçme formu. basladi: kurulum başlayınca çağrılır; ekDugmeler aynı satıra girer. */
export function modelSecimi(basladi, dugme = "İndir ve kur", ekDugmeler = null) {
  const k = B.k, ad = kimlik();
  let secili = k.secili || k.onerilen;
  const yol = h("input", {type: "text", value: k.dosya, placeholder: "/Users/…/model.gguf", autocomplete: "off", spellcheck: false, "aria-label": "Model dosyasının yolu"});
  const yolAlani = h("div.alan.yol-alani", yol, h("small", "llama.cpp'nin açabildiği her .gguf dosyası olur. Mac'te dosyayı seçip ⌥⌘C ile yolunu kopyalayabilirsin."));
  const git = h("button.ana", {type: "submit"}), hata = h("p.form-hata", {role: "alert"});
  const ciz = () => {
    yolAlani.hidden = secili !== "kendi";
    const b = k.beyinler.find((x) => x.id === secili), bayt = k.ortak_bayt + (b?.bayt ?? 0);
    git.textContent = k.kurulu && k.secili === secili && secili !== "kendi" ? "Yeniden aç" : bayt ? `${dugme} (${gb(bayt)})` : "Kullan";
  };
  const satir = (id, baslik, aciklama, alt) => h("label.secenek", h("input", {type: "radio", name: ad, value: id, checked: id === secili, onchange: () => { secili = id; ciz(); }}),
    h("span", h("b", baslik), h("small", aciklama), alt && h("small.alt", alt)));
  const form = h("form.model-secimi", {onsubmit: async (e) => {
    e.preventDefault(); hata.textContent = ""; git.disabled = true;
    try { await istek("/kurulum", {yontem: "POST", govde: {beyin: secili, dosya: yol.value}}); await bak(); basladi?.(); }
    catch (x) { hata.textContent = x.message; } finally { git.disabled = false; }
  }}, k.engel && h("p.form-hata", k.engel),
    h("div.secenekler.dikey", {role: "radiogroup", "aria-label": "Dil modeli"},
      k.beyinler.map((b) => satir(b.id, b.ad, b.aciklama, `${gb(b.bayt)} · ${b.lisans} · en az ${b.en_az_gb} GB bellek`)),
      satir("kendi", "Kendi modelim", "Bilgisayarındaki bir .gguf dosyasını kullan.")),
    k.beyinler.filter((b) => b.atif).map((b) => h("p.aciklama", {"data-atif": b.id}, `${b.ad}: ${b.atif.yazi} — `, h("a", {href: b.atif.url, target: "_blank", rel: "noopener"}, b.atif.url.replace("https://", "")))),
    yolAlani, hata, h("div.dugmeler", ekDugmeler, git));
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
    D.yerel && B.k && h("button.sade.kucuk", {type: "button", onclick: () => dene(async () => { await istek("/kurulum", {yontem: "POST", govde: {beyin: B.k.secili, dosya: B.k.dosya}}); await bak(); })}, simge("oynat"), "Aç")));
  kap.replaceChildren(...cocuk);
}
let son = "";
dinle("beyin", () => { const y = D.beyin + (B.k?.durum.asama ?? ""); if (y !== son) { son = y; serit(); } });
