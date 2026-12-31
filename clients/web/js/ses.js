/* Sesli okuma. Cümleler sırayla çalınır; cevap daha yazılırken ilk cümle söylenmeye başlar. */
import {D, NATIVE, bildir, cihaz, istek, native, yay} from "./cekirdek.js";
import {halAl, halYaz, seviye} from "./yuz.js";
import {okunus} from "./okunus.js";

let ortam = null, kaynak = null, sira = [], caliyor = false, bitince = [], yerelBitti = null, uyarildi = false;

/** Tarayıcılar sesi ancak bir dokunuştan sonra açar; ilk dokunuşta hazırlanır. */
export function sesiAc() {
  ortam ??= new (window.AudioContext || window.webkitAudioContext)();
  if (ortam.state === "suspended") ortam.resume();
  return ortam;
}
document.addEventListener("pointerdown", sesiAc, {once: true});
export const konusuyor = () => caliyor || sira.length > 0;
export const konusmaBitince = () => konusuyor() ? new Promise((r) => bitince.push(r)) : Promise.resolve();

function cihazSesi() {
  if (!window.speechSynthesis) return null;
  // yalnız cihazın içindeki sesler: bazı tarayıcı sesleri metni internete gönderir
  const v = speechSynthesis.getVoices().filter((x) => x.localService && x.lang.replace("_", "-").startsWith("tr"));
  return v.find((x) => /enhanced|premium|gelişmiş/i.test(x.name + x.voiceURI)) || v.find((x) => /yelda/i.test(x.name)) || v[0] || null;
}
if (window.speechSynthesis) speechSynthesis.getVoices();  // liste geç dolar, önceden iste
export const cihazSesiVar = () => !!NATIVE || !!cihazSesi();

export function soyle(yazi, {ara = 0, zorla = false, ses} = {}) {
  yazi = yazi.trim();
  if (!yazi || cihaz.gizli || (!cihaz.sesli && !zorla)) return;
  ses ??= D.ayarlar.ses || "cihaz";
  const hazir = ses === "cihaz" ? Promise.resolve({yerel: yazi})
    : istek(`/tts?voice=${encodeURIComponent(ses)}&text=${encodeURIComponent(yazi)}`, {ham: true})
      .then((r) => r.status === 200 ? r.arrayBuffer().then((b) => sesiAc().decodeAudioData(b)) : {yerel: yazi}).catch(() => ({yerel: yazi}));
  sira.push({hazir, ara});
  cal();
}

function dalga() {  // cihaz sesinin düzeyi okunamaz; ağız kendi ritmiyle oynar
  let acik = true;
  (function oyna() { if (!acik) return; seviye(0.25 + Math.random() * 0.5); setTimeout(oyna, 110); })();
  return () => { acik = false; };
}
function yerelSoyle(yazi) {
  yazi = okunus(yazi);  // eklenen seslerde bunu sunucu yapar
  if (!NATIVE && !cihazSesi()) {
    if (!uyarildi) { uyarildi = true; bildir("Bu cihazda Türkçe ses yok; cevapları yazıyla veriyorum."); }
    return Promise.resolve();
  }
  return new Promise((coz) => {
    const dur = dalga(), son = () => { dur(); yerelBitti = null; clearTimeout(t); coz(); };
    const t = setTimeout(son, 3000 + yazi.length * 140);  // ses motoru "bitti" demezse takılma
    yerelBitti = son;
    if (NATIVE) { native("say", {text: yazi, rate: D.ayarlar.ses_hizi || 1}); return; }
    const u = new SpeechSynthesisUtterance(yazi);
    u.voice = cihazSesi(); u.lang = "tr-TR"; u.rate = D.ayarlar.ses_hizi || 1;
    u.onend = u.onerror = son;
    speechSynthesis.speak(u);
  });
}
export const yerelSesBitti = () => yerelBitti?.();

async function cal() {
  if (caliyor) return;
  caliyor = true; yay("kapi");
  while (sira.length) {
    const {hazir, ara} = sira[0], ses = await hazir;
    if (!sira.length) break;  // beklerken susturuldu
    sira.shift();
    if (ara) await new Promise((r) => setTimeout(r, ara));
    halYaz("konusuyor");
    if (ses.yerel) { await yerelSoyle(ses.yerel); continue; }
    await new Promise((coz) => {
      const o = sesiAc(), k = o.createBufferSource(), a = o.createAnalyser(), v = new Uint8Array(512);
      a.fftSize = 512; k.buffer = ses; k.connect(a); a.connect(o.destination); kaynak = k;
      (function olc() {
        if (kaynak !== k) return;
        a.getByteTimeDomainData(v);
        seviye(Math.min(1, Math.sqrt(v.reduce((t, x) => t + (x - 128) ** 2, 0) / v.length) / 34));
        requestAnimationFrame(olc);
      })();
      k.onended = () => { if (kaynak === k) kaynak = null; coz(); };
      k.start();
    });
  }
  caliyor = false; seviye(0); yay("kapi");
  if (halAl() === "konusuyor") halYaz("hazir");
  bitince.splice(0).forEach((f) => f());
}

/** Sahnenin müziği: kısık çalar, yarım dakikada kısılıp biter. Çırak konuşurken arkada sürer. */
let muzik = null;
export async function sahneSesi(id) {
  muzikKis(0.2);
  if (cihaz.gizli) return;
  try {
    const o = sesiAc(), r = await istek(`/scene/${id}/muzik`, {ham: true});
    if (!r.ok) return;
    const k = o.createBufferSource(), g = o.createGain();
    k.buffer = await o.decodeAudioData(await r.arrayBuffer());
    g.gain.value = 0.35; k.connect(g); g.connect(o.destination); k.start();
    const bu = muzik = {k, g, o};
    k.onended = () => { if (muzik === bu) muzik = null; };
    setTimeout(() => { if (muzik === bu) muzikKis(3); }, 27000);
  } catch { bildir("Sahnenin sesini çalamadım. Dosya bozuk ya da bu cihazın tanımadığı bir türde olabilir.", "hata"); }
}
function muzikKis(sn) {
  if (!muzik) return;
  const {k, g, o} = muzik; muzik = null;
  g.gain.setTargetAtTime(0, o.currentTime, sn / 4); k.stop(o.currentTime + sn);
}

export function sus() {
  sira = []; muzikKis(0.4);
  if (NATIVE) native("stopSay"); else window.speechSynthesis?.cancel();
  yerelBitti?.();
  const k = kaynak; kaynak = null;
  try { k?.stop(); } catch { /* zaten durmuş */ }
}
