/* Shared chart tools for the TETHER pages (SYNTHETIC and REAL charts alike).
 * For every inline SVG chart on the page this adds:
 *  - a toolbar with Zoom in, Zoom out, Reset and Save PNG;
 *  - keyboard focus on every mark that has a <title> (Tab to it; the title is read out);
 *  - Save PNG: draws the chart to a canvas and downloads it.
 * No network access. Works without JavaScript for the charts themselves.
 */
(function () {
  "use strict";
  var PAPER = "#F5F7FB";

  function baseViewBox(svg) {
    if (!svg.dataset.baseVb) {
      svg.dataset.baseVb = svg.getAttribute("viewBox") || "0 0 760 360";
      svg.dataset.zoom = "1";
    }
    return svg.dataset.baseVb.split(/\s+/).map(Number);
  }

  function setZoom(svg, z) {
    var vb = baseViewBox(svg);
    z = Math.max(1, Math.min(4, z));
    var w = vb[2] / z, h = vb[3] / z;
    var x = vb[0] + (vb[2] - w) / 2, y = vb[1] + (vb[3] - h) / 2;
    svg.setAttribute("viewBox", [x, y, w, h].join(" "));
    svg.dataset.zoom = String(z);
    var label = svg.parentNode.querySelector(".ct-zoom-label");
    if (label) label.textContent = Math.round(z * 100) + "%";
  }

  function savePng(svg, name) {
    var vb = baseViewBox(svg);
    var scale = 2;
    var clone = svg.cloneNode(true);
    clone.setAttribute("viewBox", vb.join(" "));
    clone.setAttribute("width", vb[2]);
    clone.setAttribute("height", vb[3]);
    clone.setAttribute("xmlns", "http://www.w3.org/2000/svg");
    var bg = document.createElementNS("http://www.w3.org/2000/svg", "rect");
    bg.setAttribute("x", vb[0]); bg.setAttribute("y", vb[1]);
    bg.setAttribute("width", vb[2]); bg.setAttribute("height", vb[3]);
    bg.setAttribute("fill", PAPER);
    clone.insertBefore(bg, clone.firstChild);
    var xml = new XMLSerializer().serializeToString(clone);
    var url = URL.createObjectURL(new Blob([xml], { type: "image/svg+xml;charset=utf-8" }));
    var img = new Image();
    img.onload = function () {
      var c = document.createElement("canvas");
      c.width = vb[2] * scale; c.height = vb[3] * scale;
      var ctx = c.getContext("2d");
      ctx.fillStyle = PAPER; ctx.fillRect(0, 0, c.width, c.height);
      ctx.drawImage(img, 0, 0, c.width, c.height);
      URL.revokeObjectURL(url);
      c.toBlob(function (blob) {
        var a = document.createElement("a");
        a.href = URL.createObjectURL(blob);
        a.download = name;
        document.body.appendChild(a);
        a.click();
        setTimeout(function () { URL.revokeObjectURL(a.href); a.remove(); }, 0);
      }, "image/png");
    };
    img.onerror = function () { URL.revokeObjectURL(url); alert("Could not export this chart as PNG."); };
    img.src = url;
  }

  function makeButton(text, label, onClick) {
    var b = document.createElement("button");
    b.type = "button";
    b.className = "ct-btn";
    b.textContent = text;
    b.setAttribute("aria-label", label);
    b.addEventListener("click", onClick);
    return b;
  }

  function init() {
    var page = (location.pathname.split("/").pop() || "chart").replace(/\.html?$/, "");
    var svgs = Array.prototype.filter.call(document.querySelectorAll("svg"), function (s) {
      return !s.closest("#view3d") && s.getAttribute("viewBox") && !s.dataset.ctDone;
    });
    svgs.forEach(function (svg, i) {
      svg.dataset.ctDone = "1";
      baseViewBox(svg);
      var bar = document.createElement("div");
      bar.className = "ct-bar";
      bar.setAttribute("role", "toolbar");
      bar.setAttribute("aria-label", "Chart tools");
      var label = document.createElement("span");
      label.className = "ct-zoom-label";
      label.textContent = "100%";
      bar.appendChild(makeButton("+", "Zoom in", function () { setZoom(svg, Number(svg.dataset.zoom) * 1.25); }));
      bar.appendChild(makeButton("−", "Zoom out", function () { setZoom(svg, Number(svg.dataset.zoom) / 1.25); }));
      bar.appendChild(makeButton("Reset", "Reset zoom", function () { setZoom(svg, 1); }));
      bar.appendChild(label);
      bar.appendChild(makeButton("Save PNG", "Save this chart as a PNG", function () {
        savePng(svg, page + (svgs.length > 1 ? "-" + (i + 1) : "") + ".png");
      }));
      svg.parentNode.insertBefore(bar, svg);
      // Keyboard: every mark with a title can take focus and reads its title.
      svg.querySelectorAll("circle, rect, path").forEach(function (m) {
        var t = m.querySelector("title");
        if (!t) return;
        m.setAttribute("tabindex", "0");
        m.setAttribute("role", "img");
        m.setAttribute("aria-label", t.textContent);
      });
    });
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
