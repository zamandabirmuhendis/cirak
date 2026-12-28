/* İskelet: bölümler arası geçiş, tema, bağlantı durumu ve açılış. */
import {D, NATIVE, baglan, bildir, cihaz, depo, dinle, h, native, sayfaSunucudan, simge, yay, yoklamaBaslat} from "./cekirdek.js";
import {halYaz} from "./yuz.js";
import * as sohbet from "./sohbet.js";
import * as evim from "./evim.js";
import * as hafiza from "./hafiza.js";
import * as eklentiler from "./eklentiler.js";
import * as ayarlar from "./ayarlar.js";
import {acik, baglantiEkrani, kapat, karsilamaBaslat} from "./karsilama.js";
import {serit} from "./beyin.js";
import {dinlemeyeBasla, dinlemedenVazgec} from "./kulak.js";
import {sus} from "./ses.js";

const BOLUM = [["sohbet", "Sohbet", "sohbet", sohbet], ["evim", "Evim", "ev", evim], ["hafiza", "Hafıza", "hafiza", hafiza], ["eklentiler", "Eklentiler", "eklenti", eklentiler], ["ayarlar", "Ayarlar", "ayar", ayarlar]];
const menu = document.getElementById("menu"), icerik = document.getElementById("icerik");
let simdi = "", kuruldu = false;

menu.append(h("div.marka", h("img", {src: "icons/icon.svg", alt: "", width: 36, height: 36}), h("span", {id: "marka-adi"}, "Çırak")),
  ...BOLUM.map(([id, ad, s]) => h("button.menu-oge", {type: "button", "data-bolum": id, "data-tur": id, onclick: () => git(id)}, simge(s), h("span", ad))),
  h("p.baglanti", {id: "baglanti", role: "status"}));

function git(id) {
  const b = BOLUM.find((x) => x[0] === id) ?? BOLUM[0]; id = b[0];
  if (id === simdi) return;
  simdi = id;
  for (const e of menu.querySelectorAll("[data-bolum]")) e.dataset.bolum === id ? e.setAttribute("aria-current", "page") : e.removeAttribute("aria-current");
  for (const e of icerik.children) e.hidden = e.id !== "b-" + id;
  if (id !== "sohbet") { const k = document.getElementById("b-" + id); k.scrollTop = 0; b[3].kur(k); }
  else sohbet.odakla();
  if (location.hash.slice(1) !== id) history.replaceState(null, "", "#" + id);
}
dinle("git", git);
addEventListener("hashchange", () => git(location.hash.slice(1)));

function gorunum() {
  depo.yaz("renk", D.ayarlar.renk); window.temaUygula();
  document.getElementById("marka-adi").textContent = document.title = D.ad;
}
dinle("ayar", gorunum);
dinle("veri", () => {
  gorunum();
  if (!kuruldu) { kuruldu = true; sohbet.kur(document.getElementById("b-sohbet")); yoklamaBaslat(); }
  sohbet.tazele(); serit();
  if (!D.ayarlar.tanisildi) { if (!acik() || !document.querySelector(".karsilama .adim")) karsilamaBaslat(); return; }
  if (!document.querySelector(".karsilama .adim")) kapat();  // ayarlardan açılan karşılamayı yarıda kesme
  if (!simdi) git(location.hash.slice(1) || "sohbet");
});
dinle("baglanti", (d) => {
  document.getElementById("baglanti").textContent = {bagli: "", yok: "Bağlantı yok, yeniden deniyorum", jeton: "Eşleştirme gerekiyor", baglaniyor: "Bağlanıyorum"}[d];
  document.documentElement.classList.toggle("kopuk", d !== "bagli");
  if (d === "jeton" || d === "yok" && !kuruldu) baglantiEkrani();
  if (d === "yok" && kuruldu) halYaz("hata", "Bağlantı koptu, yeniden deniyorum"); else if (d === "bagli") halYaz(cihaz.gizli ? "uykuda" : "hazir");
});

// ---------- klavye ----------
addEventListener("keydown", (e) => {
  if (e.key === "Escape" && !document.querySelector("dialog[open]")) { dinlemedenVazgec(); sus(); return; }
  if ((e.metaKey || e.ctrlKey) && e.key === "j") { e.preventDefault(); git("sohbet"); dinlemeyeBasla(); }
  if ((e.metaKey || e.ctrlKey) && e.key === "," ) { e.preventDefault(); git("ayarlar"); }
});

// ---------- Mac penceresi: üst boşluktan sürükle, çift tıkla büyüt ----------
if (NATIVE) {
  const bos = (e) => (e.clientY < 44 || e.target === menu) && !e.target.closest("button, a, input, select, textarea, summary, label, dialog");
  addEventListener("mousedown", (e) => { if (e.button === 0 && e.detail === 1 && bos(e)) native("dragWindow"); });
  addEventListener("dblclick", (e) => { if (bos(e)) native("zoomWindow"); });
}
if ("serviceWorker" in navigator && sayfaSunucudan && window.isSecureContext) navigator.serviceWorker.register("sw.js").catch(() => {});
addEventListener("unhandledrejection", (e) => { if (e.reason?.kod !== undefined) { bildir(e.reason.message, "hata"); e.preventDefault(); } });

native("ready");
baglan();
