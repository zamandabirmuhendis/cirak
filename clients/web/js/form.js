/* Alan listesinden form çizer. Alanları sunucudaki sürücüler ve eklentiler tanımlar (server/cirak/alan.py). */
import {h, kimlik} from "./cekirdek.js";

export function alanlar(liste, deger = {}, duzenleme = false) {
  const oku = {}, ogeler = [];
  for (const a of liste) {
    const id = kimlik(), v = deger[a.ad] ?? a.varsayilan ?? "";
    let g;
    if (a.tur === "secim") g = h("select", {id}, a.secenekler.map((x) => h("option", {value: x, selected: String(x) === String(v)}, String(x))));
    else if (a.tur === "evet") g = h("input", {id, type: "checkbox", checked: !!v});
    else g = h("input", {id, type: a.gizli ? "password" : a.tur === "sayi" ? "number" : "text", value: a.gizli ? "" : v, autocomplete: "off", spellcheck: false,
      placeholder: a.gizli && duzenleme ? "Kayıtlı, değiştirmek için yaz" : a.ornek ? "ör. " + a.ornek : ""});
    oku[a.ad] = () => a.tur === "evet" ? g.checked : g.value.trim();
    ogeler.push(h("div.alan", {"data-alan": a.ad}, h("label", {htmlFor: id}, a.baslik, !a.zorunlu && a.tur === "yazi" && !a.varsayilan && h("span.istege", " isteğe bağlı")), g, a.aciklama && h("small", a.aciklama)));
  }
  return {ogeler, oku: () => Object.fromEntries(Object.entries(oku).map(([k, f]) => [k, f()])),
    yaz: (d) => { for (const [k, v] of Object.entries(d)) { const g = ogeler.find((o) => o.dataset.alan === k)?.querySelector("input,select"); if (g) g.value = v; } }};
}
export function girdi(etiket, deger, oz = {}, aciklama) {
  const id = kimlik(), g = h("input", {id, type: "text", value: deger ?? "", autocomplete: "off", ...oz});
  return {oge: h("div.alan", h("label", {htmlFor: id}, etiket), g, aciklama && h("small", aciklama)), g};
}
/** Dosya seçme alanı. Tarayıcının kendi düğmesi bazı yerlerde İngilizce çıktığı için düğmeyi biz çizeriz. */
export function dosyaSec(etiket, aciklama, oz = {}) {
  const id = kimlik(), g = h("input", {id, type: "file", ...oz}), adlar = h("span", "Henüz seçilmedi");
  g.addEventListener("change", () => { adlar.textContent = [...g.files].map((f) => f.name).join(", ") || "Henüz seçilmedi"; });
  return {g, oge: h("div.alan", h("span.etiket", etiket, oz.required ? null : h("span.istege", " isteğe bağlı")),
    h("div.dosya-sec", g, h("label.sade", {htmlFor: id}, oz.multiple ? "Dosyaları seç" : "Dosya seç"), adlar), aciklama && h("small", aciklama))};
}
