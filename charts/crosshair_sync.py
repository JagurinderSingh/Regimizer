"""Cross-chart hover sync: a shared vertical guide line + a point on every chart.

Hovering any Plotly chart on the page marks the *same date* on all the other
charts with a dashed vertical line and a dot in that chart's own line colour.
Charts that have no value for that date (e.g. the first N days of a rolling
N-day window, where the percentile is still NaN) show no marking at all.

The hovered date is driven by the pointer position over the whole chart box, not only by
Plotly's own hover (which stops the instant the cursor leaves the plot area). The pointer's x
position is mapped to the nearest date on that chart's full timeline and clamped to its first
and last date, so the markings stay on the first/last point while the cursor is over the
axis labels or the margin, and clear only when the cursor really leaves the chart. Plotly's
own hover events are kept as a fallback for touch input.

Why this is JavaScript: ``st.plotly_chart`` renders every figure in its own
isolated React component and does not expose hover events to Python, so the
only place the charts can be linked is the browser.

The hovered chart's own Plotly spike is replaced by the same overlay line. Plotly
paints its spike over a solid white halo, which on these transparent charts shows up
as a thick white bar and hides the subtle dashed line that theme.py defines
(spikecolor / spikedash). Drawing one line style on all four charts keeps them
consistent. If this script does not run, nothing is hidden and Plotly's native
behaviour is unchanged.

How it stays out of the way:
  * It is data driven. It reads each chart's line colour, dates and values from
    the live Plotly graph div, so no per-chart wiring is needed, and any chart
    added later syncs automatically.
  * Markings are drawn in a transparent, click-through SVG layer inside each
    chart. Nothing in the existing figures, layout or CSS is modified.
  * It is a singleton: re-running the script (Streamlit reruns, theme switches)
    is a no-op, and a MutationObserver re-attaches to charts that Streamlit
    re-creates.
"""

