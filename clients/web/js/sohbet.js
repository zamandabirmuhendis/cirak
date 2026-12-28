/* Sohbet ekranı: yüz, konuşma ve yazma kutusu. */
import {D, NATIVE, bildir, buyukBas, cihaz, dene, dinle, h, istek, native, simge, yay, yenile, zaman} from "./cekirdek.js";
import {halAl, halYaz, yuz} from "./yuz.js";
import {konusmaBitince, konusuyor, sesiAc, soyle, sus, sahneSesi} from "./ses.js";
import {dinlemeyeBasla, dinlemeyiBitir, gizlilik, mesgulYaz} from "./kulak.js";
import {cihazDugmesi} from "./evim.js";

const ORNEK = ["Neler yapabilirsin?", "125 çarpı 48 kaç?", "Alışveriş listesine süt ekle", "Yarın 9'da beni uyar: fatura"];
let kok, akis, giris, gonder, mesgul = false;

export function kur(k) {
  kok = k;
  akis = h("div.akis", {role: "log", "aria-live": "polite"});
  giris = h("input", {type: "text", placeholder: "Yaz ya da mikrofona dokun", "aria-label": "Mesajın", autocomplete: "off", enterKeyHint: "send", maxLength: 1000});
  gonder = h("button.ikon.gonder", {type: "submit", title: "Gönder", "aria-label": "Gönder", hidden: true}, simge("gonder"));
  const mik = h("button.ikon.mikrofon", {type: "button", title: "Konuş", "aria-label": "Konuş", "data-tur": "mikrofon"}, simge("mikrofon"));
  let basildi = 0;
  mik.addEventListener("pointerdown", () => { basildi = Date.now(); if (halAl() === "dinliyor") { basildi = 0; dinlemeyiBitir(); } else dinlemeyeBasla(); });
  mik.addEventListener("pointerup", () => { if (basildi && Date.now() - basildi > 600) dinlemeyiBitir(); });  // basılı tuttuysa bırakınca biter
  mik.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); if (!e.repeat) halAl() === "dinliyor" ? dinlemeyiBitir() : dinlemeyeBasla(); } });
  giris.addEventListener("input", () => { gonder.hidden = !giris.value.trim(); });
  const form = h("form.yazma", {onsubmit: (e) => { e.preventDefault(); sesiAc(); const m = giris.value; if (sor(m)) { giris.value = ""; gonder.hidden = true; } }}, giris, gonder, mik);
  const yuzDugme = h("button.yuz-dugme", {type: "button", title: "Dokun ve konuş", "aria-label": "Dokun ve konuş", onclick: () => {
    if (halAl() === "dinliyor") dinlemeyiBitir(); else if (konusuyor()) sus(); else if (cihaz.gizli) gizlilik(false); else dinlemeyeBasla();
  }}, yuz());
  const gizli = h("button.ikon.gizli-dugme", {type: "button", title: "Gizlilik modu", "aria-label": "Gizlilik modu", "data-tur": "gizlilik", "aria-pressed": "false", onclick: () => gizlilik(!cihaz.gizli)}, simge("gizli"));
  const yeni = h("button.ikon.yeni-dugme", {type: "button", title: "Yeni sohbet", "aria-label": "Yeni sohbet", onclick: () => dene(async () => {
    await istek("/chat", {yontem: "DELETE"}); sus(); akis.replaceChildren(); kok.querySelector(".sohbet").classList.remove("konusma"); bosCiz();
  })}, simge("bastan"));
  dinle("gizlilik", (a) => { gizli.setAttribute("aria-pressed", String(a)); });
  kok.append(h("div.sohbet",
    h("section.sahne", {"aria-label": "Durum"}, yuzDugme, h("div.sahne-yazi", h("h1", {id: "selam"}), h("p", {"data-hal-yazisi": "", role: "status"}, "Buradayım")), yeni, gizli),
    h("div.uyari-seridi", {id: "seritler"}), akis, form),
    h("aside.yan", {id: "yan", "aria-label": "Evin özeti"}));
  bosCiz(); yanCiz();
}
export const odakla = () => { if (matchMedia("(hover: hover)").matches) giris?.focus(); };

