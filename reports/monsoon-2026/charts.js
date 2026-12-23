/* Fever Watch season report charts. Hand-rolled inline SVG, no library.
   Data comes from window.FW_DATA (data/season_data.json, embedded at build). */
(function () {
  var D = window.FW_DATA;
  if (!D) return;
  var NS = "http://www.w3.org/2000/svg";
  var GREY = "#B4BDC4", INK = "#30363C", INK2 = "#4F585E", MUTED = "#6E787E", GRID = "#E6ECF2";
  var COL = { weather: "#00968F", dengue: "#D6456A", chik: "#1497B0", malaria: "#6F5FD0", typhoid: "#3661B0",
              warm: "#E4572E", cool: "#2F7FC1", neutral: GREY };
  // fractional week position of the 1st of each month (weeks start 1 Jun)
  var MONTH_TICKS = [["Jun", 0], ["Jul", 30 / 7], ["Aug", 61 / 7], ["Sep", 92 / 7], ["Oct", 122 / 7]];

  function el(tag, attrs, parent) {
    var n = document.createElementNS(NS, tag);
    for (var k in attrs) n.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(n);
    return n;
  }
  function txt(parent, x, y, s, attrs) {
    var a = { x: x, y: y, fill: INK2, "font-size": 12 };
    for (var k in attrs || {}) a[k] = attrs[k];
    var t = el("text", a, parent); t.textContent = s; return t;
  }
  function svgFor(box, h) {
    box.textContent = "";
    var w = box.clientWidth || 600;
    var s = el("svg", { width: w, height: h, viewBox: "0 0 " + w + " " + h, role: "img" }, box);
    return { svg: s, w: w, h: h };
  }
  function fmt(v) { return v == null ? "n/a" : (Math.round(v * 10) / 10).toString(); }
  function signed(v) { var r = Math.round(v); return (r > 0 ? "+" : "") + r; }

  /* ---------- shared tooltip ---------- */
  var tip = document.createElement("div");
  tip.className = "fw-tip"; tip.setAttribute("role", "status"); document.body.appendChild(tip);
  function showTip(evt, title, rows) {
    tip.textContent = "";
    var h = document.createElement("div"); h.className = "fw-tip-h"; h.textContent = title; tip.appendChild(h);
    rows.forEach(function (r) {
      var row = document.createElement("div"); row.className = "fw-tip-r";
      var key = document.createElement("span"); key.className = "fw-tip-k"; key.style.background = r.color; row.appendChild(key);
      var v = document.createElement("strong"); v.textContent = r.value; row.appendChild(v);
      var l = document.createElement("span"); l.className = "fw-tip-l"; l.textContent = r.label; row.appendChild(l);
      tip.appendChild(row);
    });
    tip.style.display = "block";
    var x = evt.clientX, y = evt.clientY, tw = tip.offsetWidth, th = tip.offsetHeight;
    var left = x + 14 + tw > window.innerWidth - 8 ? x - tw - 14 : x + 14;
    tip.style.left = Math.max(8, left) + "px";
    tip.style.top = Math.max(8, y - th - 12) + "px";
  }
  function hideTip() { tip.style.display = "none"; }
  function focusTip(node, title, rows) {
    node.setAttribute("tabindex", "0");
    node.addEventListener("focus", function () {
      var b = node.getBoundingClientRect();
      showTip({ clientX: b.left + b.width / 2, clientY: b.top }, title, rows);
    });
    node.addEventListener("blur", hideTip);
  }

  /* ---------- line panel: 2026 in colour, 2025 grey, one 0-100 axis ---------- */
  function linePanel(box, cfg) {
    var H = cfg.height || 210;
    var o = svgFor(box, H), s = o.svg, W = o.w;
    s.setAttribute("aria-label", cfg.aria);
    var m = { l: 30, r: 46, t: 30, b: 26 };
    var n = D.weeks.length, pw = W - m.l - m.r, ph = H - m.t - m.b;
    var X = function (i) { return m.l + (i / (n - 1)) * pw; };
    var Y = function (v) { return m.t + ph - (v / 100) * ph; };
    [0, 50, 100].forEach(function (g) {
      el("line", { x1: m.l, x2: m.l + pw, y1: Y(g), y2: Y(g), stroke: GRID, "stroke-width": 1 }, s);
      txt(s, m.l - 6, Y(g) + 4, String(g), { "text-anchor": "end", fill: MUTED, "font-size": 11 });
    });
    MONTH_TICKS.forEach(function (t) {
      txt(s, X(t[1]), H - 8, t[0], { "text-anchor": t[1] === 0 ? "start" : "middle", fill: MUTED, "font-size": 11, "font-weight": 600 });
    });
    var ends = [];
    cfg.series.forEach(function (se) {
      var d = "", pen = false;
      se.values.forEach(function (v, i) {
        if (v == null) { pen = false; return; }
        d += (pen ? "L" : "M") + X(i).toFixed(1) + " " + Y(v).toFixed(1) + " "; pen = true;
      });
      el("path", { d: d, fill: "none", stroke: se.color, "stroke-width": se.ref ? 2 : 2.5,
                   "stroke-linejoin": "round", "stroke-linecap": "round" }, s);
      var li = se.values.length - 1; while (li > 0 && se.values[li] == null) li--;
      ends.push({ y: Y(se.values[li]), x: X(li), label: se.short, ref: se.ref });
    });
    // direct end labels, nudged apart when they collide
    ends.sort(function (a, b) { return a.y - b.y; });
    for (var k = 1; k < ends.length; k++) if (ends[k].y - ends[k - 1].y < 13) ends[k].y = ends[k - 1].y + 13;
    ends.forEach(function (e) {
      txt(s, e.x + 6, e.y + 4, e.label, { fill: e.ref ? MUTED : INK, "font-size": 11.5, "font-weight": e.ref ? 500 : 700 });
    });
    // peak annotation on the 2026 series
    if (cfg.peak) {
      var se0 = cfg.series[0], pi = 0;
      se0.values.forEach(function (v, i) { if (v != null && v > (se0.values[pi] == null ? -1 : se0.values[pi])) pi = i; });
      var px = X(pi), py = Y(se0.values[pi]);
      el("circle", { cx: px, cy: py, r: 5, fill: se0.color, stroke: "#fff", "stroke-width": 2 }, s);
      var label = cfg.peak + " " + D.weeks[pi];
      var anchor = px > W - 120 ? "end" : (px < 90 ? "start" : "middle");
      txt(s, anchor === "end" ? px + 4 : px, Math.max(12, py - 10), label, { "text-anchor": anchor, fill: INK, "font-size": 11.5, "font-weight": 700 });
    }
    // crosshair + tooltip
    var cross = el("line", { y1: m.t, y2: m.t + ph, stroke: "#9AA5AE", "stroke-width": 1, visibility: "hidden" }, s);
    var dots = cfg.series.map(function (se) { return el("circle", { r: 4, fill: se.color, stroke: "#fff", "stroke-width": 2, visibility: "hidden" }, s); });
    var hit = el("rect", { x: m.l, y: m.t, width: pw, height: ph, fill: "transparent" }, s);
    function at(evt) {
      var r = s.getBoundingClientRect();
      var i = Math.round(((evt.clientX - r.left) - m.l) / pw * (n - 1));
      i = Math.max(0, Math.min(n - 1, i));
      cross.setAttribute("x1", X(i)); cross.setAttribute("x2", X(i)); cross.setAttribute("visibility", "visible");
      var rows = [];
      cfg.series.forEach(function (se, j) {
        var v = se.values[i];
        if (v == null) { dots[j].setAttribute("visibility", "hidden"); return; }
        dots[j].setAttribute("cx", X(i)); dots[j].setAttribute("cy", Y(v)); dots[j].setAttribute("visibility", "visible");
        rows.push({ color: se.color, value: fmt(v), label: se.label });
      });
      if (!rows.length) rows.push({ color: GREY, value: "n/a", label: "no weekly data yet" });
      showTip(evt, "Week of " + D.weeks[i], rows);
    }
    hit.addEventListener("pointermove", at);
    hit.addEventListener("pointerleave", function () { hideTip(); cross.setAttribute("visibility", "hidden"); dots.forEach(function (d) { d.setAttribute("visibility", "hidden"); }); });
  }

  /* ---------- donut: part-to-whole, 3 slices, 2px surface gaps ---------- */
  function donut(box, cfg) {
    box.textContent = "";
    var size = 168, r = 74, rin = 50, cx = size / 2, cy = size / 2;
    var s = el("svg", { width: size, height: size, viewBox: "0 0 " + size + " " + size, role: "img", "aria-label": cfg.aria }, box);
    var total = cfg.slices.reduce(function (a, b) { return a + b.value; }, 0), a0 = -Math.PI / 2;
    cfg.slices.forEach(function (sl) {
      if (!sl.value) return;
      var a1 = a0 + (sl.value / total) * Math.PI * 2, large = a1 - a0 > Math.PI ? 1 : 0;
      var p = function (rad, ang) { return (cx + rad * Math.cos(ang)).toFixed(2) + " " + (cy + rad * Math.sin(ang)).toFixed(2); };
      var d = "M" + p(r, a0) + " A" + r + " " + r + " 0 " + large + " 1 " + p(r, a1) +
              " L" + p(rin, a1) + " A" + rin + " " + rin + " 0 " + large + " 0 " + p(rin, a0) + " Z";
      var path = el("path", { d: d, fill: sl.color, stroke: "#fff", "stroke-width": 2, "class": "fw-hov" }, s);
      var rows = [{ color: sl.color, value: sl.value + " of " + total, label: sl.label }];
      path.addEventListener("pointermove", function (e) { showTip(e, cfg.unit, rows); });
      path.addEventListener("pointerleave", hideTip);
      focusTip(path, cfg.unit, rows);
      a0 = a1;
    });
    txt(s, cx, cy + 4, cfg.center, { "text-anchor": "middle", fill: INK, "font-size": 30, "font-weight": 800 });
    txt(s, cx, cy + 22, cfg.centerSub, { "text-anchor": "middle", fill: MUTED, "font-size": 11.5, "font-weight": 600 });
    var lg = document.createElement("ul"); lg.className = "fw-legend-list";
    cfg.slices.forEach(function (sl) {
      var li = document.createElement("li");
      var sw = document.createElement("span"); sw.className = "sw"; sw.style.background = sl.color; li.appendChild(sw);
      var b = document.createElement("strong"); b.textContent = sl.value; li.appendChild(b);
      li.appendChild(document.createTextNode(" " + sl.label));
      lg.appendChild(li);
    });
    box.appendChild(lg);
  }

  /* ---------- dumbbell: each city, 2025 dot to 2026 dot ---------- */
  function dumbbell(box, cfg) {
    var rows = cfg.rows, rh = 30, top = 24;
    var o = svgFor(box, top + rows.length * rh + 26), s = o.svg, W = o.w;
    s.setAttribute("aria-label", cfg.aria);
    var lw = W < 480 ? 86 : 104, rw = 46, pw = W - lw - rw;
    var X = function (v) { return lw + (v / 100) * pw; };
    [0, 50, 100].forEach(function (g) {
      el("line", { x1: X(g), x2: X(g), y1: top - 6, y2: top + rows.length * rh, stroke: GRID }, s);
      txt(s, X(g), top + rows.length * rh + 16, String(g), { "text-anchor": g === 0 ? "start" : (g === 100 ? "end" : "middle"), fill: MUTED, "font-size": 11 });
    });
    txt(s, W, 12, "Change", { "text-anchor": "end", fill: MUTED, "font-size": 11, "font-weight": 600 });
    rows.forEach(function (r, i) {
      var y = top + i * rh + rh / 2, hl = cfg.highlight.indexOf(r.city) >= 0;
      var g = el("g", { "class": "fw-row" }, s);
      el("rect", { x: 0, y: y - rh / 2, width: W, height: rh, fill: "transparent" }, g);
      txt(g, lw - 10, y + 4, r.city, { "text-anchor": "end", fill: INK, "font-weight": hl ? 700 : 500, "font-size": 12.5 });
      el("line", { x1: X(r.ly), x2: X(r.ty), y1: y, y2: y, stroke: r.change >= 0 ? "#F2B8C6" : "#C9D4DC", "stroke-width": 3, "stroke-linecap": "round" }, g);
      el("circle", { cx: X(r.ly), cy: y, r: 5, fill: GREY, stroke: "#fff", "stroke-width": 2 }, g);
      el("circle", { cx: X(r.ty), cy: y, r: 6, fill: COL.dengue, stroke: "#fff", "stroke-width": 2 }, g);
      txt(g, W, y + 4, signed(r.change), { "text-anchor": "end", fill: INK, "font-weight": 700, "font-size": 12.5 });
      var tr = [{ color: COL.dengue, value: fmt(r.ty), label: "2026, Sep to Oct" }, { color: GREY, value: fmt(r.ly), label: "2025, Sep to Oct" }];
      g.addEventListener("pointermove", function (e) { showTip(e, r.city, tr); });
      g.addEventListener("pointerleave", hideTip);
      focusTip(g, r.city, tr);
    });
  }

  /* ---------- horizontal bars: diverging (change) or ranked (level) ---------- */
  function hbars(box, cfg) {
    var rows = cfg.rows, rh = cfg.rowH || 24, top = 6;
    var o = svgFor(box, top + rows.length * rh + 24), s = o.svg, W = o.w;
    s.setAttribute("aria-label", cfg.aria);
    var lw = cfg.labelW(W), vw = 40, pw = W - lw - vw;
    var min = cfg.diverging ? -cfg.max : 0, X = function (v) { return lw + ((v - min) / (cfg.max - min)) * pw; };
    var ticks = cfg.diverging ? [-cfg.max, 0, cfg.max] : [0, 50, 100];
    ticks.forEach(function (g) {
      el("line", { x1: X(g), x2: X(g), y1: top, y2: top + rows.length * rh, stroke: g === 0 && cfg.diverging ? "#9AA5AE" : GRID }, s);
      txt(s, X(g), top + rows.length * rh + 15, cfg.diverging && g > 0 ? "+" + g : String(g),
          { "text-anchor": g === ticks[0] && !cfg.diverging ? "start" : "middle", fill: MUTED, "font-size": 11 });
    });
    rows.forEach(function (r, i) {
      var v = r[cfg.key], y = top + i * rh, hl = cfg.highlight.indexOf(r[cfg.labelKey]) >= 0;
      var g = el("g", { "class": "fw-row" }, s);
      el("rect", { x: 0, y: y, width: W, height: rh, fill: "transparent" }, g);
      txt(g, lw - 8, y + rh / 2 + 4, r[cfg.labelKey], { "text-anchor": "end", fill: INK, "font-weight": hl ? 700 : 400, "font-size": cfg.fs(W) });
      var x0 = X(cfg.diverging ? 0 : 0), x1 = X(v), bh = rh - 8, by = y + 4;
      var color = cfg.color(r, hl);
      var bx = Math.min(x0, x1), bw = Math.max(Math.abs(x1 - x0), 1.5), rr = Math.min(4, bw / 2);
      // round only the data end
      var right = x1 >= x0, d;
      if (right) d = "M" + bx + " " + by + " H" + (bx + bw - rr) + " Q" + (bx + bw) + " " + by + " " + (bx + bw) + " " + (by + rr) +
                     " V" + (by + bh - rr) + " Q" + (bx + bw) + " " + (by + bh) + " " + (bx + bw - rr) + " " + (by + bh) + " H" + bx + " Z";
      else d = "M" + (bx + bw) + " " + by + " H" + (bx + rr) + " Q" + bx + " " + by + " " + bx + " " + (by + rr) +
               " V" + (by + bh - rr) + " Q" + bx + " " + (by + bh) + " " + (bx + rr) + " " + (by + bh) + " H" + (bx + bw) + " Z";
      el("path", { d: d, fill: color }, g);
      var vl = cfg.diverging ? signed(v) : String(Math.round(v));
      txt(g, right ? x1 + 5 : x1 - 5, y + rh / 2 + 4, vl, { "text-anchor": right ? "start" : "end", fill: INK, "font-weight": hl ? 700 : 500, "font-size": 11.5 });
      var tr = cfg.tip(r, color);
      g.addEventListener("pointermove", function (e) { showTip(e, r[cfg.labelKey], tr); });
      g.addEventListener("pointerleave", hideTip);
      focusTip(g, r[cfg.labelKey], tr);
    });
  }

  /* ---------- small multiples: monthly paired bars per city ---------- */
  function multiples(box, cfg) {
    box.textContent = "";
    Object.keys(cfg.data).forEach(function (city) {
      var cell = document.createElement("div"); cell.className = "fw-mini";
      var h = document.createElement("div"); h.className = "fw-mini-h"; h.textContent = city; cell.appendChild(h);
      var plot = document.createElement("div"); cell.appendChild(plot); box.appendChild(cell);
      var months = Object.keys(cfg.data[city]), H = 150;
      var o = svgFor(plot, H), s = o.svg, W = o.w;
      s.setAttribute("aria-label", city + ": chikungunya lab positivity index by month, 2026 vs 2025");
      var m = { l: 4, r: 4, t: 18, b: 20 }, ph = H - m.t - m.b, gw = (W - m.l - m.r) / months.length;
      var Y = function (v) { return m.t + ph - (v / 100) * ph; };
      el("line", { x1: m.l, x2: W - m.r, y1: Y(0), y2: Y(0), stroke: "#C9D2DA" }, s);
      el("line", { x1: m.l, x2: W - m.r, y1: Y(100), y2: Y(100), stroke: GRID }, s);
      months.forEach(function (mo, i) {
        var v = cfg.data[city][mo], bw = Math.min(18, (gw - 10) / 2), gx = m.l + i * gw + gw / 2;
        [["ly", gx - bw - 1, GREY, "2025"], ["ty", gx + 1, cfg.color, "2026"]].forEach(function (b) {
          var val = v[b[0]] || 0, y = Y(val), hgt = Math.max(Y(0) - y, 1.5), rr = Math.min(4, hgt / 2, bw / 2);
          var d = "M" + b[1] + " " + Y(0) + " V" + (y + rr) + " Q" + b[1] + " " + y + " " + (b[1] + rr) + " " + y +
                  " H" + (b[1] + bw - rr) + " Q" + (b[1] + bw) + " " + y + " " + (b[1] + bw) + " " + (y + rr) + " V" + Y(0) + " Z";
          el("path", { d: d, fill: b[2] }, s);
        });
        txt(s, gx, H - 5, mo, { "text-anchor": "middle", fill: MUTED, "font-size": 11, "font-weight": 600 });
        var hitG = el("rect", { x: gx - gw / 2, y: m.t, width: gw, height: ph, fill: "transparent", "class": "fw-hit" }, s);
        var tr = [{ color: cfg.color, value: fmt(v.ty), label: "2026" }, { color: GREY, value: fmt(v.ly), label: "2025" }];
        hitG.addEventListener("pointermove", function (e) { showTip(e, city + ", " + mo, tr); });
        hitG.addEventListener("pointerleave", hideTip);
        focusTip(hitG, city + ", " + mo, tr);
      });
    });
  }

  /* ---------- chart registry ---------- */
  function S(key, color, label, short, ref) { return { values: key, color: color, label: label, short: short, ref: !!ref }; }
  var CH = {
    dengueWeather: function (b) {
      linePanel(b, { aria: "Mosquito-breeding weather score by week, 2026 vs 2025", peak: "Peak",
        series: [S(D.weather_mosquito.ty, COL.weather, "2026 breeding weather", "2026"), S(D.weather_mosquito.ly, GREY, "2025 breeding weather", "2025", true)] });
    },
    dengueLabs: function (b) {
      linePanel(b, { aria: "Dengue lab positivity index by week, 2026 vs 2025", peak: "Peak",
        series: [S(D.labs_dengue.ty, COL.dengue, "2026 dengue lab index", "2026"), S(D.labs_dengue.ly, GREY, "2025 dengue lab index", "2025", true)] });
    },
    dengueDirection: function (b) {
      var c = D.dengue_direction_counts, n = c.higher + c.similar + c.lower;
      donut(b, { aria: c.higher + " of " + n + " lab cities had higher dengue positivity than last year in September to October",
        unit: "Lab cities, Sep to Oct", center: c.higher + "/" + n, centerSub: "cities higher",
        slices: [{ value: c.higher, color: COL.warm, label: "higher than 2025 (by 10+ points)" },
                 { value: c.similar, color: COL.neutral, label: "about the same (within 10 points)" },
                 { value: c.lower, color: COL.cool, label: "lower than 2025 (by 10+ points)" }] });
    },
    dengueCities: function (b) {
      dumbbell(b, { aria: "Dengue lab positivity index by city, September to October average, 2025 vs 2026", rows: D.dengue_cities_sepoct,
        highlight: ["Ahmedabad", "Bhopal", "Bengaluru", "Pune", "Hyderabad", "Patna", "Kolkata"] });
    },
    searchDirection: function (b) {
      var c = D.dengue_search_direction_counts, n = c.rising + c.steady + c.falling;
      donut(b, { aria: c.rising + " of " + n + " states saw dengue searches rise by more than 5 points", unit: "States",
        center: c.rising + "/" + n, centerSub: "states rising",
        slices: [{ value: c.rising, color: COL.warm, label: "searching more (5+ points up)" },
                 { value: c.steady, color: COL.neutral, label: "about the same (within 5 points)" },
                 { value: c.falling, color: COL.cool, label: "searching less (5+ points down)" }] });
    },
    searchStates: function (b) {
      var hl = ["Maharashtra", "Gujarat", "Karnataka", "Tamil Nadu", "Telangana"];
      hbars(b, { aria: "Change in dengue search interest by state, 2026 vs 2025", rows: D.dengue_search_states, key: "change", labelKey: "state",
        diverging: true, max: 45, highlight: hl, rowH: 22,
        labelW: function (W) { return W < 480 ? 118 : 170; }, fs: function (W) { return W < 480 ? 11 : 12.5; },
        color: function (r, h) { return r.change >= 0 ? (h ? COL.warm : "#F1A68F") : (h ? COL.cool : "#9EC3E3"); },
        tip: function (r, c) { return [{ color: c, value: signed(r.change), label: "change in index points" },
                                        { color: GREY, value: fmt(r.ty) + " vs " + fmt(r.ly), label: "2026 vs 2025 average" }]; } });
    },
    chikLabs: function (b) {
      linePanel(b, { aria: "Chikungunya lab positivity index by week, 2026 vs 2025",
        series: [S(D.labs_chikungunya.ty, COL.chik, "2026 chikungunya lab index", "2026"), S(D.labs_chikungunya.ly, GREY, "2025 chikungunya lab index", "2025", true)] });
    },
    chikCities: function (b) { multiples(b, { data: D.chik_city_monthly, color: COL.chik }); },
    malariaCities: function (b) {
      var hl = ["Mumbai", "Kolkata"];
      hbars(b, { aria: "Malaria lab positivity index by city, September to October 2026", rows: D.malaria_cities_sepoct, key: "ty", labelKey: "city",
        diverging: false, max: 100, highlight: hl, rowH: 28,
        labelW: function (W) { return W < 480 ? 84 : 100; }, fs: function () { return 12.5; },
        color: function (r, h) { return h ? COL.malaria : "#C9C2EF"; },
        tip: function (r, c) { return [{ color: c, value: fmt(r.ty), label: "index, Sep to Oct 2026" },
                                        { color: c, value: "about " + (Math.round(r.ty * 4) / 100).toFixed(2) + "%", label: r.ty >= 100 ? "of tests positive (at or above)" : "of tests positive" }]; } });
    },
    typhoidWeather: function (b) {
      linePanel(b, { aria: "Waterborne-illness weather score by week, 2026 vs 2025", peak: "Peak",
        series: [S(D.weather_waterborne.ty, COL.weather, "2026 waterborne weather", "2026"), S(D.weather_waterborne.ly, GREY, "2025 waterborne weather", "2025", true)] });
    },
    typhoidLabs: function (b) {
      linePanel(b, { aria: "Typhoid lab positivity index by week, 2026 vs 2025", peak: "Peak",
        series: [S(D.labs_typhoid.ty, COL.typhoid, "2026 typhoid lab index", "2026"), S(D.labs_typhoid.ly, GREY, "2025 typhoid lab index", "2025", true)] });
    }
  };

  function renderAll() {
    var boxes = document.querySelectorAll("[data-chart]");
    for (var i = 0; i < boxes.length; i++) { var f = CH[boxes[i].getAttribute("data-chart")]; if (f) f(boxes[i]); }
  }
  renderAll();
  var lastW = window.innerWidth, t;
  window.addEventListener("resize", function () {
    if (window.innerWidth === lastW) return; lastW = window.innerWidth;
    clearTimeout(t); t = setTimeout(renderAll, 120);
  });
})();
