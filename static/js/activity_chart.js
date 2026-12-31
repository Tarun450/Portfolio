/* Activity trend chart (Chart.js) driven by the JSON block in the page. */
(function () {
  var chart = null;
  var all = null;
  var range = "30";

  var SERIES = {
    keys: "#a33311",
    lines: "#274b8c",
    hours: "#7a4a05",
    coding: "#1b5a42"
  };

  function cssVar(name) {
    return getComputedStyle(document.documentElement).getPropertyValue(name).trim();
  }

  function withAlpha(color, alpha) {
    if (!color) return "rgba(0,0,0," + alpha + ")";
    if (color[0] === "#") {
      var hex = color.slice(1).trim();
      if (hex.length === 3) hex = hex.split("").map(function (c) { return c + c; }).join("");
      var r = parseInt(hex.slice(0, 2), 16);
      var g = parseInt(hex.slice(2, 4), 16);
      var b = parseInt(hex.slice(4, 6), 16);
      return "rgba(" + r + ", " + g + ", " + b + ", " + alpha + ")";
    }
    if (color.indexOf("rgb(") === 0) {
      return color.replace("rgb(", "rgba(").replace(")", ", " + alpha + ")");
    }
    return color;
  }

  function label(dateStr) {
    var d = new Date(dateStr + "T00:00:00");
    if (isNaN(d.getTime())) return dateStr;
    return d.toLocaleDateString(undefined, { month: "short", day: "2-digit" });
  }

  function slice(n) {
    if (n === "all") return all.dates.map(function (_, i) { return i; });
    var count = parseInt(n, 10);
    return all.dates.map(function (_, i) { return i; }).slice(-count);
  }

  function tooltipBg() {
    var theme = document.documentElement.getAttribute("data-theme");
    return theme === "dark" ? "rgba(20, 24, 30, 0.92)" : "rgba(255, 253, 246, 0.95)";
  }

  function applyTheme() {
    if (!chart) return;
    SERIES.keys = cssVar("--accent") || SERIES.keys;
    SERIES.lines = cssVar("--info") || SERIES.lines;
    SERIES.hours = cssVar("--warn") || SERIES.hours;
    SERIES.coding = cssVar("--good") || SERIES.coding;
    chart.data.datasets[0].pointBackgroundColor = SERIES.keys;
    chart.data.datasets[0].pointBorderColor = SERIES.keys;
    chart.data.datasets[1].borderColor = SERIES.lines;
    chart.data.datasets[2].borderColor = SERIES.hours;
    chart.data.datasets[3].borderColor = SERIES.coding;
    var text = cssVar("--ink");
    var muted = cssVar("--muted");
    var grid = cssVar("--line");

    chart.options.plugins.legend.labels.color = muted;
    chart.options.plugins.tooltip.titleColor = text;
    chart.options.plugins.tooltip.bodyColor = text;
    chart.options.plugins.tooltip.backgroundColor = tooltipBg();
    chart.options.plugins.tooltip.borderColor = grid;
    chart.options.scales.x.ticks.color = muted;
    chart.options.scales.x.grid.color = grid;
    chart.options.scales.y.ticks.color = muted;
    chart.options.scales.y.grid.color = grid;
    chart.options.scales.y.title.color = muted;
    chart.options.scales.y1.ticks.color = muted;
    chart.options.scales.y1.title.color = muted;
    chart.update("none");
  }

  function setRange(next) {
    range = next;
    if (!chart) return;
    var idx = slice(range);
    chart.data.labels = idx.map(function (i) { return label(all.dates[i]); });
    chart.data.datasets[0].data = idx.map(function (i) { return all.keys[i]; });
    chart.data.datasets[1].data = idx.map(function (i) { return all.lines[i]; });
    chart.data.datasets[2].data = idx.map(function (i) { return all.hours[i]; });
    chart.data.datasets[3].data = idx.map(function (i) { return all.coding[i]; });
    applyPointDensity(idx.length);
    chart.options.scales.x.ticks.maxTicksLimit = ticksLimit();
    chart.update();
  }

  // A year of dots would smear into a band, so shrink markers on wide ranges.
  function applyPointDensity(count) {
    var dense = count > 120;
    var mid = count > 60;
    chart.data.datasets.forEach(function (ds, i) {
      var scatter = i === 0;
      ds.pointRadius = scatter ? (dense ? 1.2 : mid ? 2 : 4) : dense ? 0 : mid ? 1 : 2;
      ds.pointHoverRadius = scatter ? 5 : dense ? 3 : 5;
    });
  }

  function ticksLimit() {
    var w = window.innerWidth;
    if (w < 480) return 4;
    if (w < 768) return 6;
    return 10;
  }

  document.addEventListener("DOMContentLoaded", function () {
    if (typeof Chart !== "undefined") {
      Chart.defaults.font.family = getComputedStyle(document.body).fontFamily;
      Chart.defaults.font.size = 11;
    }
    var canvas = document.getElementById("activityChart");
    if (!canvas || typeof Chart === "undefined") return;

    // Day data ships in the page as a JSON block (see activity.html);
    // the chart and modal each parse it directly — no shared global.
    var daysData = [];
    try {
      var daysEl = document.getElementById("activity-days-data");
      daysData = daysEl ? JSON.parse(daysEl.textContent || "[]") : [];
    } catch (e) { daysData = []; }
    if (!daysData.length) return;

    all = {
      dates: daysData.map(function (d) { return d.date; }),
      keys: daysData.map(function (d) { return d.keys_pressed; }),
      lines: daysData.map(function (d) { return d.lines; }),
      hours: daysData.map(function (d) { return d.hours; }),
      coding: daysData.map(function (d) { return d.coding_hours; })
    };

    var idx = slice(range);
    var datasets = [
      {
        label: "Keys pressed",
        data: idx.map(function (i) { return all.keys[i]; }),
        showLine: false,
        pointRadius: 4,
        pointHoverRadius: 6,
        pointBackgroundColor: SERIES.keys,
        pointBorderColor: SERIES.keys,
        yAxisID: "y"
      },
      {
        label: "Lines written",
        data: idx.map(function (i) { return all.lines[i]; }),
        borderWidth: 2,
        tension: 0.35,
        pointRadius: 2,
        pointHoverRadius: 5,
        borderColor: SERIES.lines,
        backgroundColor: withAlpha(SERIES.lines, 0.12),
        fill: false,
        yAxisID: "y"
      },
      {
        label: "Hours",
        data: idx.map(function (i) { return all.hours[i]; }),
        borderWidth: 2,
        tension: 0.35,
        pointRadius: 2,
        pointHoverRadius: 5,
        borderColor: SERIES.hours,
        borderDash: [6, 6],
        fill: false,
        yAxisID: "y1"
      },
      {
        label: "Coding hours",
        data: idx.map(function (i) { return all.coding[i]; }),
        borderWidth: 2,
        tension: 0.35,
        pointRadius: 2,
        pointHoverRadius: 5,
        borderColor: SERIES.coding,
        backgroundColor: withAlpha(SERIES.coding, 0.12),
        fill: false,
        yAxisID: "y1"
      }
    ];

    chart = new Chart(canvas.getContext("2d"), {
      type: "line",
      data: { labels: idx.map(function (i) { return label(all.dates[i]); }), datasets: datasets },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        interaction: { mode: "index", intersect: false },
        plugins: {
          legend: {
            labels: {
              usePointStyle: true,
              pointStyle: "circle",
              boxWidth: 8,
              boxHeight: 8,
              padding: 14,
              font: { size: 11 }
            }
          },
          tooltip: {
            borderWidth: 1,
            cornerRadius: 10,
            padding: 12,
            boxPadding: 6,
            titleFont: { weight: "600" },
            bodyFont: { weight: "500" },
            callbacks: {
              label: function (c) { return " " + c.dataset.label + ": " + c.formattedValue; }
            }
          }
        },
        scales: {
          x: {
            ticks: { autoSkip: true, maxRotation: 0, minRotation: 0, maxTicksLimit: ticksLimit() },
            grid: { display: false }
          },
          y: { position: "left", title: { display: true, text: "Keys / lines" } },
          y1: {
            position: "right",
            grid: { drawOnChartArea: false },
            title: { display: true, text: "Hours" }
          }
        }
      }
    });

    applyTheme();
    applyPointDensity(idx.length);

    document.querySelectorAll(".range-pill").forEach(function (pill) {
      pill.addEventListener("click", function () {
        document.querySelectorAll(".range-pill").forEach(function (p) {
          p.setAttribute("aria-pressed", String(p === pill));
        });
        setRange(pill.dataset.range);
      });
    });

    var resizeTimer = null;
    window.addEventListener("resize", function () {
      clearTimeout(resizeTimer);
      resizeTimer = setTimeout(function () {
        if (!chart) return;
        chart.options.scales.x.ticks.maxTicksLimit = ticksLimit();
        chart.update("none");
      }, 200);
    });
  });

  window.addEventListener("theme:changed", function () {
    if (!chart) return;
    requestAnimationFrame(applyTheme);
  });
})();
