/* Advanced interactions: scroll progress, cursor spotlight, live ticker,
   Ctrl+K command palette, card tilt, live pair-spread playground.
   Hand-written, no libraries. */
(function () {
  "use strict";
  var reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  /* ---------- scroll progress ---------- */
  var prog = document.createElement("div");
  prog.id = "scrollbar-progress";
  document.body.appendChild(prog);
  function onScroll() {
    var h = document.documentElement;
    var max = h.scrollHeight - h.clientHeight;
    prog.style.width = (max > 0 ? (h.scrollTop / max) * 100 : 0) + "%";
  }
  addEventListener("scroll", onScroll, { passive: true }); onScroll();

  /* ---------- cursor spotlight ---------- */
  if (!reduced && matchMedia("(pointer:fine)").matches) {
    var spot = document.createElement("div"); spot.id = "spot";
    document.body.appendChild(spot);
    var tx = innerWidth / 2, ty = innerHeight / 3, cx = tx, cy = ty, raf = null;
    addEventListener("mousemove", function (e) { tx = e.clientX; ty = e.clientY; if (!raf) raf = requestAnimationFrame(loop); }, { passive: true });
    function loop() {
      cx += (tx - cx) * 0.12; cy += (ty - cy) * 0.12;
      spot.style.left = cx + "px"; spot.style.top = cy + "px";
      if (Math.abs(tx - cx) > 1 || Math.abs(ty - cy) > 1) raf = requestAnimationFrame(loop); else raf = null;
    }
  }

  /* ---------- nav hint + palette ---------- */
  var NAV = [
    ["index.html", "Home — findings & explore", "START"],
    ["scenes.html", "All scenes index", "INDEX"],
    ["autopsy.html", "Autopsy — one planted pair cut open", "SYNTHETIC"],
    ["constellation.html", "Constellation — 45 planted pairs", "SYNTHETIC"],
    ["tether_3d.html", "Tether 3D — planted pairs in 3D", "3D"],
    ["luck_machine.html", "Luck Machine — 5,000 random-timing nulls", "REAL"],
    ["luck_machine_3d.html", "Luck Machine 3D — summary", "REAL · 3D"],
    ["order_book_city.html", "Order Book City", "SCENE"],
    ["spectrum.html", "Spectrum — every trial by method", "REAL"],
    ["strategy_graveyard.html", "Strategy Graveyard — sorted trials", "REAL"],
    ["symbol_atlas.html", "Symbol Atlas — vol vs drawdown", "REAL"],
    ["parameter_terrain.html", "Parameter Terrain — threshold grid", "REAL"]
  ];
  var navEl = document.querySelector(".tnav");
  if (navEl) {
    var hint = document.createElement("span");
    hint.className = "kbd-hint"; hint.innerHTML = "press <kbd>Ctrl</kbd>+<kbd>K</kbd> to jump";
    navEl.parentNode.insertBefore(hint, navEl);
  }
  var pal = document.createElement("div"); pal.id = "palette";
  pal.setAttribute("role", "dialog"); pal.setAttribute("aria-label", "Jump to page");
  pal.innerHTML = '<div class="box"><input id="palInput" type="text" placeholder="Type to jump to a scene… (esc to close)" autocomplete="off"><div class="list" id="palList"></div></div>';
  document.body.appendChild(pal);
  var palInput = pal.querySelector("#palInput"), palList = pal.querySelector("#palList"), sel = 0, shown = NAV.slice();
  function renderPal() {
    palList.innerHTML = shown.map(function (n, i) {
      return '<div class="item' + (i === sel ? " sel" : "") + '" data-i="' + i + '"><span>' + n[1] + "</span><small>" + n[2] + "</small></div>";
    }).join("") || '<div class="item">No match</div>';
    palList.querySelectorAll(".item[data-i]").forEach(function (el) {
      el.addEventListener("click", function () { location.href = shown[+el.dataset.i][0]; });
      el.addEventListener("mouseenter", function () { sel = +el.dataset.i; renderPal(); });
    });
  }
  function openPal() { pal.classList.add("open"); palInput.value = ""; shown = NAV.slice(); sel = 0; renderPal(); setTimeout(function () { palInput.focus(); }, 30); }
  function closePal() { pal.classList.remove("open"); }
  addEventListener("keydown", function (e) {
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") { e.preventDefault(); pal.classList.contains("open") ? closePal() : openPal(); }
    if (!pal.classList.contains("open")) return;
    if (e.key === "Escape") closePal();
    if (e.key === "ArrowDown") { e.preventDefault(); sel = Math.min(sel + 1, shown.length - 1); renderPal(); }
    if (e.key === "ArrowUp") { e.preventDefault(); sel = Math.max(sel - 1, 0); renderPal(); }
    if (e.key === "Enter" && shown[sel]) location.href = shown[sel][0];
  });
  pal.addEventListener("click", function (e) { if (e.target === pal) closePal(); });
  palInput.addEventListener("input", function () {
    var q = palInput.value.toLowerCase();
    shown = NAV.filter(function (n) { return (n[1] + " " + n[2]).toLowerCase().indexOf(q) > -1; });
    sel = 0; renderPal();
  });

  /* ---------- live ticker (real universe from results, refreshed values are illustrative drift) ---------- */
  var tick = document.createElement("div"); tick.className = "ticker"; tick.setAttribute("aria-hidden", "true");
  tick.innerHTML = '<div class="ticker-track" id="tickTrack">loading universe…</div>';
  var main = document.querySelector("main");
  if (main) main.parentNode.insertBefore(tick, main);
  fetch("results/symbol_atlas.json").then(function (r) { return r.json(); }).then(function (d) {
    var arr = (d && d.rows) || [];
    if (!arr.length) throw 0;
    var items = arr.slice(0, 30).map(function (s) {
      var sym = s.symbol || "?";
      var vol = s.vol_ann != null ? Math.round(s.vol_ann * 100) : null;
      var dd = s.max_drawdown != null ? Math.round(s.max_drawdown * 100) : null;
      var mid = vol != null ? ("vol " + vol + "%") : "";
      var cls = dd != null && dd > -40 ? "up" : "down";
      return "<b>" + sym + "</b> " + mid + (dd != null ? ' <span class="' + cls + '">dd ' + dd + "%</span>" : "");
    }).join('<span class="sep">◆</span>');
    var html = items + '<span class="sep">◆</span>';
    document.getElementById("tickTrack").innerHTML = html + html;
  }).catch(function () {
    var f = "DISTANCE +12.5% ◆ DEFLATED SHARPE 0.37 / 0.95 ◆ HEALTHY PAIRS STILL LINKED 9.8% ◆ METHODS TESTED 6 ◆ TRIALS LOGGED 15 ◆ ";
    document.getElementById("tickTrack").textContent = f + f;
  });

  /* ---------- card tilt ---------- */
  if (!reduced && matchMedia("(pointer:fine)").matches) {
    document.querySelectorAll(".tile,.stat").forEach(function (el) {
      el.addEventListener("mousemove", function (e) {
        var r = el.getBoundingClientRect();
        var x = (e.clientX - r.left) / r.width - 0.5, y = (e.clientY - r.top) / r.height - 0.5;
        el.style.transform = "perspective(700px) rotateX(" + (-y * 7) + "deg) rotateY(" + (x * 9) + "deg) translateY(-2px)";
      });
      el.addEventListener("mouseleave", function () { el.style.transform = ""; });
    });
  }

  /* ---------- rich tooltips for chart marks ---------- */
  var tip = document.createElement("div");
  tip.style.cssText = "position:fixed;z-index:400;pointer-events:none;background:#FFFFFF;border:1px solid #C9D2E6;color:#0A1128;font:12px 'IBM Plex Mono',monospace;padding:8px 11px;border-radius:8px;max-width:320px;display:none;box-shadow:0 12px 30px rgba(0,0,0,.5)";
  document.body.appendChild(tip);
  document.querySelectorAll("svg").forEach(function (svg) {
    svg.querySelectorAll("circle,rect,path,line").forEach(function (el) {
      var t = el.querySelector ? el.querySelector("title") : null;
      if (!t || !t.textContent) return;
      el.style.cursor = "pointer";
      el.addEventListener("mousemove", function (e) {
        tip.textContent = t.textContent; tip.style.display = "block";
        tip.style.left = Math.min(e.clientX + 14, innerWidth - 330) + "px";
        tip.style.top = (e.clientY + 16) + "px";
      });
      el.addEventListener("mouseleave", function () { tip.style.display = "none"; });
    });
  });

  /* ---------- LIVE PLAYGROUND: pair spread simulator ---------- */
  var host = document.getElementById("playground");
  if (!host) return;
  host.innerHTML =
    '<div class="playground"><h3 style="margin-top:0">Live playground — stretch a pair, watch it snap back (or break)</h3>' +
    '<p class="muted" style="margin-top:0">A simulated spread. Drag the sliders: mean-reversion speed decides whether the pair heals; a break day cuts the link for good. The dashed lines are your entry bands.</p>' +
    '<div class="pg-grid"><div><svg id="pgChart" viewBox="0 0 720 330" role="img" aria-label="Simulated pair spread chart"></svg>' +
    '<div class="legend"><span><i style="background:#4C6FFF"></i>spread</span><span><i style="background:#FFB020"></i>entry bands</span><span><i style="background:#FF4D4D"></i>break day</span></div></div>' +
    '<div>' +
    ctl("pgTheta", "Mean-reversion speed θ", 0.01, 0.30, 0.005, 0.08, "0.000") +
    ctl("pgEntry", "Entry band (±σ)", 0.5, 3.5, 0.1, 2.0, "0.0") +
    ctl("pgBreak", "Break day (0 = never)", 0, 720, 10, 0, "0") +
    '<div class="ctl"><label>Shock size</label><div class="seg" id="pgShock">' +
    '<button data-v="2">2σ shock</button><button data-v="4" class="on">4σ shock</button><button data-v="7">7σ shock</button></div></div>' +
    '<div class="pg-read">' +
    '<div class="cell"><div class="n reveal-num" id="pgHalf">—</div><div class="l">Half-life (days)</div></div>' +
    '<div class="cell"><div class="n reveal-num" id="pgVerdict">—</div><div class="l">Outcome at day 720</div></div>' +
    '<div class="cell"><div class="n reveal-num" id="pgMax">—</div><div class="l">Max stretch (σ)</div></div>' +
    '<div class="cell"><div class="n reveal-num" id="pgDays">—</div><div class="l">Days beyond entry band</div></div>' +
    "</div></div></div></div>";
  function ctl(id, label, min, max, step, val, dec) {
    return '<div class="ctl"><label for="' + id + '"><span>' + label + '</span><output id="' + id + 'Out"></output></label>' +
      '<input type="range" id="' + id + '" min="' + min + '" max="' + max + '" step="' + step + '" value="' + val + '"></div>';
  }
  var $ = function (id) { return document.getElementById(id); };
  var shock = 4;
  $("pgShock").querySelectorAll("button").forEach(function (b) {
    b.addEventListener("click", function () {
      $("pgShock").querySelectorAll("button").forEach(function (x) { x.classList.remove("on"); });
      b.classList.add("on"); shock = +b.dataset.v; draw();
    });
  });
  ["pgTheta", "pgEntry", "pgBreak"].forEach(function (id) { $(id).addEventListener("input", draw); });

  function rng(seed) { var s = seed >>> 0; return function () { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; }; }
  function draw() {
    var theta = +$("pgTheta").value, entry = +$("pgEntry").value, brk = Math.round(+$("pgBreak").value);
    var N = 720, W = 720, H = 330, padL = 44, padR = 14, padT = 16, padB = 30;
    var rnd = rng(12345), x = 0, pts = [], maxAbs = 0, beyond = 0;
    var vol = 0.55;
    for (var i = 0; i < N; i++) {
      var pull = (brk > 0 && i >= brk) ? 0 : theta;
      x += -pull * x + (rnd() - 0.5) * 2 * vol * 0.55;
      if (i === 240) x += shock; /* the shock being tested */
      /* rescale so stationary sd ≈ 1σ pre-break */
      pts.push(x);
    }
    var sd = 0;
    for (var j = 0; j < 240; j++) sd += pts[j] * pts[j];
    sd = Math.sqrt(sd / 240) || 1;
    var k = 1 / sd;
    for (var m = 0; m < N; m++) {
      pts[m] *= k;
      var a = Math.abs(pts[m]);
      if (a > maxAbs) maxAbs = a;
      if (a > entry) beyond++;
    }
    function X(i) { return padL + (W - padL - padR) * i / (N - 1); }
    var LIM = Math.max(4.6, maxAbs * 1.08);
    function Y(v) { return padT + (H - padT - padB) * (1 - (v + LIM) / (2 * LIM)); }
    var s = "";
    [2, 1, 0, -1, -2].forEach(function (g) {
      s += '<line x1="' + padL + '" y1="' + Y(g) + '" x2="' + (W - padR) + '" y2="' + Y(g) + '" stroke="' + (g === 0 ? "#C9D2E6" : "#E3E8F3") + '" stroke-width="1"/>' +
        '<text x="' + (padL - 8) + '" y="' + (Y(g) + 4) + '" font-size="11" fill="#4A5573" text-anchor="end" font-family="IBM Plex Mono,monospace">' + (g > 0 ? "+" : "") + g + "σ</text>";
    });
    [0, 180, 360, 540, 719].forEach(function (d) {
      s += '<text x="' + X(d) + '" y="' + (H - 8) + '" font-size="11" fill="#4A5573" text-anchor="' + (d === 719 ? 'end' : 'middle') + '" font-family="IBM Plex Mono,monospace">day ' + d + "</text>";
    });
    s += '<line x1="' + padL + '" y1="' + Y(entry) + '" x2="' + (W - padR) + '" y2="' + Y(entry) + '" stroke="#FFB020" stroke-width="1.5" stroke-dasharray="6 5"/>';
    s += '<line x1="' + padL + '" y1="' + Y(-entry) + '" x2="' + (W - padR) + '" y2="' + Y(-entry) + '" stroke="#FFB020" stroke-width="1.5" stroke-dasharray="6 5"/>';
    if (brk > 0) s += '<line x1="' + X(brk) + '" y1="' + padT + '" x2="' + X(brk) + '" y2="' + (H - padB) + '" stroke="#FF4D4D" stroke-width="2"/>' +
      '<text x="' + (X(brk) + 6) + '" y="' + (padT + 14) + '" font-size="11" fill="#FF4D4D" font-family="IBM Plex Mono,monospace">break · day ' + brk + "</text>";
    var d = "M" + X(0) + "," + Y(pts[0]);
    for (var q = 1; q < N; q++) d += " L" + X(q).toFixed(1) + "," + Y(pts[q]).toFixed(1);
    s += '<path d="' + d + '" fill="none" stroke="#4C6FFF" stroke-width="2"/>';
    s += '<circle cx="' + X(240) + '" cy="' + Y(pts[240]) + '" r="4" fill="#FFB020"><title>Shock lands here: +' + shock + 'σ raw, ' + pts[240].toFixed(1) + 'σ after scaling</title></circle>';
    $("pgChart").innerHTML = s;
    var half = theta > 0 ? Math.log(0.5) / Math.log(1 - theta) : Infinity;
    $("pgHalf").textContent = isFinite(half) ? half.toFixed(0) + "d" : "never";
    $("pgMax").textContent = maxAbs.toFixed(1) + "σ";
    $("pgDays").textContent = beyond + "d";
    var end = pts[N - 1];
    var v = $("pgVerdict");
    if (brk > 0 && Math.abs(end) > entry) { v.textContent = "BROKEN"; v.style.color = "#FF4D4D"; }
    else if (Math.abs(end) <= 0.5) { v.textContent = "HEALED"; v.style.color = "#1F9D6B"; }
    else { v.textContent = "STRETCHED"; v.style.color = "#FFB020"; }
    [["pgTheta", theta.toFixed(3)], ["pgEntry", "±" + entry.toFixed(1) + "σ"], ["pgBreak", brk === 0 ? "never" : "day " + brk]].forEach(function (pair) {
      var inp = $(pair[0]); $(pair[0] + "Out").textContent = pair[1];
      inp.style.setProperty("--p", ((inp.value - inp.min) / (inp.max - inp.min) * 100) + "%");
    });
  }
  draw();
})();
