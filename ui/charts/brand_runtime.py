"""Browser-side brand behaviour: the tab favicon, and the logo acting as a "home / reload" button.

Why JavaScript: app.py (which owns ``st.set_page_config``) is not part of this package, and
Streamlit offers no Python hook for the favicon after that call, so the favicon is set here.

* Favicons: replaces every ``<link rel="icon">`` with the Regimizer set from ``ui/static/`` (SVG,
  96px PNG, ICO, Apple touch icon, web app manifest). The files are inlined as data URIs, so no
  static-file serving or ``app.py`` change is needed.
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

  var ICONS = __ICON_LINKS__;

  function setFavicon() {
    try {
      var head = document.head || document.getElementsByTagName('head')[0];
      if (!head) { return; }
      var links = head.querySelectorAll('link[rel~="icon"], link[rel="apple-touch-icon"], link[rel="manifest"]');
      for (var i = 0; i < links.length; i++) {
        if (links[i].getAttribute('data-rg-favicon') !== '1') { links[i].parentNode.removeChild(links[i]); }
      }
      if (head.querySelector('link[data-rg-favicon]')) { return; }
      ICONS.forEach(function (attrs) {
        var link = document.createElement('link');
        Object.keys(attrs).forEach(function (k) { link.setAttribute(k, attrs[k]); });
        link.setAttribute('data-rg-favicon', '1');
        head.appendChild(link);
      });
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

import base64 as _base64
import json as _json
from pathlib import Path as _Path

_STATIC_DIR = _Path(__file__).resolve().parent.parent / "static"


def _data_uri(name: str, mime: str) -> str:
    return f"data:{mime};base64," + _base64.b64encode((_STATIC_DIR / name).read_bytes()).decode("ascii")


def _manifest_uri() -> str:
    manifest = _json.loads((_STATIC_DIR / "site.webmanifest").read_text(encoding="utf-8"))
    for icon in manifest["icons"]:
        icon["src"] = _data_uri(icon["src"], icon["type"])
    raw = _json.dumps(manifest).encode("utf-8")
    return "data:application/manifest+json;base64," + _base64.b64encode(raw).decode("ascii")


def _icon_links() -> list[dict[str, str]]:
    # Browsers pick the best match; the SVG goes last so those that support it prefer it.
    return [
        {"rel": "icon", "type": "image/x-icon", "sizes": "48x48", "href": _data_uri("favicon.ico", "image/x-icon")},
        {"rel": "icon", "type": "image/png", "sizes": "96x96", "href": _data_uri("favicon-96x96.png", "image/png")},
        {"rel": "icon", "type": "image/svg+xml", "sizes": "any", "href": _data_uri("favicon.svg", "image/svg+xml")},
        {"rel": "apple-touch-icon", "sizes": "180x180", "href": _data_uri("apple-touch-icon.png", "image/png")},
        {"rel": "manifest", "href": _manifest_uri()},
    ]


# Ready-to-inject source (no <script> tag): st.html runs only ONE <script> per call, so ui/styles.py
# concatenates this after the crosshair script inside a single tag.
BRAND_RUNTIME_SOURCE = BRAND_RUNTIME_JS.replace("__ICON_LINKS__", _json.dumps(_icon_links()))
BRAND_RUNTIME_HTML = "<script>" + BRAND_RUNTIME_SOURCE + "</script>"
