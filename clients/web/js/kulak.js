/* Dinleme. Mikrofon ya tarayıcıdan (burada) ya da Mac uygulamasından gelir; ikisi de aynı olayları üretir.
   Uyandırma kapalıyken mikrofon yalnız düğmeye basınca açılır ve söz bitince kapanır. */
import {D, NATIVE, bildir, cihaz, depo, dinle, native, yay} from "./cekirdek.js";
import {halAl, halYaz, seviye} from "./yuz.js";
import {konusuyor, sesiAc, sus, yerelSesBitti} from "./ses.js";

let hat = null, akis = null, ortam = null, susturuldu = false, kapiT = 0, mesgul = false, bekleyenDinle = false, tekrarT = 0;
export const mesgulYaz = (m) => { mesgul = m; kapi(); };

/* Mikrofon kapısı: Çırak düşünürken ve konuşurken ses gönderilmez. Kendi sesini duyup kendine cevap vermez.
   Söz bitince yankı sönsün diye kısa bir süre daha kapalı kalır. */
function kapi() {
  clearTimeout(kapiT);
  if (mesgul || konusuyor()) sustur(true); else kapiT = setTimeout(() => sustur(false), 700);
}
dinle("kapi", kapi);
function sustur(a) {
  if (a === susturuldu) return;
  susturuldu = a;
  if (NATIVE) native("mute", {on: a}); else if (a) gonder("cancel");
}
const gonder = (t) => { if (hat?.readyState === 1) hat.send(JSON.stringify({t})); };

/* Bilgisayarda ses tanıma dil modeliyle birlikte kurulur. O gelmeden mikrofon izni istenmez. */
const duyar = () => !(D.yerel && D.beyin === "kurulu_degil");
const belli = () => !D.yerel || !!D.beyin;   // açılışta kurulu olup olmadığı birkaç yüz milisaniye sonra öğrenilir
let duyuyordu = null;
dinle("beyin", () => { if (duyar() !== duyuyordu) { duyuyordu = duyar(); kulakKur(); } });

/** Ayar değişince ya da bağlanınca: uyandırma açıksa dinlemeye başla, değilse mikrofonu bırak. */
export function kulakKur() {
  if (NATIVE) { native("config", {server: D.sunucu, token: D.jeton, wake: cihaz.uyan && !cihaz.gizli && belli() && duyar()}); return; }
  kapat();
  if (cihaz.uyan && !cihaz.gizli && D.durum === "bagli" && belli() && duyar()) ac(false);
}
dinle("baglanti", (d) => { if (d === "bagli") kulakKur(); });

export function dinlemeyeBasla() {
  if (cihaz.gizli) { bildir("Gizlilik modu açık. Önce onu kapat."); return; }
  if (D.durum !== "bagli") return;
  if (!duyar()) { bildir("Seni duyabilmem için ses tanıma gerekiyor. Ayarlar'da, dil modeliyle birlikte kurulur. Şimdilik yazabilirsin."); return; }
  sesiAc(); sus(); clearTimeout(kapiT); sustur(false);
  if (NATIVE) native("listen"); else if (hat?.readyState === 1 && akis) gonder("listen"); else ac(true);
}
export function dinlemeyiBitir() { if (NATIVE) native("stopListen"); else gonder("stop"); }
export function dinlemedenVazgec() { if (NATIVE) native("cancelListen"); else gonder("cancel"); }
export function gizlilik(a) {
  cihaz.gizli = a;
  if (a) sus();
  kulakKur(); halYaz(a ? "uykuda" : "hazir"); yay("gizlilik", a);
}

async function ac(hemen) {
  if (!navigator.mediaDevices?.getUserMedia || !window.isSecureContext) {
    bildir("Tarayıcı bu adreste mikrofona izin vermiyor. Mikrofon için https adres ya da bu bilgisayardaki kurulum gerekir.", "hata");
    depo.yaz("uyan", ""); yay("ayar", {});
    return;
  }
  try {
    if (!akis) {
      akis = await navigator.mediaDevices.getUserMedia({audio: {channelCount: 1, echoCancellation: true, noiseSuppression: true}});
      ortam = new (window.AudioContext || window.webkitAudioContext)();
      await ortam.audioWorklet.addModule(new URL("mikrofon-isci.js", import.meta.url));
      const dugum = new AudioWorkletNode(ortam, "mikrofon", {numberOfOutputs: 1});
      dugum.port.onmessage = (m) => { if (hat?.readyState === 1 && !susturuldu) hat.send(m.data); };
      ortam.createMediaStreamSource(akis).connect(dugum); dugum.connect(ortam.destination);
    }
    baglan(hemen);
  } catch (e) {
    kapat();
    bildir(e.name === "NotAllowedError" ? "Mikrofon izni verilmedi. Tarayıcının adres çubuğundan izin verebilirsin." : "Mikrofon açılamadı.", "hata");
    if (e.name === "NotAllowedError") { depo.yaz("uyan", ""); yay("ayar", {}); }
  }
}
function baglan(hemen) {
  bekleyenDinle ||= hemen;
  if (hat && hat.readyState <= 1) { if (hat.readyState === 1 && bekleyenDinle) { bekleyenDinle = false; gonder("listen"); } return; }
  const u = new URL(D.sunucu.replace(/^http/, "ws") + "/ws/listen");
  if (D.jeton) u.searchParams.set("token", D.jeton);
  u.searchParams.set("wake", cihaz.uyan ? "1" : "0");
  const w = hat = new WebSocket(u);
  w.binaryType = "arraybuffer";
  w.onopen = () => { if (bekleyenDinle) { bekleyenDinle = false; gonder("listen"); } };
  w.onmessage = (m) => olay(JSON.parse(m.data));
  w.onclose = () => {
    if (hat !== w) return;
    hat = null;
    if (halAl() === "dinliyor") halYaz("hazir");
    if (akis && cihaz.uyan && !cihaz.gizli) tekrarT = setTimeout(() => akis && baglan(false), 3000); else kapat();
  };
}
function kapat() {
  clearTimeout(tekrarT); bekleyenDinle = false;
  const w = hat; hat = null; w?.close();
  akis?.getTracks().forEach((t) => t.stop()); akis = null;
  ortam?.close(); ortam = null;
}
const isBitti = () => { if (!NATIVE && !cihaz.uyan) kapat(); };

export function olay(o) {
  switch (o.t) {
    case "level": if (halAl() === "dinliyor") seviye(o.v); break;
    case "wake": if (!susturuldu) { sus(); native("wake"); yay("uyandi"); } break;
    case "listening": if (!susturuldu || halAl() === "dinliyor") { sus(); halYaz("dinliyor"); } break;
    case "final":
      seviye(0);
      if (susturuldu && halAl() !== "dinliyor") break;
      isBitti(); halYaz("hazir");
      if (o.text) yay("soz", o.text); else bildir("Seni duyamadım, bir daha söyler misin?");
      break;
    case "idle": seviye(0); if (halAl() === "dinliyor") { halYaz("hazir"); isBitti(); } break;
    case "clap": halYaz("hazir"); yay("alkis"); break;
    case "error": seviye(0); isBitti(); if (halAl() === "dinliyor") halYaz("hazir"); bildir(o.text, "hata"); break;
  }
}
window.CirakNative = {event: olay, hotkey: dinlemeyeBasla, sayDone: yerelSesBitti};
