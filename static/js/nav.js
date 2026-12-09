/* Scroll reveal + small navigation helpers. */
document.addEventListener("DOMContentLoaded", function () {
  var items = Array.prototype.slice.call(document.querySelectorAll(".reveal"));

  function reveal(el) {
    el.classList.add("is-in");
  }

  // Anything already on screen (or just above the fold) shows immediately.
  items.forEach(function (el) {
    var rect = el.getBoundingClientRect();
    if (rect.top < window.innerHeight + 200) reveal(el);
  });

  if (!("IntersectionObserver" in window)) {
    items.forEach(reveal);
    return;
  }

  var io = new IntersectionObserver(
    function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) {
          reveal(entry.target);
          io.unobserve(entry.target);
        }
      });
    },
    { rootMargin: "0px 0px -5% 0px", threshold: 0.02 }
  );

  items.forEach(function (el) {
    if (!el.classList.contains("is-in")) io.observe(el);
  });

  // Highlight Contact in sidebar when on #contact or scrolled to #contact
  var contactEl = document.getElementById("contact");
  var homeLink = document.querySelector('.rail-link[href$="index.html"], .rail-link[href="/"]');
  var contactLink = document.querySelector('.rail-link[href$="#contact"]');

  function setContactActive(isContact) {
    if (!homeLink || !contactLink) return;
    homeLink.classList.toggle("active", !isContact);
    contactLink.classList.toggle("active", isContact);
  }

  if (contactEl && homeLink && contactLink) {
    if (window.location.hash === "#contact") setContactActive(true);
    window.addEventListener("hashchange", function () {
      setContactActive(window.location.hash === "#contact");
    });

    if ("IntersectionObserver" in window) {
      var contactObserver = new IntersectionObserver(
        function (entries) {
          entries.forEach(function (entry) {
            setContactActive(entry.isIntersecting);
          });
        },
        { threshold: 0.25 }
      );
      contactObserver.observe(contactEl);
    }
  }
});
