"""Browser-side brand behaviour: the tab favicon, and the logo acting as a "home / reload" button.

Why JavaScript: app.py (which owns ``st.set_page_config``) is not part of this package, and
Streamlit offers no Python hook for the favicon after that call, so the favicon is set here.

* Favicon: replaces every ``<link rel="icon">`` with the Regimizer logo (the white wave on the
  violet -> magenta rounded square used by ``.rg-logo``), as an inline SVG data URI.
* Logo button: ``.rg-logo`` gets button semantics (role, tabindex, label). Hover / keyboard focus
  adds a soft glow from its border (CSS in styles_layout.css). Click, Enter or Space does a full page
  reload of the app's own address (same origin + path; query string and hash dropped).

It is a singleton, so Streamlit reruns and theme switches are harmless.
"""

# Same geometry as ui.components.kpi_cards.LOGO_PATH / the .rg-logo tile, kept in sync by a test.
FAVICON_SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">'
    '<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1">'
    '<stop offset="0" stop-color="#8B5CF6"/><stop offset="1" stop-color="#D946EF"/>'
    "</linearGradient></defs>"
    '<rect width="64" height="64" rx="18" fill="url(#g)"/>'
    '<g transform="translate(10 10) scale(1.9167)" fill="none" stroke="#fff" stroke-width="2.2" '
    'stroke-linecap="round" stroke-linejoin="round">'
    '<path d="M3 15c3 0 3.5-7 6.5-7s3 8 6 8 3-5 5.5-5"/></g></svg>'
)

BRAND_RUNTIME_JS = r"""
(function () {
  if (window.__rgBrandRuntime) { return; }
  window.__rgBrandRuntime = true;

  var FAVICON = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(__FAVICON_SVG__);

  function setFavicon() {
    try {
      var head = document.head || document.getElementsByTagName('head')[0];
      if (!head) { return; }
      var links = head.querySelectorAll('link[rel~="icon"], link[rel="shortcut icon"]');
      var mine = null;
      for (var i = 0; i < links.length; i++) {
        if (links[i].getAttribute('data-rg-favicon') === '1') { mine = links[i]; continue; }
        links[i].parentNode.removeChild(links[i]);
      }
      if (!mine) {
        mine = document.createElement('link');
        mine.setAttribute('data-rg-favicon', '1');
        mine.rel = 'icon';
        mine.type = 'image/svg+xml';
        head.appendChild(mine);
      }
      if (mine.getAttribute('href') !== FAVICON) { mine.setAttribute('href', FAVICON); }
    } catch (e) { /* the favicon is cosmetic: never break the app */ }
  }
  setFavicon();
  // Streamlit (re)writes its own icon link element on load / rerun: watch the document head and win.
  try {
    new MutationObserver(function (muts) {
      for (var i = 0; i < muts.length; i++) {
        var m = muts[i];
        var added = m.addedNodes || [];
        for (var j = 0; j < added.length; j++) {
          var n = added[j];
          if (n.nodeType === 1 && n.tagName === 'LINK' && /icon/i.test(n.rel || '') &&
              n.getAttribute('data-rg-favicon') !== '1') { setFavicon(); return; }
        }
        if (m.type === 'attributes' && m.target.tagName === 'LINK' &&
            m.target.getAttribute('data-rg-favicon') === '1') { setFavicon(); return; }
      }
    }).observe(document.head, { childList: true, attributes: true, attributeFilter: ['href', 'rel'], subtree: true });
  } catch (e) { /* ignore */ }

  // --- logo = reload button ------------------------------------------------------------
  function homeUrl() {
    return window.location.origin + window.location.pathname;
  }
  function reloadApp() {
    var target = homeUrl();
    if (window.location.href === target) { window.location.reload(); }
    else { window.location.assign(target); }
  }
  function decorate() {
    var logos = document.querySelectorAll('.rg-logo:not([data-rg-home])');
    for (var i = 0; i < logos.length; i++) {
      var el = logos[i];
      el.setAttribute('data-rg-home', '1');
      el.setAttribute('role', 'button');
      el.setAttribute('tabindex', '0');
      el.setAttribute('aria-label', 'Regimizer: reload the app');
      el.setAttribute('title', 'Reload Regimizer');
    }
  }
  decorate();
  new MutationObserver(function () { decorate(); }).observe(document.body, { childList: true, subtree: true });

  function logoOf(e) {
    var t = e.target;
    return t && t.closest ? t.closest('.rg-logo[data-rg-home]') : null;
  }
  document.addEventListener('click', function (e) {
    if (e.button && e.button !== 0) { return; }
    if (logoOf(e)) { e.preventDefault(); reloadApp(); }
  });
  document.addEventListener('keydown', function (e) {
    if ((e.key === 'Enter' || e.key === ' ') && logoOf(e)) { e.preventDefault(); reloadApp(); }
  });
})();
"""

import json as _json

# Ready-to-inject source (no <script> tag): st.html runs only ONE <script> per call, so ui/styles.py
# concatenates this after the crosshair script inside a single tag.
# "<" / ">" are written as \u003c / \u003e so no tag-like text sits inside the <script> (HTML sanitisers
# and parsers can mangle it); the JS string value is identical.
_SVG_LITERAL = _json.dumps(FAVICON_SVG).replace("<", "\\u003c").replace(">", "\\u003e")
BRAND_RUNTIME_SOURCE = BRAND_RUNTIME_JS.replace("__FAVICON_SVG__", _SVG_LITERAL)
BRAND_RUNTIME_HTML = "<script>" + BRAND_RUNTIME_SOURCE + "</script>"
