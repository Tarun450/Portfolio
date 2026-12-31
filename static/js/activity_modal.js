/* Day modal: builds an index-card style summary from the page's JSON data
   block (#activity-days-data). Opens via [data-open-day] clicks and the
   "activity:open-day" CustomEvent dispatched by the heatmap. */
document.addEventListener("DOMContentLoaded", function () {
  var modal = document.getElementById("toolModal");
  if (!modal) return;

  var card = modal.querySelector(".tool-modal-card");
  var body = modal.querySelector(".tool-modal-body");
  var closeBtn = modal.querySelector(".tool-modal-close");
  var days = [];
  try {
    var daysEl = document.getElementById("activity-days-data");
    days = daysEl ? JSON.parse(daysEl.textContent || "[]") : [];
  } catch (e) { days = []; }
  var daysByDate = new Map(days.map(function (day) { return [day.date, day]; }));
  var returnFocus = null;

  function element(tag, className, text) {
    var node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  }

  function sentence(before, value, after) {
    var item = element("li");
    item.append(before, element("span", "mono", String(value)), after);
    return item;
  }

  function breakdown(title, rows) {
    var section = element("div", "tool-breakdown");
    var list = element("ul", "tool-list");
    rows.forEach(function (row) {
      var item = element("li");
      item.append(element("span", "tool-name", row.name), element("span", "mono tool-time", row.label));
      list.appendChild(item);
    });
    section.append(element("div", "tool-title", title), list);
    return section;
  }

  function buildCard(day) {
    var article = element("article", "idx-card");
    var strip = element("header", "idx-strip");
    strip.append(element("span", "mono", day.date), element("span", "", day.weekday || ""));

    var cardBody = element("div", "idx-body");
    var ruledText = element("div", "idx-lines");
    var facts = element("ul", "day-list");
    facts.append(
      sentence("Active for ", day.hours + "h", "."),
      sentence("Coding for ", day.coding_hours + "h", "."),
      sentence("Pressed ", Number(day.keys_pressed).toLocaleString(), " keys."),
      sentence("Wrote ", Number(day.lines).toLocaleString(), " lines.")
    );
    ruledText.appendChild(facts);

    if (day.tools && day.tools.length) {
      ruledText.appendChild(breakdown("Time per tool", day.tools));
    }
    if (day.languages && day.languages.length) {
      ruledText.appendChild(breakdown("Languages programmed in", day.languages));
    }

    cardBody.appendChild(ruledText);
    article.append(strip, cardBody);
    return article;
  }

  function open(date) {
    var day = daysByDate.get(date);
    if (!day) return;
    body.replaceChildren(buildCard(day));
    returnFocus = document.activeElement;
    modal.classList.add("open");
    modal.setAttribute("aria-hidden", "false");
    document.body.style.overflow = "hidden";
    closeBtn.focus();
  }

  function close() {
    if (!modal.classList.contains("open")) return;
    modal.classList.remove("open");
    modal.setAttribute("aria-hidden", "true");
    document.body.style.overflow = "";
    if (returnFocus) returnFocus.focus();
  }

  document.addEventListener("click", function (e) {
    var opener = e.target.closest("[data-open-day]");
    if (opener) open(opener.dataset.openDay);
  });

  modal.addEventListener("click", function (e) {
    if (e.target === modal) close();
  });

  card.addEventListener("click", function (e) { e.stopPropagation(); });
  closeBtn.addEventListener("click", close);

  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape") close();
  });

  document.addEventListener("activity:open-day", function (e) {
    if (e.detail && e.detail.date) open(e.detail.date);
  });
});
