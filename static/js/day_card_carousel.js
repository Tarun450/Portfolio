/* Horizontal day-card carousel with arrow controls. */
document.addEventListener("DOMContentLoaded", function () {
  var carousel = document.querySelector(".idx-carousel");
  if (!carousel) return;

  var EDGE_TOLERANCE = 8;
  var track = carousel.querySelector(".idx-cards");
  var previousButton = carousel.querySelector(".idx-arrow--prev");
  var nextButton = carousel.querySelector(".idx-arrow--next");
  var reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
  var folder = carousel.closest(".folder");

  function stepWidth() {
    var firstCard = track.querySelector(".idx-card");
    var gap = parseFloat(getComputedStyle(track).columnGap) || 0;
    return firstCard ? firstCard.offsetWidth + gap : track.clientWidth;
  }

  function updateArrows() {
    var maxScroll = track.scrollWidth - track.clientWidth;
    previousButton.disabled = track.scrollLeft <= EDGE_TOLERANCE;
    nextButton.disabled = track.scrollLeft >= maxScroll - EDGE_TOLERANCE;
  }

  function moveBy(direction) {
    track.scrollBy({
      left: direction * stepWidth(),
      behavior: reducedMotion.matches ? "auto" : "smooth"
    });
  }

  previousButton.addEventListener("click", function () { moveBy(-1); });
  nextButton.addEventListener("click", function () { moveBy(1); });
  track.addEventListener("scroll", updateArrows, { passive: true });
  new ResizeObserver(updateArrows).observe(track);
  if (folder) folder.addEventListener("folder:panel-shown", function () { requestAnimationFrame(updateArrows); });
  updateArrows();
});
