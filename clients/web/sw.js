/* Arayüz dosyalarını saklar; ağ varsa hep yenisi alınır, yoksa saklanan açılır. API istekleri saklanmaz. */
const DEPO = "cirak-4";
const JS = ["tema", "uygulama", "cekirdek", "yuz", "ses", "okunus", "sesekle", "kulak", "mikrofon-isci", "sohbet", "form", "evim", "hafiza", "eklentiler", "beyin", "karsilama", "tur", "ayarlar"];
const DOSYALAR = ["./", "style.css", "manifest.webmanifest", "icons/icon.svg", ...JS.map((x) => `js/${x}.js`), ...["Regular", "Medium", "SemiBold"].map((x) => `yazi/FiraSans-${x}.woff2`)];
self.addEventListener("install", (e) => e.waitUntil(caches.open(DEPO).then((c) => c.addAll(DOSYALAR)).then(() => self.skipWaiting())));
self.addEventListener("activate", (e) => e.waitUntil(caches.keys().then((k) => Promise.all(k.filter((x) => x !== DEPO).map((x) => caches.delete(x)))).then(() => self.clients.claim())));
self.addEventListener("fetch", (e) => {
  const u = new URL(e.request.url);
  if (e.request.method !== "GET" || u.origin !== location.origin || !u.pathname.startsWith("/app/")) return;
  e.respondWith(fetch(e.request).then((r) => { if (r.ok) { const k = r.clone(); caches.open(DEPO).then((c) => c.put(e.request, k)); } return r; })
    .catch(() => caches.match(e.request, {ignoreSearch: true})));
});
