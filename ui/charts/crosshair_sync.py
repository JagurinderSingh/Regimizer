"""Cross-chart hover sync: a shared vertical guide line, a point on every chart and live header pills.

Hovering any Plotly chart on the page marks the *same date* on all the other
charts with a dashed vertical line and a dot in that chart's own line colour (one dot per
line, so the overlay chart marks every selected metric).
The script also redraws charts when the left panel opens or closes, and handles the panel's
open/close handle. Charts that have no value for that date (e.g. the first N days of a rolling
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

Live header pills: the values for the hovered date are NOT drawn next to the points (that would
cover the chart); the pills in each card header show them instead (markup: ui/components/live_pills.py).
On the price card the growth pill shows CAGR (or Total Return when the span is under 365.25 days) from
the hovered point to the last price, the range pill shows hovered price -> last price. On the overlay
card each metric pill shows percentile % and raw value at the hovered date. A grey date pill appears
while a chart is hovered. When no chart is hovered every pill returns to its resting text (the latest
values, rendered by Python) and the date pill is hidden. The CAGR maths and number formats here are
exact ports of core/kpi.py (checked against it in tests), so the live pills and the resting pills
always agree. Plotly's own hover tooltip is hidden; hover events still fire for touch input.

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
  window.__rgCrosshairSync = {};   // singleton flag; pure helpers are attached at the bottom (for tests)

  var NS = 'http://www.w3.org/2000/svg';

  // Replace Plotly's native spike (white halo) with the synced overlay line.
  var css = document.createElement('style');
  css.id = 'rg-xhair-style';
  css.textContent = '.js-plotly-plot .spikeline{display:none !important;}' +
    // The pills in the card header carry the values, so Plotly's own tooltip is hidden (its hover
    // events still fire, which the touch fallback below relies on).
    '.js-plotly-plot .hoverlayer{display:none !important;}';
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

  // Every drawn data line of a chart (one for the price chart, one per metric on the overlay).
  // Marker-only traces (last-point dots) and the zero-width fill floor are not lines.
  function lineTraces(gd) {
    var d = gd.data || [], out = [];
    for (var i = 0; i < d.length; i++) {
      var t = d[i];
      if ((t.type && t.type !== 'scatter') || !t.x || !t.y) { continue; }
      if (t.mode === 'lines' && t.line && t.line.width > 0) { out.push(t); }
    }
    return out;
  }

  function ringOf(gd) {
    var meta = gd.layout && gd.layout.meta;
    if (meta && meta.dotRing) { return { color: meta.dotRing, width: 2.5, size: 9 }; }
    var d = gd.data || [];
    for (var i = 0; i < d.length; i++) {
      var m = d[i].marker;
      if (d[i].mode === 'markers' && m && m.line) {
        return { color: m.line.color || '#111116', width: m.line.width || 2.5, size: m.size || 9 };
      }
    }
    return { color: '#111116', width: 2.5, size: 9 };
  }

  // date -> value for each of the chart's lines; NaN / missing values are left out,
  // which is exactly what makes warm-up periods show no marking.
  function seriesOf(gd) {
    var traces = lineTraces(gd);
    if (!traces.length) { return null; }
    var c = gd.__rgSeries, same = !!c && c.refs.length === traces.length;
    for (var r = 0; same && r < traces.length; r++) {
      same = c.refs[r].x === traces[r].x && c.refs[r].y === traces[r].y;
    }
    if (same) { return c; }
    var lines = [], times = null, keys = null;
    for (var k = 0; k < traces.length; k++) {
      var t = traces[k], xs = decode(t.x), ys = decode(t.y);
      if (!xs || !ys) { continue; }
      var map = new Map(), pts = [], obs = [];
      var cd = Array.isArray(t.customdata) ? t.customdata : null, raw = new Map();
      for (var i = 0; i < xs.length; i++) {
        var key = dateKey(xs[i]);
        if (!key) { continue; }
        var ms = Date.parse(key + 'T00:00:00Z');
        if (!times && isFinite(ms)) { pts.push({ t: ms, k: key }); }
        if (cd && i < cd.length && cd[i] !== null && cd[i] !== undefined) { raw.set(key, String(cd[i])); }
        var v = ys[i];
        if (v !== null && v !== undefined && isFinite(v)) {
          map.set(key, +v);
          if (isFinite(ms)) { obs.push({ t: ms, v: +v }); }
        }
      }
      // Valid observations in date order (price growth is measured along them).
      obs.sort(function (a, b) { return a.t - b.t; });
      var ots = new Float64Array(obs.length), ovs = new Float64Array(obs.length);
      for (var q = 0; q < obs.length; q++) { ots[q] = obs[q].t; ovs[q] = obs[q].v; }
      if (!times) {
        // Full timeline (including NaN warm-up dates), ascending, for pointer -> date lookup.
        pts.sort(function (a, b) { return a.t - b.t; });
        times = new Float64Array(pts.length); keys = new Array(pts.length);
        for (var j = 0; j < pts.length; j++) { times[j] = pts[j].t; keys[j] = pts[j].k; }
      }
      lines.push({
        map: map, raw: raw, ts: ots, vs: ovs, name: t.name || '',
        color: (t.line && t.line.color) || '#A78BFA'
      });
    }
    if (!lines.length) { return null; }
    c = gd.__rgSeries = {
      refs: traces.map(function (t) { return { x: t.x, y: t.y }; }),
      lines: lines, times: times, keys: keys, ring: ringOf(gd)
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
    line.setAttribute('visibility', 'hidden');
    svg.appendChild(line);
    // Sit above the plot but below Plotly's hover tooltip layer.
    var tops = host.querySelectorAll(':scope > .main-svg');
    if (tops.length > 1) { host.insertBefore(svg, tops[tops.length - 1]); }
    else { host.appendChild(svg); }
    ov = gd.__rgOverlay = { svg: svg, line: line, dots: [] };
    return ov;
  }

  // One dot per line, created on demand (the overlay chart can show several metrics).
  function dotAt(ov, i) {
    while (ov.dots.length <= i) {
      var dot = document.createElementNS(NS, 'circle');
      dot.setAttribute('visibility', 'hidden');
      ov.svg.appendChild(dot);
      ov.dots.push(dot);
    }
    return ov.dots[i];
  }

  function hide(gd) {
    var ov = gd.__rgOverlay;
    if (!ov) { return; }
    ov.line.setAttribute('visibility', 'hidden');
    for (var i = 0; i < ov.dots.length; i++) { ov.dots[i].setAttribute('visibility', 'hidden'); }
  }

  function place(gd, key) {
    var s = seriesOf(gd), fl = gd._fullLayout;
    if (!s || !fl || !fl.xaxis || !fl.yaxis || !fl.xaxis.d2p) { hide(gd); return; }
    var any = false;
    for (var q = 0; q < s.lines.length; q++) { if (s.lines[q].map.has(key)) { any = true; break; } }
    if (!any) { hide(gd); return; }
    var xa = fl.xaxis, ya = fl.yaxis, ov = overlayOf(gd);
    if (!ov) { return; }

    var px = xa._offset + xa.d2p(key);
    var left = xa._offset, right = xa._offset + xa._length;
    if (!(px >= left - 0.5 && px <= right + 0.5)) { hide(gd); return; }   // outside zoomed range
    var top = ya._offset, bottom = ya._offset + ya._length;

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

    for (var i = 0; i < s.lines.length; i++) {
      var dot = dotAt(ov, i), v = s.lines[i].map.get(key);
      var py = v === undefined ? NaN : ya._offset + ya.d2p(v);
      if (v !== undefined && py >= top - 1 && py <= bottom + 1) {
        dot.setAttribute('cx', px); dot.setAttribute('cy', py);
        dot.setAttribute('r', s.ring.size / 2);
        dot.setAttribute('fill', s.lines[i].color);
        dot.setAttribute('stroke', s.ring.color);
        dot.setAttribute('stroke-width', s.ring.width);
        dot.setAttribute('visibility', 'visible');
      } else {
        dot.setAttribute('visibility', 'hidden');
      }
    }
    for (var j = s.lines.length; j < ov.dots.length; j++) { ov.dots[j].setAttribute('visibility', 'hidden'); }
  }


  // ================= live header pills =================================================
  // Exact ports of the Python formatting in core/kpi.py and ui/formatting.py.

  var MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  var DAY_MS = 86400000, DAYS_PER_YEAR = 365.25, MIN_CAGR_YEARS = 1.0;
  var GROWTH_COLORS = { up: 'var(--success)', down: 'var(--danger)', flat: 'var(--text-secondary)' };
  var BLANK = '\u2014';

  // 'YYYY-MM-DD' -> 'Dec 17, 1987' (same look as the old tooltip's %b %d, %Y).
  function dateLabel(key) {
    var m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(String(key));
    return m && +m[2] >= 1 && +m[2] <= 12 ? MONTHS[+m[2] - 1] + ' ' + m[3] + ', ' + m[1] : String(key);
  }

  function withCommas(str) {
    var neg = str.charAt(0) === '-', body = neg ? str.slice(1) : str, dot = body.indexOf('.');
    var ip = dot < 0 ? body : body.slice(0, dot), fp = dot < 0 ? '' : body.slice(dot);
    return (neg ? '-' : '') + ip.replace(/\B(?=(\d{3})+(?!\d))/g, ',') + fp;
  }

  // Python's f"{x:.{d}f}": the exact binary value, correctly rounded, exact ties to even.
  // (Number.toFixed breaks ties upward, e.g. 0.125 -> '0.13' where Python gives '0.12'.)
  function fixedPy(x, d) {
    if (!isFinite(x)) { return String(x); }
    var neg = x < 0 || (x === 0 && 1 / x < 0), a = Math.abs(x);
    if (a >= 1e21) { return (neg ? '-' : '') + BigInt(a).toString() + (d > 0 ? '.' + '0'.repeat(d) : ''); }
    var str = a.toFixed(100), dot = str.indexOf('.');           // exact expansion for any a >= 2^-48
    var ip = str.slice(0, dot), fp = str.slice(dot + 1), keep = fp.slice(0, d), rest = fp.slice(d);
    var up = false, c = rest.charAt(0);
    if (c > '5') { up = true; }
    else if (c === '5') {
      if (/[1-9]/.test(rest.slice(1))) { up = true; }
      else { up = (+(d > 0 ? keep : ip).slice(-1)) % 2 === 1; }   // exact tie: round half to even
    }
    var n = BigInt(ip + keep);
    if (up) { n += 1n; }
    var out = n.toString();
    while (out.length <= d) { out = '0' + out; }
    if (d > 0) { out = out.slice(0, out.length - d) + '.' + out.slice(out.length - d); }
    return (neg ? '-' : '') + out;
  }

  // core.kpi.format_price: '$1,234.56'; below one cent keeps four decimals.
  function formatPrice(p) {
    var a = Math.abs(p);
    return '$' + withCommas(fixedPy(p, a > 0 && a < 0.01 ? 4 : 2));
  }

  // core.kpi.round_half_up(x, 2) then f"{:,.2f}": decimal half-up on the shortest repr, never '-0.00'.
  // Returns {text, tone}.
  function growthPctText(x) {
    var a = Math.abs(x), n = 0n;
    if (a !== 0) {
      var m = /^(\d)(?:\.(\d+))?e([+-]\d+)$/.exec(a.toExponential());   // shortest round-trip digits
      var digits = m[1] + (m[2] || ''), shift = parseInt(m[3], 10) - (digits.length - 1) + 2;
      if (shift >= 0) { n = BigInt(digits) * (10n ** BigInt(shift)); }
      else {
        var cut = -shift;
        if (cut <= digits.length) {
          n = BigInt(digits.slice(0, digits.length - cut) || '0');
          if (digits.charAt(digits.length - cut) >= '5') { n += 1n; }
        }
      }
    }
    var neg = x < 0 && n !== 0n, s2 = n.toString();
    while (s2.length < 3) { s2 = '0' + s2; }
    var text = withCommas(s2.slice(0, -2) + '.' + s2.slice(-2));
    return { text: (neg ? '-' : '') + text + '%', tone: n === 0n ? 'flat' : (neg ? 'down' : 'up') };
  }

  // Count of sorted values <= v.
  function upperBound(arr, v) {
    var lo = 0, hi = arr.length;
    while (lo < hi) { var mid = (lo + hi) >> 1; if (arr[mid] <= v) { lo = mid + 1; } else { hi = mid; } }
    return lo;
  }

  // core.kpi.price_growth between valid observations i and j (j >= i).
  // {label, g}: g is the growth in percent (unrounded) or null when it cannot be computed.
  function growthBetween(line, i, j) {
    var sp = line.vs[i], ep = line.vs[j];
    var years = Math.round((line.ts[j] - line.ts[i]) / DAY_MS) / DAYS_PER_YEAR;
    var label = years >= MIN_CAGR_YEARS ? 'CAGR' : 'Total Return', g = null;
    if (sp > 0 && ep >= 0) {
      var ratio = ep / sp, growth = label === 'CAGR' ? Math.pow(ratio, 1.0 / years) - 1.0 : ratio - 1.0;
      if (isFinite(growth)) { g = growth * 100.0; }
    }
    return { label: label, g: g };
  }
  function growthText(label, g) {
    return label + ': ' + (g === null ? 'Not Applicable' : growthPctText(g).text);
  }

  // Growth from the point on/before `key` (the first valid price if the date is earlier) to the last
  // valid price. Mirrors price_growth(): fewer than two valid prices -> Not Applicable.
  function priceGrowthAt(line, key) {
    var n = line.vs.length;
    if (!n) { return null; }
    if (n < 2) { return { text: 'CAGR: Not Applicable', label: 'CAGR', tone: 'flat', start: line.vs[0], end: line.vs[0] }; }
    var i = upperBound(line.ts, Date.parse(key + 'T00:00:00Z')) - 1;
    if (i < 0) { i = 0; }
    var r = growthBetween(line, i, n - 1);
    return {
      text: growthText(r.label, r.g), label: r.label, start: line.vs[i], end: line.vs[n - 1],
      tone: r.g === null ? 'flat' : growthPctText(r.g).tone
    };
  }

  // Widest texts the growth pill can show for each label, over every possible hover point.
  function growthSizers(line) {
    if (line.gsz) { return line.gsz; }
    var n = line.vs.length, ext = { 'CAGR': null, 'Total Return': null };
    var out = { 'CAGR': [], 'Total Return': [] };
    if (n >= 2) {
      for (var i = 0; i < n; i++) {
        var r = growthBetween(line, i, n - 1), e = ext[r.label];
        if (!e) { e = ext[r.label] = { max: -Infinity, min: Infinity, na: false }; }
        if (r.g === null) { e.na = true; } else { if (r.g > e.max) { e.max = r.g; } if (r.g < e.min) { e.min = r.g; } }
      }
      Object.keys(ext).forEach(function (label) {
        var e = ext[label];
        if (!e) { return; }
        if (e.max > -Infinity) { out[label].push(growthText(label, e.max), growthText(label, e.min)); }
        if (e.na) { out[label].push(label + ': Not Applicable'); }
      });
    }
    return (line.gsz = out);
  }

  // Widest 'first - last' price texts (the hovered start price is what varies).
  function rangeSizers(line) {
    if (line.rsz) { return line.rsz; }
    var n = line.vs.length, out = [];
    if (n) {
      var end = formatPrice(line.vs[n - 1]), lo = Infinity, hi = -Infinity, pos = Infinity;
      for (var i = 0; i < n; i++) {
        var v = line.vs[i];
        if (v < lo) { lo = v; } if (v > hi) { hi = v; } if (v > 0 && v < pos) { pos = v; }
      }
      [hi, lo, pos].forEach(function (v) { if (isFinite(v)) { out.push(formatPrice(v) + ' - ' + end); } });
    }
    return (line.rsz = out);
  }

  // Longest raw-value labels of a metric.
  function rawSizers(line) {
    if (line.wsz) { return line.wsz; }
    var best = [BLANK, BLANK];
    line.raw.forEach(function (txt) {
      if (txt.length > best[0].length) { best[1] = best[0]; best[0] = txt; }
      else if (txt.length > best[1].length) { best[1] = txt; }
    });
    return (line.wsz = best);
  }

  // Put the widest candidate texts into a slot as invisible sizers, so the slot keeps one width.
  function setSizers(slotEl, texts) {
    if (!slotEl) { return; }
    var sig = texts.join('\u0001');
    if (slotEl.__rgSz === sig) { return; }
    slotEl.__rgSz = sig;
    var old = slotEl.querySelectorAll('.rg-live-sz');
    for (var i = 0; i < old.length; i++) { old[i].remove(); }
    var seen = {};
    texts.forEach(function (txt) {
      if (seen[txt]) { return; }
      seen[txt] = true;
      var sz = document.createElement('span');
      sz.className = 'rg-live-sz';
      sz.setAttribute('aria-hidden', 'true');
      sz.textContent = txt;
      slotEl.appendChild(sz);
    });
  }
  function setText(el, text) {
    var v = el && el.querySelector('.rg-live-v');
    if (v && v.textContent !== text) { v.textContent = text; }
  }
  function slotIn(el, sel) { return el ? el.querySelector(sel || '.rg-live-slot') : null; }

  function pillRoot(gd) {
    var card = gd.closest ? gd.closest('[class*="st-key-card_"]') : null;
    return card ? card.querySelector('.rg-live') : null;
  }

  // Natural width of the growth pill in each label's mode, measured on a hidden copy. "Total Return: ..."
  // is wider than "CAGR: ...", so without compensation the whole row would be wider in one mode and could
  // wrap onto a second line (resizing the chart) exactly when the pointer crosses the one-year mark.
  function growthModeWidths(growth, line) {
    var sizers = growthSizers(line), out = {};
    ['CAGR', 'Total Return'].forEach(function (label) {
      if (!sizers[label].length) { return; }               // this label never occurs for this series
      var clone = growth.cloneNode(true);
      clone.style.cssText += ';position:absolute;visibility:hidden;left:0;top:0;margin:0;';
      growth.parentNode.appendChild(clone);
      var v = clone.querySelector('.rg-live-v'), slotEl = clone.querySelector('.rg-live-slot');
      if (v) { v.textContent = ''; }
      setSizers(slotEl, sizers[label]);
      out[label] = clone.getBoundingClientRect().width;
      clone.remove();
    });
    return out;
  }

  // Invisible left margin on the date pill = how much narrower the current mode is than the widest one.
  // The pills stay flush right and snug; the row's total width (so its wrapping) never changes.
  function balanceRow(root, label) {
    var date = root.querySelector('.rg-live-date'), w = root.__rgGw;
    if (!date || !w || w[label] === undefined) { if (date) { date.style.marginLeft = ''; } return; }
    var widest = Math.max.apply(null, Object.keys(w).map(function (k) { return w[k]; }));
    var slack = Math.max(0, widest - w[label]);
    var css = slack > 0.5 ? slack.toFixed(2) + 'px' : '';
    if (date.style.marginLeft !== css) { date.style.marginLeft = css; }
  }

  function dateSizers() { return MONTHS.map(function (m) { return m + ' 30, 2026'; }); }

  // Remember each pill's resting text (rendered by Python) and reserve every slot's widest text.
  // Redone only when the chart's data or the pills' markup is replaced.
  function preparePills(root, s) {
    if (root.__rgPrep === s) { return; }
    var vs = root.querySelectorAll('.rg-live-v');
    for (var i = 0; i < vs.length; i++) { if (vs[i].__rgDef === undefined) { vs[i].__rgDef = vs[i].textContent; } }
    var growth = root.querySelector('.rg-live-growth');
    if (growth && growth.__rgChip === undefined) { growth.__rgChip = growth.style.getPropertyValue('--chip'); }
    setSizers(slotIn(root.querySelector('.rg-live-date')), dateSizers());
    if (root.classList.contains('rg-live-price') && s.lines[0]) {
      setSizers(slotIn(root.querySelector('.rg-live-range')), rangeSizers(s.lines[0]));
      var gp = root.querySelector('.rg-live-growth');
      root.__rgGw = gp ? growthModeWidths(gp, s.lines[0]) : null;
    }
    if (root.classList.contains('rg-live-overlay')) {
      var pills = root.querySelectorAll('.rg-live-metric');
      for (var p = 0; p < pills.length && p < s.lines.length; p++) {
        setSizers(slotIn(pills[p], '.rg-live-pct'), ['100.0%']);
        setSizers(slotIn(pills[p], '.rg-live-raw'), rawSizers(s.lines[p]));
      }
    }
    root.__rgPrep = s;
    restorePills(root, s);
  }

  // Resting state: latest values, date pill hidden.
  function restorePills(root, s) {
    var vs = root.querySelectorAll('.rg-live-v');
    for (var i = 0; i < vs.length; i++) {
      if (vs[i].__rgDef !== undefined && vs[i].textContent !== vs[i].__rgDef) { vs[i].textContent = vs[i].__rgDef; }
    }
    var growth = root.querySelector('.rg-live-growth');
    if (growth) {
      if (growth.__rgChip !== undefined) { growth.style.setProperty('--chip', growth.__rgChip); }
      var v = growth.querySelector('.rg-live-v');
      if (v && s.lines[0]) {      // keep the width for the label the resting text uses
        var label = (v.__rgDef || '').indexOf('Total Return') === 0 ? 'Total Return' : 'CAGR';
        setSizers(slotIn(growth), growthSizers(s.lines[0])[label]);
        balanceRow(root, label);
      }
    }
    var date = root.querySelector('.rg-live-date');
    if (date) { date.classList.remove('is-on'); date.setAttribute('aria-hidden', 'true'); }
  }

  function updatePills(gd, key) {
    var root = pillRoot(gd), s = root ? seriesOf(gd) : null;
    if (!root || !s) { return; }
    preparePills(root, s);
    if (key === null) { restorePills(root, s); return; }

    var date = root.querySelector('.rg-live-date');
    if (date) {
      setText(date, dateLabel(key));
      date.classList.add('is-on'); date.removeAttribute('aria-hidden');
    }
    if (root.classList.contains('rg-live-price')) {
      var line = s.lines[0], g = line ? priceGrowthAt(line, key) : null;
      if (!g) { return; }
      var growth = root.querySelector('.rg-live-growth');
      if (growth) {
        setText(growth, g.text);
        growth.style.setProperty('--chip', GROWTH_COLORS[g.tone]);
        setSizers(slotIn(growth), growthSizers(line)[g.label]);
        balanceRow(root, g.label);
      }
      setText(root.querySelector('.rg-live-range'), formatPrice(g.start) + ' - ' + formatPrice(g.end));
    } else {
      var pills = root.querySelectorAll('.rg-live-metric');
      for (var i = 0; i < pills.length && i < s.lines.length; i++) {
        var ln = s.lines[i], pv = ln.map.get(key), rv = ln.raw.get(key);
        setText(slotIn(pills[i], '.rg-live-pct'), pv === undefined ? BLANK : fixedPy(pv, 1) + '%');
        setText(slotIn(pills[i], '.rg-live-raw'), rv === undefined ? BLANK : rv);
      }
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
      try { updatePills(charts[i], state.key); } catch (e) { /* the pills keep their last text */ }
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
    for (var i = 0; i < charts.length; i++) {
      bind(charts[i]);
      try { updatePills(charts[i], state.key); } catch (e) { /* ignore */ }
    }
  }
  function scheduleScan() { if (!scanTimer) { scanTimer = setTimeout(scan, 120); } }

  new MutationObserver(scheduleScan).observe(document.body, { childList: true, subtree: true });
  scan();
  if (document.fonts && document.fonts.ready) {            // pill widths depend on the loaded font
    document.fonts.ready.then(function () {
      var roots = document.querySelectorAll('.rg-live');
      for (var i = 0; i < roots.length; i++) { roots[i].__rgPrep = null; roots[i].__rgGw = null; }
      scan(); schedule();
    });
  }

  // --- left panel: open / close, and keep every chart the width of its card --------------
  function sidebarEl() { return document.querySelector('[data-testid="stSidebar"]'); }
  function panelOpen() {
    var sb = sidebarEl();
    return !!sb && sb.getAttribute('data-collapsed') !== 'true';
  }
  function togglePanel() {
    var btn = panelOpen()
      ? (document.querySelector('[data-testid="stSidebarCollapseButton"] button') ||
         document.querySelector('[data-testid="stSidebarCollapseButton"]'))
      : (document.querySelector('button[data-testid="stExpandSidebarButton"]') ||
         document.querySelector('[data-testid="stExpandSidebarButton"] button') ||
         document.querySelector('[data-testid="stExpandSidebarButton"]'));
    if (btn) { btn.click(); }
  }
  document.addEventListener('click', function (e) {
    var t = e.target && e.target.closest ? e.target.closest('.rg-panel-toggle') : null;
    if (t) { e.preventDefault(); togglePanel(); }
  });

  // Plotly only redraws on a window resize, which a panel toggle does not fire. Watch the
  // main column's width and nudge Plotly (and the crosshair) once the layout has settled.
  var lastWidth = 0, nudgeTimer = 0;
  function nudge() {
    nudgeTimer = 0;
    window.dispatchEvent(new Event('resize'));
    schedule();
  }
  function watchWidth() {
    var main = document.querySelector('[data-testid="stMain"]');
    if (!main || main.__rgWatched || typeof ResizeObserver === 'undefined') { return; }
    main.__rgWatched = true;
    new ResizeObserver(function () {
      var w = Math.round(main.getBoundingClientRect().width);
      if (w === lastWidth) { return; }
      lastWidth = w;
      clearTimeout(nudgeTimer);
      nudgeTimer = setTimeout(nudge, 120);
    }).observe(main);
  }
  watchWidth();
  new MutationObserver(watchWidth).observe(document.body, { childList: true, subtree: true });

  // Pure helpers, exposed so tests can compare them with core/kpi.py.
  Object.assign(window.__rgCrosshairSync, {
    fixedPy: fixedPy, formatPrice: formatPrice, growthPctText: growthPctText, dateLabel: dateLabel,
    growthBetween: growthBetween, growthText: growthText, priceGrowthAt: priceGrowthAt
  });
})();
"""

CROSSHAIR_SYNC_HTML = "<script>" + CROSSHAIR_SYNC_JS + "</script>"
