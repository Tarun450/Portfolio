/* Heatmap: tooltips, keyboard roving focus, touch pin, scroll to latest. */
document.addEventListener("DOMContentLoaded", function () {
  var heatmap = document.querySelector(".hm-card");
  if (!heatmap) return;

  var TIP_GAP = 8;
  var ARROW_STEPS = { ArrowDown: 1, ArrowUp: -1, ArrowRight: 7, ArrowLeft: -7 };
  var scroller = heatmap.querySelector(".hm-scroll");
  var grid = heatmap.querySelector(".hm-grid");
  var tip = heatmap.querySelector(".hm-tip");
  var caption = heatmap.querySelector(".hm-caption");
  var folder = heatmap.closest(".folder");
  var lastPointerType = "mouse";
  var pinnedToEnd = true;
  var selectedCell = null;

  if (!scroller || !grid) return;

  function cellFrom(target) {
    return target.closest("button.hm-cell");
  }

  function updateEdgeFade() {
    scroller.classList.toggle("fade-left", scroller.scrollLeft > 2);
  }

  function scrollToLatest() {
    scroller.scrollLeft = scroller.scrollWidth;
    updateEdgeFade();
  }

  // Keep exactly one cell in the tab order so the heatmap is reachable by keyboard.
  function initRoving() {
    var cells = grid.querySelectorAll("button.hm-cell");
    var last = null;
    cells.forEach(function (cell) {
      if (cell.classList.contains("has-detail")) last = cell;
    });
    if (last) last.tabIndex = 0;
  }

  function hideTip() {
    tip.hidden = true;
  }

  function placeTip(cell) {
    var cardRect = heatmap.getBoundingClientRect();
    var r = cell.getBoundingClientRect();
    var x = r.left - cardRect.left + r.width / 2;
    var y = r.top - cardRect.top;
    var flipBelow = y - tip.offsetHeight - TIP_GAP < 0;
    tip.classList.toggle("below", flipBelow);
    tip.style.left = x + "px";
    tip.style.top = (flipBelow ? y + r.height : y) + "px";
  }

  function showTip(cell) {
    var time = document.createElement("strong");
    time.textContent = cell.dataset.time;
    var date = document.createElement("span");
    date.className = "hm-tip-sub";
    date.textContent = cell.dataset.longDate;
    tip.replaceChildren(time, date);
    tip.hidden = false;
    placeTip(cell);
  }

  function showCaption(cell) {
    var summary = document.createElement("span");
    var time = document.createElement("strong");
    time.textContent = cell.dataset.time;
    summary.append(time, " on " + cell.dataset.longDate);

    var parts = [summary];
    if (cell.classList.contains("has-detail")) {
      var viewButton = document.createElement("button");
      viewButton.type = "button";
      viewButton.className = "hm-view";
      viewButton.dataset.openDay = cell.dataset.date;
      viewButton.textContent = "View day";
      parts.push(viewButton);
    }
    caption.replaceChildren.apply(caption, parts);
    caption.hidden = false;
  }

  function selectForTap(cell) {
    if (selectedCell) selectedCell.classList.remove("is-selected");
    selectedCell = cell;
    cell.classList.add("is-selected");
    hideTip();
    showCaption(cell);
  }

  function makeRovingTarget(cell) {
    var previous = grid.querySelector('button.hm-cell[tabindex="0"]');
    if (previous) previous.tabIndex = -1;
    cell.tabIndex = 0;
  }

  function moveFocus(event) {
    var cells = Array.prototype.slice.call(grid.querySelectorAll("button.hm-cell"));
    var position = cells.indexOf(event.target);
    if (position < 0) return;
    var next = null;
    if (event.key in ARROW_STEPS) next = position + ARROW_STEPS[event.key];
    if (event.key === "Home") next = 0;
    if (event.key === "End") next = cells.length - 1;
    if (next === null) return;
    event.preventDefault();
    var target = cells[Math.min(Math.max(next, 0), cells.length - 1)];
    target.focus();
    target.scrollIntoView({ block: "nearest", inline: "nearest" });
    showTip(target);
  }

  grid.addEventListener("pointerdown", function (e) {
    lastPointerType = e.pointerType;
  });

  grid.addEventListener("pointerover", function (e) {
    var cell = cellFrom(e.target);
    if (cell && e.pointerType !== "touch") showTip(cell);
  });

  grid.addEventListener("pointerleave", hideTip);

  grid.addEventListener("focusin", function (e) {
    var cell = cellFrom(e.target);
    if (!cell) return;
    makeRovingTarget(cell);
    if (cell.matches(":focus-visible")) showTip(cell);
  });

  grid.addEventListener("focusout", hideTip);

  grid.addEventListener("click", function (e) {
    var cell = cellFrom(e.target);
    if (!cell) return;
    if (lastPointerType === "touch" && e.detail !== 0) {
      selectForTap(cell);
      return;
    }
    if (cell.classList.contains("has-detail")) {
      document.dispatchEvent(new CustomEvent("activity:open-day", { detail: { date: cell.dataset.date } }));
    }
  });

  grid.addEventListener("keydown", function (e) {
    if (e.key === "Escape") {
      hideTip();
      return;
    }
    moveFocus(e);
  });

  scroller.addEventListener(
    "scroll",
    function () {
      hideTip();
      pinnedToEnd = scroller.scrollLeft + scroller.clientWidth >= scroller.scrollWidth - 2;
      updateEdgeFade();
    },
    { passive: true }
  );

  new ResizeObserver(function () {
    if (pinnedToEnd) scrollToLatest();
    updateEdgeFade();
  }).observe(scroller);

  if (folder) {
    folder.addEventListener("folder:panel-shown", function (e) {
      if (e.detail.panel.contains(heatmap) && pinnedToEnd) {
        requestAnimationFrame(scrollToLatest);
      }
    });
  }

  requestAnimationFrame(scrollToLatest);
  initRoving();
});
