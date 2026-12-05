/* Folder tabs with animated height and full keyboard support. */
document.addEventListener("DOMContentLoaded", function () {
  var folder = document.querySelector(".folder");
  if (!folder) return;

  var tablist = folder.querySelector('[role="tablist"]');
  var tabs = Array.prototype.slice.call(tablist.querySelectorAll('[role="tab"]'));
  var panels = tabs.map(function (tab) { return document.getElementById(tab.getAttribute("aria-controls")); });
  var panelBox = folder.querySelector(".fpanels");
  var reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
  var currentIndex = 0;

  function showPanel(nextIndex) {
    tabs.forEach(function (tab, index) {
      var isActive = index === nextIndex;
      tab.setAttribute("aria-selected", String(isActive));
      tab.tabIndex = isActive ? 0 : -1;
      panels[index].classList.toggle("is-inactive", !isActive);
    });
  }

  function clearHeight(event) {
    if (event && (event.target !== panelBox || event.propertyName !== "height")) return;
    panelBox.removeEventListener("transitionend", clearHeight);
    panelBox.style.height = "";
    panelBox.style.overflow = "";
  }

  function showPanelWithHeight(nextIndex) {
    var startHeight = panelBox.offsetHeight;
    panelBox.removeEventListener("transitionend", clearHeight);
    panelBox.style.height = "";
    showPanel(nextIndex);
    if (reducedMotion.matches) return;
    var endHeight = panelBox.offsetHeight;
    if (startHeight === endHeight) return;
    panelBox.style.height = startHeight + "px";
    panelBox.style.overflow = "hidden";
    void panelBox.offsetHeight;
    panelBox.style.height = endHeight + "px";
    panelBox.addEventListener("transitionend", clearHeight);
  }

  function activate(nextIndex, moveFocus) {
    if (nextIndex !== currentIndex) {
      showPanelWithHeight(nextIndex);
      currentIndex = nextIndex;
      folder.dispatchEvent(
        new CustomEvent("folder:panel-shown", { detail: { panel: panels[nextIndex] } })
      );
    }
    if (moveFocus) tabs[nextIndex].focus();
  }

  var keyTargets = {
    ArrowRight: function () { return (currentIndex + 1) % tabs.length; },
    ArrowLeft: function () { return (currentIndex - 1 + tabs.length) % tabs.length; },
    Home: function () { return 0; },
    End: function () { return tabs.length - 1; }
  };

  tablist.addEventListener("keydown", function (e) {
    var target = keyTargets[e.key];
    if (!target) return;
    e.preventDefault();
    activate(target(), true);
  });

  tabs.forEach(function (tab, index) {
    tab.addEventListener("click", function () { activate(index, false); });
  });
});
