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

  // Highlight Home / Projects / Contact in sidebar on index.html
  var projectsEl = document.getElementById("projects");
  var contactEl = document.getElementById("contact");
  var homeLink = document.querySelector('.rail-link[href$="index.html"], .rail-link[href="/"]');
  var projectsLink = document.querySelector('.rail-link[href$="#projects"]');
  var contactLink = document.querySelector('.rail-link[href$="#contact"]');

  function setSectionActive(section) {
    if (homeLink) homeLink.classList.toggle("active", section === "home");
    if (projectsLink) projectsLink.classList.toggle("active", section === "projects");
    if (contactLink) contactLink.classList.toggle("active", section === "contact");
  }

  function syncFromHash() {
    if (window.location.hash === "#contact") setSectionActive("contact");
    else if (window.location.hash === "#projects") setSectionActive("projects");
    else setSectionActive("home");
  }

  if (contactEl && projectsEl && homeLink) {
    syncFromHash();
    window.addEventListener("hashchange", syncFromHash);

    homeLink.addEventListener("click", function (e) {
      e.preventDefault();
      window.scrollTo({ top: 0, behavior: "smooth" });
      history.replaceState(null, "", window.location.pathname);
      setSectionActive("home");
    });

    if (projectsLink) {
      projectsLink.addEventListener("click", function (e) {
        e.preventDefault();
        projectsEl.scrollIntoView({ behavior: "smooth", block: "start" });
        history.replaceState(null, "", "#projects");
        setSectionActive("projects");
      });
    }

    if (contactLink) {
      contactLink.addEventListener("click", function (e) {
        e.preventDefault();
        contactEl.scrollIntoView({ behavior: "smooth", block: "start" });
        history.replaceState(null, "", "#contact");
        setSectionActive("contact");
      });
    }

    if ("IntersectionObserver" in window) {
      var sectionObserver = new IntersectionObserver(
        function (entries) {
          entries.forEach(function (entry) {
            if (!entry.isIntersecting) return;
            if (entry.target === contactEl) setSectionActive("contact");
            else if (entry.target === projectsEl) setSectionActive("projects");
          });
        },
        { threshold: 0.2 }
      );
      sectionObserver.observe(projectsEl);
      sectionObserver.observe(contactEl);
    }

    window.addEventListener("scroll", function () {
      if (window.scrollY < 200) setSectionActive("home");
    }, { passive: true });
  }
});
