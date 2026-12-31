/* First-party visitor counter: one unique count per browser, no cookies. */
(function () {
  var els = document.querySelectorAll("[data-visitor-count]");
  if (!els.length) return;
  // Static preview (preview/build.py) has no /api/visit endpoint; keep the dash.
  if (document.documentElement.hasAttribute("data-preview")) return;

  var KEY = "tt_visited";
  var storageOk = true;
  var seen = false;

  try {
    seen = localStorage.getItem(KEY) === "1";
  } catch (e) {
    storageOk = false;
  }

  // Without storage we cannot remember this browser, so only read the count.
  var first = storageOk && !seen;

  fetch("/api/visit", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ first: first })
  })
    .then(function (res) { return res.ok ? res.json() : null; })
    .then(function (data) {
      if (!data) return;
      var label = Number(data.count).toLocaleString();
      els.forEach(function (el) { el.textContent = label; });
      if (first) {
        try { localStorage.setItem(KEY, "1"); } catch (e) {}
      }
    })
    .catch(function () {});
})();
