/* Ortak parçalar: sunucuya bağlanma, cihazdaki tercihler, küçük arayüz yardımcıları.
   Derleme yoktur; dosyalar tarayıcıda olduğu gibi çalışır. */

// Mac uygulamasının içindeysek yerel köprü (clients/macos/Sources/main.swift)
export const NATIVE = window.webkit?.messageHandlers?.cirak ?? null;
export const native = (cmd, ek = {}) => NATIVE?.postMessage({cmd, ...ek});

// ---------- olaylar ----------
const hat = new EventTarget();
export const yay = (ad, d) => hat.dispatchEvent(new CustomEvent(ad, {detail: d}));
export const dinle = (ad, f) => hat.addEventListener(ad, (e) => f(e.detail));

// ---------- bu cihazdaki tercihler (sunucuya gitmez) ----------
export const depo = {
  al: (k, yoksa = "") => { try { return localStorage.getItem("cirak." + k) ?? yoksa; } catch { return yoksa; } },
  yaz: (k, v) => { try { v === "" || v == null ? localStorage.removeItem("cirak." + k) : localStorage.setItem("cirak." + k, v); } catch { /* gizli pencere */ } },
};
export const cihaz = {
  get sesli() { return depo.al("sesli", "1") === "1"; },
  get uyan() { return depo.al("uyan", "0") === "1"; },     // mikrofon sürekli açık olacağı için istenmeden açılmaz
  get tema() { return depo.al("tema", "sistem"); },
  get yazi() { return depo.al("yazi", "normal"); },
  gizli: false,                                             // gizlilik modu: mikrofon ve ses kapalı
};

// ---------- sunucu ----------
const adres = new URLSearchParams(location.search), kare = new URLSearchParams(location.hash.slice(1));
if (kare.get("token")) { depo.yaz("token", kare.get("token")); history.replaceState(null, "", location.pathname); }
if (adres.get("server")) depo.yaz("server", adres.get("server"));
const temizAdres = (s) => s.trim().replace(/\/app\/?.*$/, "").replace(/\/+$/, "");
// 47800: Mac uygulamasının içindeki küçük arayüz sunucusu; orada API yoktur. Onun dışında sayfayı veren sunucu Çırak'ın kendisidir.
export const sayfaSunucudan = location.protocol.startsWith("http") && location.port !== "47800";
const MAC_YEREL = "http://127.0.0.1:8100";
/** Mac kurulum dosyasıyla gelen uygulama: sunucu içindedir ve birkaç saniyede açılır. */
export const PAKET = !!NATIVE && adres.get("paket") === "1";

export const D = {           // açılışta sunucudan gelen her şey
  durum: "baglaniyor",       // baglaniyor | bagli | yok | jeton
  etkin: "", yerel: false, surum: "", ayarlar: {}, cihazlar: [], sahneler: [], sesler: [], hatirlatmalar: [], beyin: "",
  get ev() { return temizAdres(depo.al("server") || (sayfaSunucudan ? location.origin : "")); },
  get uzak() { return temizAdres(depo.al("remote")); },
  get sunucu() { return this.etkin || this.ev; },
  get jeton() { return depo.al("token"); },
  get ad() { return this.ayarlar.asistan_adi || "Çırak"; },
};

export class Hata extends Error { constructor(m, kod) { super(m); this.kod = kod; } }

/** govde: JSON olarak gider. dosya: olduğu gibi gider (ses, müzik). */
export async function istek(yol, {yontem = "GET", govde, dosya, ham = false, sinyal} = {}) {
  const baslik = {};
  if (D.jeton) baslik.Authorization = "Bearer " + D.jeton;
  if (govde !== undefined) baslik["Content-Type"] = "application/json";
  let r;
  try {
    r = await fetch(D.sunucu + yol, {method: yontem, headers: baslik, body: dosya ?? (govde === undefined ? undefined : JSON.stringify(govde)), cache: "no-store", signal: sinyal});
  } catch (e) { throw e.name === "AbortError" ? e : new Hata("Çırak'a ulaşamadım. Açık olduğundan emin ol.", 0); }
  if (r.status === 401) { durumYaz("jeton"); throw new Hata("Eşleştirme gerekiyor.", 401); }
  if (ham) return r;
  const j = await r.json().catch(() => ({}));
  if (!r.ok) throw new Hata(j.error || "Bir şey ters gitti.", r.status);
  return j;
}

function durumYaz(d) { if (D.durum !== d) { D.durum = d; yay("baglanti", d); } }

