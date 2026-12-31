/* Yazıyı cihazın kendi sesine hazırlar: "yarın 09:00" → "yarın saat dokuz". Ekrandaki yazı değişmez.
   Eklenen seslerde aynısını sunucu yapar (server/cirak/okunus.py); biri değişirse öteki de değişir, test_ses.py karşılaştırır. */
const BIRLER = ["", "bir", "iki", "üç", "dört", "beş", "altı", "yedi", "sekiz", "dokuz"];
const ONLAR = ["", "on", "yirmi", "otuz", "kırk", "elli"];
const H = "a-zçğıöşüâîûA-ZÇĞİÖŞÜ";
const SAAT = new RegExp(`(^|[^\\d:.,/${H}])(saat[${H}]*\\s+)?([01]?\\d|2[0-4])([:.])([0-5]\\d)(?![\\d:]|[.,/]\\d)(?:['’]?([dt][ae](?:n|ki)?|y?[aeıiuü])(?![${H}]))?`, "gi");
const DAR = {a: "ı", ı: "ı", e: "i", i: "i", o: "u", u: "u", ö: "ü", ü: "ü"};

const sayi = (n) => `${ONLAR[Math.floor(n / 10)]} ${BIRLER[n % 10]}`.trim();
function saatSozu(h, dk) {
  const s = h ? sayi(h) : "sıfır sıfır";
  if (!dk) return s;
  return s + (dk === 30 && h ? " buçuk" : dk < 10 ? ` sıfır ${sayi(dk)}` : ` ${sayi(dk)}`);
}
function ekle(s, ek) {
  ek = ek.toLowerCase();
  const unlu = s.match(/[aeıioöuü]/g).pop(), genis = "aıou".includes(unlu) ? "a" : "e";
  if ("dt".includes(ek[0])) return s + ("fstkçşhp".includes(s.slice(-1)) ? "t" : "d") + genis + ek.slice(2);
  s = s.replace(/dört$/, "dörd").replace(/buçuk$/, "buçuğ");
  return s + ("aeıiuü".includes(s.slice(-1)) ? "y" : "") + ("ae".includes(ek.slice(-1)) ? genis : DAR[unlu]);
}
export function okunus(yazi) {
  return yazi.replace(SAAT, (hepsi, bas, saat, h, ayrac, dk, ek) => {
    if (ayrac === "." && !(saat || ek && "dtDT".includes(ek[0]))) return hepsi;
    const s = saatSozu(+h, +dk);
    return bas + (saat || (["-", "–"].includes(bas) ? "" : "saat ")) + (ek ? ekle(s, ek) : s);
  });
}
