/* Blakes Sheds - small progressive enhancements. The site works without JS. */
(function () {
  "use strict";
  var header = document.querySelector("[data-header]");
  var toggle = document.querySelector("[data-nav-toggle]");
  if (toggle && header) {
    toggle.addEventListener("click", function () {
      var open = header.classList.toggle("nav-open");
      toggle.setAttribute("aria-expanded", open ? "true" : "false");
    });
  }
  document.querySelectorAll("[data-sub-toggle]").forEach(function (btn) {
    btn.addEventListener("click", function (e) {
      e.stopPropagation();
      var open = btn.getAttribute("aria-expanded") === "true";
      btn.setAttribute("aria-expanded", open ? "false" : "true");
    });
  });
  document.addEventListener("click", function (e) {
    document.querySelectorAll('[data-sub-toggle][aria-expanded="true"]').forEach(function (btn) {
      if (!btn.parentNode.contains(e.target) && window.matchMedia("(min-width: 961px)").matches) btn.setAttribute("aria-expanded", "false");
    });
  });
  document.addEventListener("keydown", function (e) {
    if (e.key !== "Escape") return;
    document.querySelectorAll('[data-sub-toggle][aria-expanded="true"]').forEach(function (btn) {
      btn.setAttribute("aria-expanded", "false"); btn.focus();
    });
    if (header && header.classList.contains("nav-open")) { header.classList.remove("nav-open"); toggle.setAttribute("aria-expanded", "false"); toggle.focus(); }
  });

  /* lightbox */
  var links = Array.prototype.slice.call(document.querySelectorAll("[data-lightbox]"));
  if (links.length && "HTMLDialogElement" in window) {
    var dlg = document.createElement("dialog");
    dlg.className = "lb";
    dlg.setAttribute("aria-label", "Photo viewer");
    dlg.innerHTML = '<img alt=""><p class="lb-count" aria-live="polite"></p>' +
      '<button type="button" class="lb-btn lb-close" aria-label="Close"><svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M18 6 6 18M6 6l12 12"/></svg></button>' +
      '<button type="button" class="lb-btn lb-prev" aria-label="Previous photo"><svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="m15 18-6-6 6-6"/></svg></button>' +
      '<button type="button" class="lb-btn lb-next" aria-label="Next photo"><svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="m9 18 6-6-6-6"/></svg></button>';
    document.body.appendChild(dlg);
    var img = dlg.querySelector("img"), count = dlg.querySelector(".lb-count"), idx = 0, last = null;
    function show(i) {
      idx = (i + links.length) % links.length;
      var a = links[idx], src = a.querySelector("img");
      img.src = a.getAttribute("href");
      img.alt = src ? src.alt : "";
      count.textContent = "Photo " + (idx + 1) + " of " + links.length;
    }
    links.forEach(function (a, i) {
      a.addEventListener("click", function (e) {
        e.preventDefault(); last = a; show(i); dlg.showModal();
      });
    });
    dlg.querySelector(".lb-close").addEventListener("click", function () { dlg.close(); });
    dlg.querySelector(".lb-prev").addEventListener("click", function () { show(idx - 1); });
    dlg.querySelector(".lb-next").addEventListener("click", function () { show(idx + 1); });
    dlg.addEventListener("click", function (e) { if (e.target === dlg) dlg.close(); });
    dlg.addEventListener("keydown", function (e) {
      if (e.key === "ArrowLeft") show(idx - 1);
      if (e.key === "ArrowRight") show(idx + 1);
    });
    dlg.addEventListener("close", function () { if (last) last.focus(); });
    var sx = null;
    dlg.addEventListener("touchstart", function (e) { sx = e.touches[0].clientX; }, { passive: true });
    dlg.addEventListener("touchend", function (e) {
      if (sx === null) return; var dx = e.changedTouches[0].clientX - sx;
      if (Math.abs(dx) > 50) show(idx + (dx < 0 ? 1 : -1)); sx = null;
    });
  }

  /* contact form: opens the visitor's email app with the message filled in */
  var form = document.querySelector("[data-mailto-form]");
  if (form) {
    form.addEventListener("submit", function (e) {
      e.preventDefault();
      if (!form.reportValidity()) return;
      var to = form.getAttribute("data-mailto-form");
      var v = function (n) { return (form.elements[n] && form.elements[n].value || "").trim(); };
      var body = v("message") + "\n\nName: " + v("name") + "\nPhone: " + v("phone") + "\nEmail: " + v("email");
      var href = "mailto:" + to + "?subject=" + encodeURIComponent("Website enquiry from " + v("name")) + "&body=" + encodeURIComponent(body);
      window.location.href = href;
      var st = form.querySelector("[data-form-status]");
      if (st) st.textContent = "Your email app should now open with your message. If it doesn't, please call us on 01384 456800 or email " + to + ".";
    });
  }

  /* gentle reveal on scroll */
  if ("IntersectionObserver" in window && window.matchMedia("(prefers-reduced-motion: no-preference)").matches) {
    var els = document.querySelectorAll(".cat-card, .pillar, .svc, .fb-grid li");
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) { if (en.isIntersecting) { en.target.classList.add("in"); io.unobserve(en.target); } });
    }, { rootMargin: "0px 0px -8% 0px" });
    els.forEach(function (el) { el.classList.add("reveal"); io.observe(el); });
  }
})();