CROSSHAIR_SYNC_JS = r"""
(function () {
  if (window.__rgCrosshairSync) { return; }
  window.__rgCrosshairSync = true;

  var NS = 'http://www.w3.org/2000/svg';

  // Replace Plotly's native spike (white halo) with the synced overlay line.
  var css = document.createElement('style');
  css.id = 'rg-xhair-style';
  css.textContent = '.js-plotly-plot .spikeline{display:none !important;}';
  document.head.appendChild(css);
  var TYPED = {
    f8: Float64Array, f4: Float32Array, i1: Int8Array, u1: Uint8Array,
    i2: Int16Array, u2: Uint16Array, i4: Int32Array, u4: Uint32Array
  };

  // Plotly (py >= 6) ships numeric arrays either as plain arrays or as
  // {dtype, bdata} base64 blobs; accept both.
  function decode(arr) {
    if (!arr) { return null; }
    if (Array.isArray(arr) || ArrayBuffer.isView(arr)) { return arr; }
    if (arr.bdata && TYPED[arr.dtype]) {
      var bin = atob(arr.bdata), n = bin.length, bytes = new Uint8Array(n);
      for (var i = 0; i < n; i++) { bytes[i] = bin.charCodeAt(i); }
      return new TYPED[arr.dtype](bytes.buffer);
    }
    return null;
  }

  // Normalise any x value Plotly may hand us to a 'YYYY-MM-DD' key.
  function dateKey(x) {
    if (x == null) { return null; }
    if (x instanceof Date) { return isNaN(x) ? null : x.toISOString().slice(0, 10); }
    if (typeof x === 'number') { return new Date(x).toISOString().slice(0, 10); }
    return String(x).slice(0, 10);
  }

  function mainTrace(gd) {
    var d = gd.data || [];
    for (var i = 0; i < d.length; i++) {
      var t = d[i];
      if ((t.type && t.type !== 'scatter') || !t.x || !t.y) { continue; }
      if (t.mode === 'lines' && t.line && t.line.width > 0) { return t; }
    }
    return null;
  }

  function ringOf(gd) {
    var d = gd.data || [];
    for (var i = 0; i < d.length; i++) {
      var m = d[i].marker;
      if (d[i].mode === 'markers' && m && m.line) {
        return { color: m.line.color || '#111116', width: m.line.width || 2.5, size: m.size || 9 };
      }
    }
    return { color: '#111116', width: 2.5, size: 9 };
  }

  // date -> value for the chart's main line; NaN / missing values are left out,
  // which is exactly what makes warm-up periods show no marking.
  function seriesOf(gd) {
    var t = mainTrace(gd);
    if (!t) { return null; }
    var c = gd.__rgSeries;
    if (c && c.xRef === t.x && c.yRef === t.y) { return c; }
    var xs = decode(t.x), ys = decode(t.y);
    if (!xs || !ys) { return null; }
    var map = new Map(), pts = [];
    for (var i = 0; i < xs.length; i++) {
      var k = dateKey(xs[i]);
      if (!k) { continue; }
      var ms = Date.parse(k + 'T00:00:00Z');
      if (isFinite(ms)) { pts.push({ t: ms, k: k }); }
      var v = ys[i];
      if (v !== null && v !== undefined && isFinite(v)) { map.set(k, +v); }
    }
    // Full timeline (including NaN warm-up dates), ascending, for pointer -> date lookup.
    pts.sort(function (a, b) { return a.t - b.t; });
    var times = new Float64Array(pts.length), keys = new Array(pts.length);
    for (var j = 0; j < pts.length; j++) { times[j] = pts[j].t; keys[j] = pts[j].k; }
    c = gd.__rgSeries = {
      xRef: t.x, yRef: t.y, map: map, times: times, keys: keys,
      color: t.line.color || '#A78BFA', ring: ringOf(gd)
    };
    return c;
  }

  function overlayOf(gd) {
    var host = gd.querySelector('.svg-container');
    if (!host) { return null; }
    var ov = gd.__rgOverlay;
    if (ov && ov.svg.parentNode === host) { return ov; }
    var svg = document.createElementNS(NS, 'svg');
    svg.setAttribute('class', 'rg-xhair');
    svg.setAttribute('aria-hidden', 'true');
    svg.style.cssText =
      'position:absolute;left:0;top:0;width:100%;height:100%;pointer-events:none;overflow:visible;';
    var line = document.createElementNS(NS, 'line');
    var dot = document.createElementNS(NS, 'circle');
    line.setAttribute('visibility', 'hidden');
    dot.setAttribute('visibility', 'hidden');
    svg.appendChild(line);
    svg.appendChild(dot);
    // Sit above the plot but below Plotly's hover tooltip layer.
    var tops = host.querySelectorAll(':scope > .main-svg');
    if (tops.length > 1) { host.insertBefore(svg, tops[tops.length - 1]); }
    else { host.appendChild(svg); }
    ov = gd.__rgOverlay = { svg: svg, line: line, dot: dot };
    return ov;
  }

  function hide(gd) {
    var ov = gd.__rgOverlay;
    if (!ov) { return; }
    ov.line.setAttribute('visibility', 'hidden');
    ov.dot.setAttribute('visibility', 'hidden');
  }

  function place(gd, key) {
    var s = seriesOf(gd), fl = gd._fullLayout;
    var v = s ? s.map.get(key) : undefined;
    if (v === undefined || !fl || !fl.xaxis || !fl.yaxis || !fl.xaxis.d2p) { hide(gd); return; }
    var xa = fl.xaxis, ya = fl.yaxis, ov = overlayOf(gd);
    if (!ov) { return; }

    var px = xa._offset + xa.d2p(key);
    var left = xa._offset, right = xa._offset + xa._length;
    if (!(px >= left - 0.5 && px <= right + 0.5)) { hide(gd); return; }   // outside zoomed range
    var top = ya._offset, bottom = ya._offset + ya._length;
    var py = ya._offset + ya.d2p(v);

    // Style comes from the chart's own layout (theme.py: spikecolor / spikethickness /
    // spikedash), so dark and light themes both match. gd.layout is used because
    // Plotly drops spike settings from _fullLayout when showspikes is off.
    var lx = (gd.layout && gd.layout.xaxis) || {};
    var w = lx.spikethickness || xa.spikethickness || 1;
    var dash = (lx.spikedash || xa.spikedash || 'dash') === 'solid' ? '' : (3 * w) + ',' + (3 * w);
    ov.line.setAttribute('x1', px); ov.line.setAttribute('x2', px);
    ov.line.setAttribute('y1', top); ov.line.setAttribute('y2', bottom);
    ov.line.setAttribute('stroke', lx.spikecolor || xa.spikecolor || 'rgba(196,181,253,0.45)');
    ov.line.setAttribute('stroke-width', w);
    if (dash) { ov.line.setAttribute('stroke-dasharray', dash); }
    else { ov.line.removeAttribute('stroke-dasharray'); }
    ov.line.setAttribute('visibility', 'visible');
    if (py >= top - 1 && py <= bottom + 1) {
      ov.dot.setAttribute('cx', px); ov.dot.setAttribute('cy', py);
      ov.dot.setAttribute('r', s.ring.size / 2);
      ov.dot.setAttribute('fill', s.color);
      ov.dot.setAttribute('stroke', s.ring.color);
      ov.dot.setAttribute('stroke-width', s.ring.width);
      ov.dot.setAttribute('visibility', 'visible');
    } else {
      ov.dot.setAttribute('visibility', 'hidden');
    }
  }

  var state = { key: null, src: null, raf: 0 };

  function allCharts() { return document.querySelectorAll('.js-plotly-plot'); }

  function render() {
    state.raf = 0;
    var charts = allCharts();
    for (var i = 0; i < charts.length; i++) {
      try {
        if (state.key === null) { hide(charts[i]); }
        else { place(charts[i], state.key); }
      } catch (e) { hide(charts[i]); }
    }
  }
  function schedule() { if (!state.raf) { state.raf = requestAnimationFrame(render); } }

  var unhoverTimer = 0;

  // Nearest date on the chart's full timeline, clamped to its first / last date.
  function nearestKey(s, ms) {
    var t = s.times, n = t.length;
    if (!n) { return null; }
    if (ms <= t[0]) { return s.keys[0]; }
    if (ms >= t[n - 1]) { return s.keys[n - 1]; }
    var lo = 0, hi = n - 1;
    while (hi - lo > 1) {
      var mid = (lo + hi) >> 1;
      if (t[mid] <= ms) { lo = mid; } else { hi = mid; }
    }
    return (ms - t[lo] <= t[hi] - ms) ? s.keys[lo] : s.keys[hi];
  }

  // Pointer x (client px) -> time in ms on the chart's x axis, valid anywhere over the chart box.
  function pointerTime(gd, clientX) {
    var fl = gd._fullLayout, xa = fl && fl.xaxis, host = gd.querySelector('.svg-container');
    if (!xa || !host || typeof xa.p2l !== 'function') { return null; }
    var ms = xa.p2l(clientX - host.getBoundingClientRect().left - xa._offset);
    return typeof ms === 'number' && isFinite(ms) ? ms : null;
  }

  // Mouse / pen: the pointer is the single source of truth while it is over the chart.
  function onPointer(gd, e) {
    if (e.pointerType === 'touch') { return; }      // touch keeps using Plotly's hover events
    gd.__rgInside = true;
    var s = seriesOf(gd);
    var ms = s ? pointerTime(gd, e.clientX) : null;
    var key = ms === null ? null : nearestKey(s, ms);
    if (!key) { return; }
    clearTimeout(unhoverTimer);
    if (state.key === key && state.src === gd) { return; }
    state.key = key; state.src = gd; schedule();
  }
  function onPointerLeave(gd) {
    gd.__rgInside = false;
    onLeave(gd);
  }

  function onHover(gd, ev) {
    if (gd.__rgInside) { return; }                  // pointer handler is authoritative
    var p = ev && ev.points && ev.points[0];
    if (!p) { return; }
    var key = dateKey(p.x);
    if (!key) { return; }
    clearTimeout(unhoverTimer);
    state.key = key; state.src = gd; schedule();
  }
  function onLeave(gd) {
    clearTimeout(unhoverTimer);
    if (state.src === gd) { state.key = null; state.src = null; schedule(); }
  }
  // Plotly fires unhover when the cursor is in the chart but over no data point (e.g. the
  // blank margin past the last date) and also momentarily between two neighbouring
  // points. Debounce so only a real "no point under the cursor" clears the markings.
  function onUnhover(gd) {
    if (gd.__rgInside) { return; }
    clearTimeout(unhoverTimer);
    unhoverTimer = setTimeout(function () { onLeave(gd); }, 90);
  }

  function bind(gd) {
    if (typeof gd.on !== 'function') { return; }
    var ev = gd._ev || true;
    if (gd.__rgBoundEv !== ev) {            // re-bind if Plotly re-initialised its emitter
      gd.__rgBoundEv = ev;
      gd.on('plotly_hover', function (e) { onHover(gd, e); });
      gd.on('plotly_unhover', function () { onUnhover(gd); });
    }
    if (!gd.__rgLeaveBound) {
      gd.__rgLeaveBound = true;
      gd.addEventListener('pointermove', function (e) { onPointer(gd, e); });
      gd.addEventListener('pointerleave', function (e) {
        if (e.pointerType !== 'touch') { onPointerLeave(gd); }
      });
      gd.addEventListener('mouseleave', function () { onPointerLeave(gd); });
    }
  }

  var scanTimer = 0;
  function scan() {
    scanTimer = 0;
    var charts = allCharts();
    for (var i = 0; i < charts.length; i++) { bind(charts[i]); }
  }
  function scheduleScan() { if (!scanTimer) { scanTimer = setTimeout(scan, 120); } }

  new MutationObserver(scheduleScan).observe(document.body, { childList: true, subtree: true });
  scan();
})();
"""

CROSSHAIR_SYNC_HTML = "<script>" + CROSSHAIR_SYNC_JS + "</script>"