function selam() {
  const s = new Date().getHours(), v = s < 5 ? "İyi geceler" : s < 11 ? "Günaydın" : s < 18 ? "Merhaba" : "İyi akşamlar";
  return D.ayarlar.ad ? `${v} ${D.ayarlar.ad}` : v;
}
function bosCiz() {
  if (akis.querySelector(".mesaj")) return;
  const cihazli = D.cihazlar.length ? ["Neler açık?", "Hepsini kapat"] : [];
  akis.replaceChildren(h("div.bos", h("p", "Bana yazabilir ya da mikrofona dokunup söyleyebilirsin. Mesela:"),
    h("div.oneriler", [...cihazli, ...ORNEK].slice(0, 5).map((o) => h("button.oneri", {type: "button", onclick: () => sor(o)}, o)))));
}
export function tazele() {
  if (!kok) return;
  document.getElementById("selam").textContent = selam();
  bosCiz(); yanCiz();
}

function mesaj(kim, yazi = "") {
  akis.querySelector(".bos")?.remove();
  const e = h("div.mesaj." + kim, yazi);
  akis.append(e);
  while (akis.children.length > 120) akis.firstChild.remove();
  kok.querySelector(".sohbet").classList.add("konusma");
  akis.scrollTop = akis.scrollHeight;
  return e;
}

/** Bir cümleyi Çırak'a sorar. Sesli okuma açıksa cevabı cümle cümle söyler. */
export function sor(soz, {sessiz = false} = {}) {
  soz = (soz || "").trim();
  if (!soz) return false;
  if (mesgul) { bildir("Bir saniye, öncekini bitireyim."); return false; }
  if (D.durum !== "bagli") { bildir("Şu an bağlı değilim. Bağlanınca yeniden dene.", "hata"); return false; }
  _sor(soz, sessiz);
  return true;
}
async function _sor(soz, sessiz) {
  mesgul = true; sus(); mesgulYaz(true);
  mesaj("sen", soz);
  const kutu = mesaj("cirak.bekliyor"); halYaz("dusunuyor");
  let yazi = "", kalan = "", son = null;
  const oku = (t) => { if (!sessiz) soyle(t); };
  try {
    const r = await istek("/chat/stream", {yontem: "POST", govde: {message: soz}, ham: true});
    const rd = r.body.getReader(), coz = new TextDecoder(); let tampon = "";
    for (;;) {
      const {value, done} = await rd.read();
      if (done) break;
      tampon += coz.decode(value, {stream: true});
      for (let i; (i = tampon.indexOf("\n")) >= 0;) {
        const o = JSON.parse(tampon.slice(0, i)); tampon = tampon.slice(i + 1);
        if (o.t === "delta") {
          kutu.classList.remove("bekliyor");
          yazi += o.text; kalan += o.text; kutu.textContent = yazi; akis.scrollTop = akis.scrollHeight;
          const m = kalan.match(/^([\s\S]*?[^\d\s][.!?…]+)\s/);  // cümle bitti: ötekini beklemeden söyle ("3. sınıf" bölünmez)
          if (m) { oku(m[1]); kalan = kalan.slice(m[0].length); }
        } else if (o.t === "done") son = o;
        else if (o.t === "error") throw new Error(o.text);
      }
    }
    oku(kalan);
    if (son?.sahne) sahneBitir(son.sahne);
    if (son?.arac || son?.modelsiz) yenile().catch(() => {});
  } catch (e) {
    kutu.classList.remove("bekliyor"); kutu.classList.add("sorun");
    kutu.textContent = yazi ? yazi + " …" : e.message || "Bağlantı koptu, yeniden dener misin?";
  } finally {
    mesgul = false; mesgulYaz(false);
    if (halAl() === "dusunuyor" && !konusuyor()) halYaz("hazir");
  }
}