async function yokla(url) {
  const k = new AbortController(), t = setTimeout(() => k.abort(), 2500);
  try { const r = await fetch(url + "/health", {cache: "no-store", signal: k.signal}); return r.ok ? await r.json() : null; }
  catch { return null; } finally { clearTimeout(t); }
}

let baglaniyor = null, yeniden = 0;
export function baglan() {
  clearTimeout(yeniden);
  return baglaniyor ??= _baglan().finally(() => { baglaniyor = null; });
}
async function _baglan() {
  if (!D.ev && NATIVE && (await yokla(MAC_YEREL))?.yerel) depo.yaz("server", MAC_YEREL);
  let h = null;
  for (const u of [D.ev, D.uzak].filter(Boolean)) if ((h = await yokla(u))) { D.etkin = u; break; }  // evdeyken ev adresi, dışarıda uzak adres
  if (!h) {
    durumYaz("yok");
    yeniden = setTimeout(baglan, PAKET ? 1000 : 4000);
    return false;
  }
  try {
    const a = await istek("/acilis");
    Object.assign(D, {yerel: a.yerel, surum: a.surum, ayarlar: a.ayarlar, cihazlar: a.cihazlar, sahneler: a.sahneler, sesler: a.sesler,
      alkis: a.alkis_sahnesi, uyandirma: a.uyandirma_sozu});
    if (a.uzak_adres && !depo.al("remote_elle")) depo.yaz("remote", a.uzak_adres);  // sunucu bildirir; elle yazılan ezilmez
  } catch (e) {
    if (e.kod !== 401) { durumYaz("yok"); yeniden = setTimeout(baglan, 4000); }
    return false;
  }
  durumYaz("bagli");
  yay("veri");
  return true;
}
export function sunucuSec(url, jeton, uzak) {
  depo.yaz("server", temizAdres(url)); depo.yaz("token", jeton.trim());
  if (uzak !== undefined && temizAdres(uzak) !== D.uzak) { depo.yaz("remote", temizAdres(uzak)); depo.yaz("remote_elle", uzak.trim() ? "1" : ""); }
  D.etkin = "";
  return baglan();
}
/** Eşleştirme bağlantısı (…/app/#token=…) yapıştırılırsa adres ve jeton ondan alınır. */
export function baglantiCoz(v) {
  const m = v.trim().match(/^(https?:\/\/[^/#?]+)[^#]*#token=([\w-]+)/);
  return m ? {adres: m[1], jeton: m[2]} : null;
}

export async function ayarYaz(d) {
  D.ayarlar = await istek("/ayarlar", {yontem: "PUT", govde: d});
  if ("asistan_adi" in d || "uyandirma_sozu" in d) D.uyandirma = D.ayarlar.uyandirma_sozu || D.ayarlar.asistan_adi;
  yay("ayar", d);
}

// ---------- durum yoklaması: cihazlar, hatırlatıcılar, bildirimler ----------
let yoklamaT = 0, basarisiz = 0;
export async function yenile() {
  const s = await istek("/status");
  D.cihazlar = s.cihazlar; D.hatirlatmalar = s.hatirlatmalar;
  yay("durum");
}
async function bildirimler() {
  const son = +depo.al("bildirim", "-1"), liste = await istek("/notifications?son=" + Math.max(0, son));
  if (!liste.length) { if (son < 0) depo.yaz("bildirim", "0"); return; }
  depo.yaz("bildirim", String(liste.at(-1).id));
  if (son >= 0) for (const b of liste) if (Date.now() - b.id < 12 * 3600e3) yay("bildirim", b);  // ilk bağlanışta eskiler okunmaz
}
export function yoklamaBaslat() {
  clearTimeout(yoklamaT);
  const tur = async () => {
    try { if (D.durum === "bagli") { await yenile(); await bildirimler(); } basarisiz = 0; }
    catch (e) { if (e.kod === 0 && ++basarisiz >= 2) { basarisiz = 0; D.etkin = ""; baglan(); } }  // ağ değişmiş olabilir
    yoklamaT = setTimeout(tur, document.hidden ? 12000 : 5000);
  };
  tur();
}

// ---------- arayüz yardımcıları ----------
/** h("button.ana", {onclick}, "yazı", başkaDüğüm): metin her zaman metin olarak eklenir, HTML sayılmaz. */
export function h(sec, oz, ...cocuk) {
  const [etiket, ...sinif] = sec.split(".");
  const e = document.createElement(etiket || "div");
  if (sinif.length) e.className = sinif.join(" ");
  if (oz instanceof Node || typeof oz === "string" || Array.isArray(oz)) { cocuk.unshift(oz); oz = null; }
  for (const [k, v] of Object.entries(oz ?? {})) {
    if (v == null || v === false && !(k in e)) continue;
    if (k.startsWith("on") || k in e && !["list", "form"].includes(k)) e[k] = v;
    else e.setAttribute(k, v === true ? "" : v);
  }
  e.append(...cocuk.flat(9).filter((c) => c != null && c !== false));
  return e;
}
const SVG = "http://www.w3.org/2000/svg";
export function s(etiket, oz = {}, ...cocuk) {
  const e = document.createElementNS(SVG, etiket);
  for (const [k, v] of Object.entries(oz)) e.setAttribute(k, v);
  e.append(...cocuk);
  return e;
}
const YOL = {
  sohbet: "M4 5.5h16v11H11l-4.5 3.5v-3.5H4z", ev: "M4 11l8-7 8 7M6.5 9.5V20h11V9.5M10 20v-5.5h4V20",
  hafiza: "M6 3.5h9.5L19 7v13.5H6zM15 3.5V7.5h4M9 11.5h7M9 15h7", eklenti: "M4 8.5h4.2a2.3 2.3 0 1 1 4.6 0H17v4.2a2.3 2.3 0 1 1 0 4.6V20H4z",
  ayar: "M4 7h9M17 7h3M4 17h3M11 17h9M15 4.8v4.4M9 14.8v4.4", mikrofon: "M12 3.5a3 3 0 0 1 3 3v5a3 3 0 0 1-6 0v-5a3 3 0 0 1 3-3zM5.5 11.5a6.5 6.5 0 0 0 13 0M12 18v3",
  gonder: "M12 20V4.5M5.5 11L12 4.5 18.5 11", dur: "M7 7h10v10H7z", arti: "M12 5v14M5 12h14", kalem: "M4.5 19.5l1-4L16 5l3 3L8.5 18.5zM14 7l3 3", cop: "M5 7h14M9.5 7V4.5h5V7M7 7l.8 12.5h8.4L17 7M10.3 10.5v5.5M13.7 10.5v5.5",
  isik: "M9 17.5h6M10 20.5h4M12 3.5a6 6 0 0 0-3.6 10.8c.6.5.9 1.2.9 2v.2h5.4v-.2c0-.8.3-1.5.9-2A6 6 0 0 0 12 3.5z", priz: "M5 4.5h14v15H5zM9.5 10v3.5M14.5 10v3.5", ekran: "M3.5 5h17v11h-17zM9 20h6M12 16v4",
  fan: "M12 12m-1.6 0a1.6 1.6 0 1 0 3.2 0a1.6 1.6 0 1 0-3.2 0M12 10.4c-3.5-1-3.5-6.4 0-6.4 2.6 0 2.8 4 0 6.4M13.4 12.8c4.400-.1 5.600 5 2.500 6.500-2.300 1.100-4.200-2.300-2.500-6.500M10.600 12.800c-2.700 3.400-7.500 1.200-6.600-2.100.700-2.500 4.500-1.900 6.600 2.100",
  diger: "M12 4v7M7.500 6.800a7 7 0 1 0 9 0", hoparlor: "M4.500 9.500v5H8l4.500 4v-13L8 9.500zM16 9a4.200 4.200 0 0 1 0 6M18.500 6.500a8 8 0 0 1 0 11", sessiz: "M4.500 9.500v5H8l4.500 4v-13L8 9.500zM16.500 9.500l4.500 5M21 9.500l-4.500 5",
  gizli: "M6 11h12v9H6zM8.500 11V8a3.500 3.500 0 0 1 7 0v3", kapat: "M6 6l12 12M18 6L6 18", tamam: "M5 12.500l4.500 4.500L19 7.500", internet: "M12 3.500a8.500 8.500 0 1 0 0 17 8.500 8.500 0 0 0 0-17M3.500 12h17M12 3.500c-5 5-5 12 0 17M12 3.500c5 5 5 12 0 17",
  bastan: "M5.5 12a6.500 6.500 0 1 0 2-4.700M5.500 4.500v3.500H9", zil: "M6.500 17V10.500a5.500 5.500 0 0 1 11 0V17l1.500 1.500H5zM10.500 21h3", oynat: "M8 5.500l11 6.500-11 6.500z", ileri: "M9 5l7 7-7 7", geri: "M15 5l-7 7 7 7",
};
export const simge = (ad) => { const e = s("svg", {viewBox: "0 0 24 24", class: "simge", "aria-hidden": "true"}, s("path", {d: YOL[ad] ?? YOL.diger})); return e; };

export function bildir(yazi, tur = "") {
  const kutu = document.getElementById("bildirimler"), e = h("div.bildirim" + (tur ? "." + tur : ""), {role: tur === "hata" ? "alert" : "status"}, yazi);
  kutu.append(e);
  while (kutu.children.length > 3) kutu.firstChild.remove();
  setTimeout(() => e.remove(), tur === "hata" ? 7000 : 3200);
}
/** Bir işi yapar; olmazsa nedenini gösterir. Sonuç: iş başarılı mı */
export async function dene(is, tamam) {
  try { await is(); if (tamam) bildir(tamam); return true; }
  catch (e) { bildir(e.message || "Olmadı.", "hata"); return false; }
}

export function pencere(baslik, govde, {genis = false, kapaninca} = {}) {
  const d = h("dialog.pencere" + (genis ? ".genis" : ""), {"aria-label": baslik},
    h("header", h("h2", baslik), h("button.ikon", {type: "button", title: "Kapat", "aria-label": "Kapat", onclick: () => d.close()}, simge("kapat"))), govde);
  d.addEventListener("close", () => { d.remove(); kapaninca?.(); });
  d.addEventListener("pointerdown", (e) => { d.disari = e.target === d; });
  d.addEventListener("click", (e) => { if (e.target === d && d.disari) d.close(); });
  document.body.append(d);
  d.showModal();
  return d;
}
export function onayla(baslik, yazi, evet = "Sil", tehlike = true) {
  return new Promise((coz) => {
    let cevap = false;
    const d = pencere(baslik, h("div.govde", h("p", yazi), h("div.dugmeler", h("button.sade", {type: "button", onclick: () => d.close()}, "Vazgeç"),
      h("button." + (tehlike ? "tehlike" : "ana"), {type: "button", onclick: () => { cevap = true; d.close(); }}, evet))), {kapaninca: () => coz(cevap)});
  });
}

let sayac = 0;
export const kimlik = () => "k" + ++sayac;
export function anahtar(acik, degis, etiket) {
  const b = h("button.anahtar", {type: "button", role: "switch", "aria-checked": String(!!acik), "aria-label": etiket});
  b.onclick = async () => {
    const yeni = b.getAttribute("aria-checked") !== "true";
    b.setAttribute("aria-checked", String(yeni)); b.disabled = true;
    try { if (await degis(yeni) === false) b.setAttribute("aria-checked", String(!yeni)); }
    catch (e) { b.setAttribute("aria-checked", String(!yeni)); bildir(e.message, "hata"); }
    finally { b.disabled = false; }
  };
  return b;
}
/** Birini seç: [[değer, yazı, açıklama?]…] */
export function secenekler(ad, liste, secili, degis, sinif = "") {
  const g = kimlik();
  return h("div.secenekler" + (sinif ? "." + sinif : ""), {role: "radiogroup", "aria-label": ad}, liste.map(([deger, yazi, aciklama]) =>
    h("label.secenek", h("input", {type: "radio", name: g, value: deger, checked: deger === secili, onchange: () => degis(deger)}),
      h("span", h("b", yazi), aciklama && h("small", aciklama)))));
}
export const gb = (n) => n > 0 && n < 1e8 ? Math.max(1, Math.round(n / 1e6)) + " MB" : (n / 1e9).toLocaleString("tr-TR", {maximumFractionDigits: 1, minimumFractionDigits: 1}) + " GB";
export function zaman(iso) {
  const d = new Date(iso.replace(" ", "T")); if (isNaN(d)) return iso;
  const gun = Math.round((new Date(d).setHours(0, 0, 0, 0) - new Date().setHours(0, 0, 0, 0)) / 864e5);
  const saat = d.toLocaleTimeString("tr-TR", {hour: "2-digit", minute: "2-digit"});
  return ({0: "bugün", 1: "yarın", "-1": "dün"}[gun] ?? d.toLocaleDateString("tr-TR", {day: "numeric", month: "long", ...(gun > 0 && {weekday: "long"})})) + " " + saat;
}
export const buyukBas = (x) => x.charAt(0).toLocaleUpperCase("tr-TR") + x.slice(1);
