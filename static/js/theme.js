/* Theme toggle: light/dark, persisted, notifies canvas widgets. */
(function () {
  var root = document.documentElement;
  var btn = document.getElementById("themeToggle");
  var KEY = "tt_theme";

  function setTheme(theme) {
    if (theme === "dark") root.setAttribute("data-theme", "dark");
    else root.removeAttribute("data-theme");

    try { localStorage.setItem(KEY, theme); } catch (e) {}

    // Canvas widgets (Chart.js) can't follow CSS vars, so tell them to repaint.
    window.dispatchEvent(new CustomEvent("theme:changed", { detail: { theme: theme } }));
  }

  function initialTheme() {
    try {
      var saved = localStorage.getItem(KEY);
      if (saved === "dark" || saved === "light") return saved;
    } catch (e) {}
    return "light";
  }

  setTheme(initialTheme());

  // Kill the transition lock only after first paint.
  requestAnimationFrame(function () {
    requestAnimationFrame(function () {
      root.classList.remove("no-theme-transition");
    });
  });

  if (btn) {
    btn.addEventListener("click", function () {
      root.classList.remove("no-theme-transition");
      var next = root.getAttribute("data-theme") === "dark" ? "light" : "dark";
      setTheme(next);
    });
  }
})();
