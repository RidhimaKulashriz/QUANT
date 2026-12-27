/* TETHER theme runtime: top nav, footer, dark-safe SVG recolor, smooth anchor
   scrolling, scroll-reveal. Plain hand-written JS, no libraries. */
(function () {
  "use strict";
  var here = (location.pathname.split("/").pop() || "index.html").toLowerCase();
  if (here === "" || here === "/") here = "index.html";

  var NAV = [
    ["index.html", "HOME"],
    ["scenes.html", "SCENES"],
    ["autopsy.html", "AUTOPSY"],
    ["constellation.html", "CONSTELLATION"],
    ["tether_3d.html", "TETHER 3D"],
    ["luck_machine.html", "LUCK MACHINE"],
    ["luck_machine_3d.html", "LUCK 3D"],
    ["order_book_city.html", "ORDER BOOK CITY"],
    ["spectrum.html", "SPECTRUM"],
    ["strategy_graveyard.html", "GRAVEYARD"],
    ["symbol_atlas.html", "SYMBOL ATLAS"],
    ["parameter_terrain.html", "PARAMETER TERRAIN"]
  ];

  /* ---------- top bar ---------- */
  var bar = document.createElement("header");
  bar.className = "tbar";
  var links = NAV.map(function (n) {
    var on = n[0] === here ? ' class="on" aria-current="page"' : "";
    return '<a href="' + n[0] + '"' + on + ">" + n[1] + "</a>";
  }).join("");
  bar.innerHTML =
    '<div class="tbar-in">' +
    '<a class="brand" href="index.html"><span class="dot"></span>TETHER <small>PAIRS RESEARCH</small></a>' +
    '<nav class="tnav" aria-label="Site">' + links + "</nav></div>";
  document.body.insertBefore(bar, document.body.firstChild);

  /* keep the current page visible in the (scrollable) nav */
  var onLink = bar.querySelector(".tnav a.on");
  if (onLink && onLink.scrollIntoView) {
    try { onLink.scrollIntoView({ inline: "center", block: "nearest" }); } catch (e) {}
  }

  /* ---------- footer ---------- */
  var foot = document.createElement("footer");
  foot.className = "tfoot";
  foot.innerHTML =
    '<div class="tfoot-in"><span>TETHER — do pairs that move together keep moving together?</span>' +
    '<span><a href="index.html">Home</a> · <a href="scenes.html">All scenes</a> · ' +
    '<a href="https://github.com/RidhimaKulashriz/QUANT" rel="noopener">GitHub repo</a></span>' +
    "<span>Historical research. Not trading advice.</span></div>";
  document.body.appendChild(foot);

  /* ---------- dark-safe SVG recolor ----------
     Charts were generated with light-theme ink (#0A1128) and pale grid lines.
     Remap presentation attributes + inline styles to dark-safe tones so text
     stays readable on the dark background. Data colors (cobalt/amber/red) stay. */
  var MAP = {
    "#0a1128": "#DCE6FA", /* ink text / dark strokes -> light */
    "#4a5573": "#93A4C8", /* secondary text -> muted light */
    "#f5f7fb": "#0D1526", /* page bg fills -> panel */
    "#e3e8f3": "#26365B", /* grid lines -> dark line */
    "#d8deea": "#26365B", /* card borders */
    "#ffffff": "#111C33", /* white fills -> panel2 */
    "#8a93a6": "#7C8AA8"  /* grey data -> muted (still distinct from cobalt) */
  };
  function swap(v) {
    if (!v) return v;
    var key = String(v).trim().toLowerCase();
    return MAP[key] || v;
  }
  document.querySelectorAll("svg").forEach(function (svg) {
    svg.querySelectorAll("*").forEach(function (el) {
      ["fill", "stroke", "stop-color"].forEach(function (attr) {
        if (el.hasAttribute(attr)) el.setAttribute(attr, swap(el.getAttribute(attr)));
      });
      if (el.style) {
        ["fill", "stroke", "color", "stopColor"].forEach(function (prop) {
          try {
            var cur = el.style[prop];
            if (cur) el.style[prop] = swap(cur);
          } catch (e) {}
        });
      }
    });
    /* SVG <text> defaults to black when no fill is set */
    svg.querySelectorAll("text").forEach(function (t) {
      if (!t.hasAttribute("fill") && !(t.style && t.style.fill)) t.setAttribute("fill", "#DCE6FA");
    });
  });

  /* ---------- smooth scrolling for in-page anchors ---------- */
  var reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  document.querySelectorAll('a[href^="#"]').forEach(function (a) {
    a.addEventListener("click", function (ev) {
      var id = a.getAttribute("href");
      if (id.length < 2) return;
      var target = document.querySelector(id);
      if (!target) return;
      ev.preventDefault();
      target.scrollIntoView({ behavior: reduced ? "auto" : "smooth", block: "start" });
      history.replaceState(null, "", id);
    });
  });

  /* ---------- reveal on scroll ---------- */
  var blocks = document.querySelectorAll("main > *");
  blocks.forEach(function (el) {
    if (el.tagName === "H1" || el.tagName === "P") return; /* keep the opening readable */
    el.classList.add("rv");
  });
  if ("IntersectionObserver" in window && !reduced) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (en.isIntersecting) { en.target.classList.add("in"); io.unobserve(en.target); }
      });
    }, { threshold: 0.08, rootMargin: "0px 0px -6% 0px" });
    document.querySelectorAll(".rv").forEach(function (el) { io.observe(el); });
  } else {
    document.querySelectorAll(".rv").forEach(function (el) { el.classList.add("in"); });
  }

  /* ---------- animate stat counters + progress bars on landing ---------- */
  document.querySelectorAll("[data-count]").forEach(function (el) {
    var end = parseFloat(el.getAttribute("data-count"));
    var dec = (el.getAttribute("data-dec") || "0") * 1;
    var pre = el.getAttribute("data-pre") || "";
    var suf = el.getAttribute("data-suf") || "";
    function render(v) { el.textContent = pre + v.toFixed(dec) + suf; }
    if (reduced || !("IntersectionObserver" in window)) { render(end); return; }
    var done = false;
    var io2 = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (!en.isIntersecting || done) return;
        done = true; io2.disconnect();
        var t0 = null;
        function step(ts) {
          if (!t0) t0 = ts;
          var p = Math.min((ts - t0) / 1100, 1);
          var e = 1 - Math.pow(1 - p, 3);
          render(end * e);
          if (p < 1) requestAnimationFrame(step);
        }
        requestAnimationFrame(step);
      });
    }, { threshold: 0.4 });
    io2.observe(el);
  });
  document.querySelectorAll(".prog > i[data-w]").forEach(function (el) {
    var w = el.getAttribute("data-w");
    el.style.width = "0%";
    if (reduced) { el.style.width = w + "%"; return; }
    var io3 = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (en.isIntersecting) { el.style.width = w + "%"; io3.disconnect(); }
      });
    }, { threshold: 0.4 });
    io3.observe(el);
  });
})();
