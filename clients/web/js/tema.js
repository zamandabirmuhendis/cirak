/* Sayfa çizilmeden önce çalışır; koyu temada açık renk çakmasın. Tercihler bu cihazda durur. */
(function () {
  var kok = document.documentElement, koyu = matchMedia("(prefers-color-scheme: dark)");
  function al(k, yoksa) { try { return localStorage.getItem("cirak." + k) || yoksa; } catch (e) { return yoksa; } }
  window.temaUygula = function () {
    var t = al("tema", "sistem");
    kok.dataset.tema = t === "sistem" ? (koyu.matches ? "koyu" : "acik") : t;
    kok.dataset.yazi = al("yazi", "normal");
    kok.dataset.renk = al("renk", "mavi");
  };
  if (window.webkit && window.webkit.messageHandlers && window.webkit.messageHandlers.cirak) kok.classList.add("mac");
  koyu.addEventListener("change", window.temaUygula);
  window.temaUygula();
})();
