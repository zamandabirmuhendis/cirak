/* Kısa tanıtım turu: ekrandaki gerçek düğmeleri tek tek gösterir. Ayarlar'dan yeniden açılır. */
import {D, NATIVE, h, yay} from "./cekirdek.js";

const DURAK = [
  ["sohbet", "mikrofon", "Dokun ve konuş", "Bir kez dokun, söyle, sus; gerisini ben anlarım. Basılı tutarsan bırakınca gönderirim."],
  ["sohbet", "gizlilik", "Gizlilik modu", "Buna dokununca mikrofonum kapanır ve susarım. Yazmaya devam edebilirsin."],
  ["evim", "evim", "Evim", "Cihazların ve sahnelerin burada. “İyi geceler” deyince her şeyin kapanmasını buradan ayarlarsın."],
  ["hafiza", "hafiza", "Hafıza", "Senin hakkında ne biliyorsam burada görürsün. Yanlışsa düzeltir, istemezsen silersin."],
  ["eklentiler", "eklentiler", "Eklentiler", "Bana yeni beceriler ekler. Kendi eklentini de yazabilirsin."],
  ["ayarlar", "ayarlar", "Ayarlar", "Adımı, sesimi, rengimi ve konuşma tarzımı buradan değiştirirsin. Bu turu da yeniden açabilirsin."],
];
let kat = null;
export function turBaslat() {
  bitir(); let i = 0;
  const isik = h("div.tur-isik"), kart = h("div.tur-kart", {role: "dialog", "aria-label": "Tanıtım"});
  kat = h("div.tur", isik, kart);
  document.body.append(kat);
  const yerles = () => {
    const e = [...document.querySelectorAll(`[data-tur="${DURAK[i][1]}"]`)].find((x) => x.offsetParent !== null || x.getClientRects().length); if (!e) return;
    const r = e.getBoundingClientRect(), p = 6;
    Object.assign(isik.style, {left: r.left - p + "px", top: r.top - p + "px", width: r.width + 2 * p + "px", height: r.height + 2 * p + "px"});
    const k = kart.getBoundingClientRect(), W = innerWidth, H = innerHeight, sagda = r.right + 20 + k.width < W && r.width < W / 2 && r.left < W / 3;
    const x = sagda ? r.right + 20 : Math.min(W - k.width - 16, Math.max(16, r.left + r.width / 2 - k.width / 2));
    const y = sagda ? Math.min(H - k.height - 16, Math.max(16, r.top - 8)) : r.top - k.height - 20 > 0 ? r.top - k.height - 20 : r.bottom + 20;
    Object.assign(kart.style, {left: x + "px", top: y + "px"});
  };
  const goster = () => {
    const [sayfa, , baslik, yazi] = DURAK[i], son = i === DURAK.length - 1;
    yay("git", sayfa);
    kart.replaceChildren(h("p.adim", `${i + 1} / ${DURAK.length}`), h("h2", baslik), h("p", yazi),
      h("div.dugmeler", !son && h("button.sade.solda", {type: "button", onclick: bitir}, "Turu kapat"), i > 0 && h("button.sade", {type: "button", onclick: () => { i--; goster(); }}, "Geri"),
        h("button.ana", {type: "button", onclick: () => { if (son) { bitir(); yay("git", "sohbet"); } else { i++; goster(); } }}, son ? "Tamam, başlayalım" : "Sonraki")));
    requestAnimationFrame(() => { yerles(); kart.querySelector(".ana").focus({preventScroll: true}); });
  };
  kat.yerles = yerles;
  goster();
}
function bitir() { kat?.remove(); kat = null; }
addEventListener("resize", () => kat?.yerles());
addEventListener("keydown", (e) => { if (e.key === "Escape") bitir(); });
