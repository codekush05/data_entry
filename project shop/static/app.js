// theme toggle (remembered)
(function () {
  var btn = document.getElementById("themeBtn");
  function apply(t) {
    document.documentElement.setAttribute("data-theme", t);
    if (btn) btn.textContent = t === "dark" ? "☀️" : "🌙";
  }
  var saved = null;
  try { saved = localStorage.getItem("theme"); } catch (e) {}
  apply(saved || (window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light"));
  if (btn) btn.addEventListener("click", function () {
    var next = document.documentElement.getAttribute("data-theme") === "dark" ? "light" : "dark";
    apply(next);
    try { localStorage.setItem("theme", next); } catch (e) {}
  });
})();

// live search filter on the list page
(function () {
  var box = document.getElementById("search");
  if (!box) return;
  var rows = document.querySelectorAll("tbody tr.item");
  box.addEventListener("input", function () {
    var q = box.value.toLowerCase();
    rows.forEach(function (r) {
      r.style.display = r.textContent.toLowerCase().includes(q) ? "" : "none";
    });
  });
})();

// service worker for the installable app
if ("serviceWorker" in navigator) {
  window.addEventListener("load", function () {
    navigator.serviceWorker.register("/sw.js");
  });
}