// ---------- sahneler ----------
async function sahneBitir({id, ad, sozler = [], istemci = [], muzik, cihaz_sonra: sonra, sifirla}) {
  if (muzik) sahneSesi(id);
  for (const x of sozler) { mesaj("cirak", x); soyle(x, {ara: 700}); }
  if (istemci.length) NATIVE ? native("scene", {name: id, actions: istemci}) : tarayiciIsleri(istemci);
  if (sonra) { await konusmaBitince(); await istek(`/scene/${id}/devices`, {yontem: "POST"}).catch(() => {}); yenile().catch(() => {}); }
  if (sifirla) akis.append(h("div.ayrac", "Yeni sohbet"));
}
export async function sahneBaslat(id, ad) {
  try {
    const r = await istek(`/scene/${id}/run`, {yontem: "POST"});
    sus(); yay("git", "sohbet");
    mesaj("sen", ad);
    const [ilk, ...kalan] = r.sozler;
    mesaj("cirak", ilk); soyle(ilk);
    const olmayan = Object.keys(r.hatalar || {});
    if (olmayan.length) bildir(olmayan.join(", ") + " cevap vermedi.", "hata");
    await sahneBitir({...r, sozler: kalan}); yenile().catch(() => {});
  } catch (e) { bildir(e.message, "hata"); }
}
function tarayiciIsleri(isler) {
  for (const i of isler) {
    if (i === "tam_ekran") document.documentElement.requestFullscreen?.().catch(() => {});
    if (i === "parlaklik_min") document.body.classList.add("los");
    if (i === "parlaklik_max") document.body.classList.remove("los");
  }
}
document.addEventListener("pointerdown", () => document.body.classList.remove("los"));

// ---------- geniş ekranda sağ sütun ----------
function yanCiz() {
  const y = document.getElementById("yan");
  if (!y) return;
  const parca = [];
  parca.push(h("section", h("h2", "Evim"), D.cihazlar.length ? h("div.yan-cihazlar", D.cihazlar.slice(0, 8).map(cihazDugmesi))
    : h("div.yan-bos", h("p", "Henüz cihaz yok. Bir priz ya da lamba eklersen buradan da yönetirsin."), h("button.sade", {type: "button", onclick: () => yay("git", "evim")}, "Cihaz ekle"))));
  if (D.sahneler.length) parca.push(h("section", h("h2", "Sahneler"), h("div.oneriler", D.sahneler.slice(0, 5).map((s) => h("button.oneri", {type: "button", onclick: () => sahneBaslat(s.id, s.ad)}, s.ad)))));
  if (D.hatirlatmalar.length) parca.push(h("section", h("h2", "Hatırlatmalar"), h("ul.duz", D.hatirlatmalar.slice(0, 4).map((r) => h("li", h("b", buyukBas(r.text)), h("small", zaman(r.due_at)))))));
  y.replaceChildren(...parca);
}
let eski = "";
dinle("durum", () => { const y = JSON.stringify([D.cihazlar, D.hatirlatmalar]); if (y !== eski) { eski = y; yanCiz(); } });
dinle("veri", tazele);
dinle("ayar", tazele);
dinle("sahneler", tazele);
dinle("soz", (t) => { yay("git", "sohbet"); sor(t); });
dinle("alkis", () => { const s = D.sahneler.find((x) => x.alkis); if (s) sahneBaslat(s.id, s.ad); });
dinle("bildirim", (b) => {
  const yazi = b.kind === "hatirlatma" ? `Hatırlatma: ${b.text}` : b.text;
  mesaj("cirak.haber", yazi); bildir(yazi); soyle(yazi); native("notify", {text: yazi});
});
