/* "Refresh data" button: asks the server to run the ActivityWatch + git sync. */
document.addEventListener("DOMContentLoaded", function () {
  var btn = document.querySelector("[data-sync-activity]");
  if (!btn) return;

  var label = btn.querySelector("[data-sync-label]");
  var idle = label ? label.textContent : "Refresh data";

  function reset(text) {
    if (label) label.textContent = text || idle;
    btn.disabled = false;
    btn.classList.remove("is-busy");
  }

  btn.addEventListener("click", function () {
    if (btn.disabled) return;
    btn.disabled = true;
    btn.classList.add("is-busy");
    if (label) label.textContent = "Syncing…";

    fetch("/api/sync", { method: "POST" })
      .then(function (res) {
        return res.json().then(function (data) {
          return { ok: res.ok, data: data };
        });
      })
      .then(function (result) {
        if (!result.ok || !result.data.ok) {
          throw new Error(result.data.error || "Sync failed");
        }
        if (label) label.textContent = "Updated";
        setTimeout(function () {
          window.location.reload();
        }, 400);
      })
      .catch(function (err) {
        btn.title = err.message;
        reset("Retry");
      });
  });
});
