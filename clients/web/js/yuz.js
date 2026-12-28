/* Çırak'ın yüzü. Logodaki çizimin aynısıdır; hâline göre gözleri ve ağzı değişir. */
import {s, native, yay} from "./cekirdek.js";

const BALON = "M346 838L335 911C332 938 359 949 380 936L440 897A296 296 0 1 0 346 838Z";
const KEP = "M241 498C234 322 354 172 546 170C722 172 842 286 855 441C948 452 1020 484 1020 526C1020 562 964 569 905 553C690 501 462 501 296 547C262 556 243 541 241 498Z";
export const HALLER = {hazir: "Buradayım", dinliyor: "Dinliyorum", dusunuyor: "Düşünüyorum", konusuyor: "Konuşuyorum", uykuda: "Gizlilik açık, seni duymuyorum", hata: "Bir sorun var"};
let hal = "hazir", sonSev = 0;

export function yuz(sinif = "") {
  const goz = (x) => s("rect", {x, y: 621, width: 47, height: 108, rx: 23.5, class: "goz"});
  return s("svg", {viewBox: "190 110 860 850", class: ("yuz " + sinif).trim(), "data-hal": hal, "aria-hidden": "true"},
    s("path", {d: BALON, class: "balon"}),
    s("g", {class: "gozler"}, goz(450), goz(633)),
    s("g", {class: "agiz"}, ...[485, 551, 617].map((x) => s("rect", {x: x - 3, y: 778, width: 26, height: 56, rx: 13}))),
    s("g", {class: "kep"}, s("path", {d: KEP, class: "bosluk"}), s("path", {d: "M496 178C500 136 592 136 596 178Z" + KEP, class: "kumas"}),
      s("path", {d: "M621 468C696 443 774 438 850 449", class: "dikis"})));
}
export const halAl = () => hal;
export function halYaz(yeni, yazi) {
  hal = yeni;
  document.querySelectorAll(".yuz").forEach((y) => { y.dataset.hal = yeni; });
  document.querySelectorAll("[data-hal-yazisi]").forEach((y) => { y.textContent = yazi || HALLER[yeni]; });
  native("orb", {mode: {hazir: "idle", dinliyor: "listen", dusunuyor: "think", konusuyor: "speak", uykuda: "off", hata: "error"}[yeni], lvl: 0});
  yay("hal", yeni);
}
/** Ses düzeyi 0–1: dinlerken halka, konuşurken ağız bununla oynar. */
export function seviye(v) {
  document.documentElement.style.setProperty("--sev", v.toFixed(3));
  const t = performance.now();
  if (t - sonSev > 70) { sonSev = t; native("orb", {mode: hal === "dinliyor" ? "listen" : "speak", lvl: v}); }
}
