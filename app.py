"""Regimizer — Quantitative Market Regime & Percentile Analytics Dashboard."""

import base64
import html

import pandas as pd
import streamlit as st

from ui.charts.crosshair_sync import CROSSHAIR_SYNC_HTML
from ui.charts.percentile_charts import METRIC_LINE_COLORS, build_percentile_chart
from ui.charts.price_chart import build_price_chart
from ui.charts.theme import time_range
from core.data.tickers_registry import get_tiingo_tickers
from core.data.tiingo_client import fetch_ohlcv_data
from exports.zip_export import ZIP_MIME, build_analysis_zip, zip_filename
from core.kpi import PriceGrowth, format_growth, format_price_range, price_growth
from core.metrics.return_distribution.rolling_return import returns_percentile
from core.metrics.volatility.close_to_close import volatility_percentile
from core.metrics.volume_liquidity.volume import volume_percentile
from ui.components.date_input import compute_date_bounds, end_date_input, start_date_input, validate_date_range
from ui.components.ticker_input import lookup_ticker, ticker_name_input
from ui.components.window_input import window_length_input

st.set_page_config(
    page_title="Regimizer",
    page_icon=":material/monitoring:",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ---------------------------------------------------------------------------
# Design tokens — "Aurora" system. Every colour in the UI resolves to one of
# these (exposed as CSS custom properties: bg_base -> --bg-base).
# ---------------------------------------------------------------------------
THEME_TOKENS = {
    "dark": {
        "bg_base": "#09090C",
        "bg_elevated": "#111116",
        "bg_surface": "#18181F",
        "bg_input": "#0C0C10",
        "border_subtle": "#2A2C38",
        "border_active": "#383A47",
        "text_primary": "#F5F5F8",
        "text_secondary": "#C3C4D1",
        "text_muted": "#A8A9BA",
        "text_inverse": "#FFFFFF",
        "accent_primary": "#8B5CF6",
        "accent_primary_hover": "#7C3AED",
        "accent_secondary": "#D946EF",
        "accent_text": "#C4B5FD",
        "accent_gradient": "linear-gradient(135deg, #8B5CF6 0%, #D946EF 100%)",
        "success": "#22C55E",
        "danger": "#F43F5E",
        "warning": "#F59E0B",
        # Text-safe status colours (pill labels) and how much of a chip's own colour its label keeps.
        "success_text": "#4ADE80",
        "danger_text": "#FB7185",
        "chip_mix": "60%",
        "track": "rgba(255, 255, 255, 0.08)",
        "page_bg": (
            "radial-gradient(1100px 560px at 88% -12%, rgba(139, 92, 246, 0.24), transparent 62%), "
            "radial-gradient(800px 480px at -6% -8%, rgba(217, 70, 239, 0.13), transparent 60%), "
            "#09090C"
        ),
        "card_sheen": "radial-gradient(540px 220px at 0% 0%, rgba(139, 92, 246, 0.10), transparent 70%)",
        "shadow_card": "inset 0 1px 0 rgba(255, 255, 255, 0.04), 0 18px 40px -20px rgba(0, 0, 0, 0.7)",
        "shadow_pop": "0 24px 56px -12px rgba(0, 0, 0, 0.75)",
        "btn_shadow": "0 10px 28px -8px rgba(139, 92, 246, 0.70)",
        # "Download ZIP" pill: diagonal fill, periwinkle -> magenta ring, soft glow.
        "dl_fill": "linear-gradient(135deg, #4833C9 0%, #4528A6 50%, #411B78 100%)",
        "dl_ring": "linear-gradient(100deg, #C9C4FB 0%, #BEB2F6 28%, #D077F3 58%, #E85AF5 100%)",
        "dl_glow": "0 0 0 1.5px rgba(5, 5, 10, 0.70)",
        "kpi_glow": "17%",
        "arc_glow": "28%",
    },
    "light": {
        "bg_base": "#F3F4F8",
        "bg_elevated": "#FFFFFF",
        "bg_surface": "#F6F6FB",
        "bg_input": "#FFFFFF",
        "border_subtle": "#DDDFE9",
        "border_active": "#CFD2DE",
        "text_primary": "#0E0F1A",
        "text_secondary": "#3F4259",
        "text_muted": "#5C607A",
        "text_inverse": "#FFFFFF",
        "accent_primary": "#6C5CE7",
        "accent_primary_hover": "#5848D6",
        "accent_secondary": "#A24BE8",
        "accent_text": "#5B4BD6",
        "accent_gradient": "linear-gradient(135deg, #6C5CE7 0%, #A24BE8 100%)",
        "success": "#16A34A",
        "danger": "#E11D48",
        "warning": "#D97706",
        "success_text": "#166534",
        "danger_text": "#BE123C",
        "chip_mix": "45%",
        "track": "rgba(16, 18, 40, 0.07)",
        "page_bg": (
            "radial-gradient(1000px 520px at 90% -14%, rgba(108, 92, 231, 0.14), transparent 62%), "
            "radial-gradient(760px 440px at -6% -10%, rgba(162, 75, 232, 0.08), transparent 60%), "
            "#F3F4F8"
        ),
        "card_sheen": "none",
        "shadow_card": "0 1px 2px rgba(16, 18, 40, 0.04), 0 12px 30px -14px rgba(16, 18, 40, 0.12)",
        "shadow_pop": "0 20px 50px -12px rgba(16, 18, 40, 0.24)",
        "btn_shadow": "0 10px 22px -8px rgba(108, 92, 231, 0.55)",
        "dl_fill": "linear-gradient(135deg, #5B48E0 0%, #5236C2 50%, #4A2A9E 100%)",
        "dl_ring": "linear-gradient(100deg, #B9B1FF 0%, #A99BF5 30%, #C06CF0 62%, #D946EF 100%)",
        "dl_glow": "0 6px 16px -10px rgba(108, 92, 231, 0.40)",
        "kpi_glow": "10%",
        "arc_glow": "25%",
    },
}

_FONT_IMPORT = (
    "@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');"
)

_BASE_CSS = """
:root {
    --font: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
    --r-sm: 10px;
    --r-md: 14px;
    --r-lg: 20px;
}

/* ---------- chrome ---------- */
/* The CSS/JS bootstrap element must take no space (it carries the crosshair script). */
.stElementContainer:has(> [data-testid="stHtml"] > style) { display: none !important; }
#MainMenu { visibility: hidden; }
footer { visibility: hidden; }
header[data-testid="stHeader"],
[data-testid="stToolbar"],
[data-testid="stDecoration"] {
    display: none !important;
    height: 0 !important;
}

/* ---------- canvas ---------- */
.stApp {
    background: var(--page-bg);
    background-attachment: fixed;
    color: var(--text-primary);
    font-family: var(--font);
    -webkit-font-smoothing: antialiased;
}
[data-testid="stAppViewContainer"],
[data-testid="stMain"] { background: transparent !important; }

.stApp :where(p, label, input, textarea, button, li, h1, h2, h3, h4, h5, h6, code, small) {
    font-family: var(--font) !important;
}

.block-container {
    max-width: 1480px !important;
    padding: 26px 40px 72px !important;
}

::selection { background: color-mix(in srgb, var(--accent-primary) 35%, transparent); }
.stApp button:focus-visible {
    outline: 2px solid var(--accent-primary) !important;
    outline-offset: 2px !important;
}
.stApp input:focus-visible { outline: none !important; }  /* the field wrapper shows the focus ring */

/* ---------- brand bar ---------- */
.rg-brand {
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin: 0 2px 4px;
}
.rg-brand-left { display: flex; align-items: center; gap: 12px; }
.rg-logo img { display: block; }
.rg-logo {
    width: 36px; height: 36px; border-radius: 11px;
    display: grid; place-items: center;
    background: var(--accent-gradient);
    box-shadow: var(--btn-shadow), inset 0 1px 0 rgba(255, 255, 255, 0.28);
}
.rg-brand-name {
    font-size: 19px; font-weight: 700; letter-spacing: -0.02em;
    color: var(--text-primary);
}
.rg-brand-tag { font-size: 13px; color: var(--text-muted); }

/* ---------- widget labels ---------- */
[data-testid="stWidgetLabel"] { min-height: 20px !important; margin-bottom: 6px !important; }
[data-testid="stWidgetLabel"] p,
label {
    font-size: 12px !important;
    font-weight: 600 !important;
    letter-spacing: 0.01em !important;
    color: var(--text-secondary) !important;
}

/* ---------- command bar ---------- */
.st-key-command_bar {
    position: relative;
    z-index: 20;
    overflow: visible !important;
    background-color: var(--bg-elevated);
    background-image: var(--card-sheen);
    border: 1px solid var(--border-subtle);
    border-radius: var(--r-lg);
    padding: 18px 22px 22px;
    box-shadow: var(--shadow-card);
}
[data-testid="stColumn"],
[data-testid="stColumn"] > [data-testid="stVerticalBlock"] { position: relative; }

/* ---------- inputs (React-Aria DOM first, BaseWeb fallback) ---------- */
[data-testid="stTextInputRootElement"],
[data-testid="stNumberInputContainer"],
[data-testid="stDateInputField"],
.stTextInput [data-baseweb="input"],
.stNumberInput [data-baseweb="input"],
.stDateInput [data-baseweb="input"] {
    background-color: var(--bg-input) !important;
    border: 1px solid var(--border-subtle) !important;
    border-radius: 12px !important;
    min-height: 44px !important;
    transition: border-color 160ms ease-out, box-shadow 160ms ease-out;
}
.stTextInput [data-baseweb="base-input"],
.stNumberInput [data-baseweb="base-input"],
.stDateInput [data-baseweb="base-input"] {
    background-color: transparent !important;
    border: none !important;
}
[data-testid="stTextInputRootElement"]:hover,
[data-testid="stNumberInputContainer"]:hover,
[data-testid="stDateInputField"]:hover { border-color: var(--border-active) !important; }
[data-testid="stTextInputRootElement"]:focus-within,
[data-testid="stNumberInputContainer"]:focus-within,
[data-testid="stDateInputField"]:focus-within,
.stTextInput [data-baseweb="input"]:focus-within,
.stNumberInput [data-baseweb="input"]:focus-within,
.stDateInput [data-baseweb="input"]:focus-within {
    border-color: var(--accent-primary) !important;
    box-shadow: 0 0 0 4px color-mix(in srgb, var(--accent-primary) 18%, transparent) !important;
}
.stTextInput input,
.stNumberInput input,
.stDateInput input,
[data-testid="stTextInputField"],
[data-testid="stNumberInputField"] {
    background-color: transparent !important;
    color: var(--text-primary) !important;
    font-size: 14px !important;
    font-weight: 500 !important;
    -webkit-text-fill-color: var(--text-primary);
}
[data-testid="stDateInputField"] [role="spinbutton"] { color: var(--text-primary) !important; font-weight: 500; }
[data-testid="stDateInputField"] [aria-hidden="true"] { color: var(--text-muted) !important; }
[data-testid="stDateInputField"] button,
[data-testid="stTextInputIcon"],
[data-testid="stTextInputClearButton"] { color: var(--text-muted) !important; background: transparent !important; }
[data-testid="stDateInputField"] button:hover { color: var(--accent-text) !important; }
.stTextInput input,
[data-testid="stTextInputField"] { text-transform: uppercase !important; font-weight: 600 !important; letter-spacing: 0.02em; }
.stTextInput input::placeholder,
[data-testid="stTextInputField"]::placeholder {
    text-transform: none; font-weight: 400; letter-spacing: 0;
    color: var(--text-muted) !important; -webkit-text-fill-color: var(--text-muted);
}
.stNumberInput button,
[data-testid="stNumberInputContainer"] button {
    background: transparent !important;
    color: var(--text-muted) !important;
    border: none !important;
}
.stNumberInput button:hover,
[data-testid="stNumberInputContainer"] button:hover { color: var(--accent-text) !important; }

/* ---------- buttons ---------- */
.st-key-compute_btn { margin-top: 26px !important; }
.st-key-compute_btn button {
    background: var(--accent-gradient) !important;
    color: var(--text-inverse) !important;
    border: none !important;
    border-radius: 12px !important;
    height: 44px !important;
    font-weight: 600 !important;
    font-size: 14px !important;
    letter-spacing: 0.01em !important;
    box-shadow: var(--btn-shadow), inset 0 1px 0 rgba(255, 255, 255, 0.24) !important;
    transition: transform 150ms ease-out, filter 150ms ease-out, box-shadow 150ms ease-out !important;
}
.st-key-compute_btn button p { color: var(--text-inverse) !important; }
.st-key-compute_btn button:hover {
    color: var(--text-inverse) !important;
    filter: brightness(1.08);
    transform: translateY(-1px);
}
.st-key-compute_btn button:active { transform: translateY(0) scale(0.985); }

.st-key-theme_toggle_btn { margin-top: 26px !important; }
.st-key-theme_toggle_btn button {
    width: 44px !important;
    height: 44px !important;
    min-height: 44px !important;
    padding: 0 !important;
    background-color: var(--bg-surface) !important;
    color: var(--text-secondary) !important;
    border: 1px solid var(--border-subtle) !important;
    border-radius: 999px !important;
    transition: border-color 150ms ease-out, color 150ms ease-out, background-color 150ms ease-out !important;
}
.st-key-theme_toggle_btn button:hover {
    border-color: var(--accent-primary) !important;
    color: var(--accent-text) !important;
}

/* ---------- locked (disabled) states ---------- */
[data-testid="stDateInputField"]:has(input:disabled),
[data-testid="stDateInputField"][aria-disabled="true"] { opacity: 0.75; cursor: not-allowed; }
[data-testid="stDateInputField"]:has(input:disabled) * { cursor: not-allowed !important; }
.st-key-compute_btn button:disabled,
.st-key-compute_btn button[disabled] {
    background: var(--bg-surface) !important;
    color: var(--text-muted) !important;
    box-shadow: none !important;
    opacity: 0.9;
    cursor: not-allowed !important;
    transform: none !important;
    filter: none !important;
}
.st-key-compute_btn button:disabled p { color: var(--text-muted) !important; }

/* ---------- ticker autocomplete ---------- */
.st-key-ticker_input { width: 100% !important; max-width: 100% !important; }
.st-key-ticker_input_dropdown {
    position: absolute !important;
    top: 76px !important;
    left: 0 !important;
    z-index: 1000 !important;
    width: max(100%, 400px) !important;
    background-color: var(--bg-elevated) !important;
    border: 1px solid var(--border-active) !important;
    border-radius: 16px !important;
    padding: 6px !important;
    margin-top: 0 !important;
    gap: 2px !important;
    overflow: hidden !important;
    box-shadow: var(--shadow-pop) !important;
}
.st-key-ticker_input_dropdown button {
    background-color: transparent !important;
    border: none !important;
    border-radius: 11px !important;
    color: var(--text-primary) !important;
    display: flex !important;
    justify-content: flex-start !important;
    align-items: center !important;
    text-align: left !important;
    padding: 9px 12px !important;
    height: auto !important;
    min-height: 0 !important;
    width: 100% !important;
    transition: background-color 120ms ease-out !important;
}
.st-key-ticker_input_dropdown button > div {
    width: 100% !important;
    display: flex !important;
    justify-content: flex-start !important;
    align-items: center !important;
    gap: 12px !important;
    text-align: left !important;
}
.st-key-ticker_input_dropdown button [data-testid="stIconMaterial"] { color: var(--accent-text) !important; }
.st-key-ticker_input_dropdown button:hover {
    background-color: color-mix(in srgb, var(--accent-primary) 13%, transparent) !important;
    color: var(--text-primary) !important;
}
.st-key-ticker_input_dropdown button p {
    font-size: 13px !important;
    line-height: 1.45 !important;
    margin: 0 !important;
    text-align: left !important;
    width: 100% !important;
    color: var(--text-primary) !important;
}
.st-key-ticker_input_dropdown button p strong { font-weight: 700; font-size: 14px; }
.st-key-ticker_input_dropdown button p small,
.st-key-ticker_input_dropdown button p [data-testid="stCaptionContainer"] { color: var(--text-muted) !important; }
.st-key-ticker_input_dropdown button code {
    font-size: 10.5px !important;
    font-weight: 600 !important;
    background-color: color-mix(in srgb, var(--accent-primary) 14%, transparent) !important;
    color: var(--accent-text) !important;
    border: none !important;
    padding: 1px 8px !important;
    border-radius: 999px !important;
}

/* ---------- date picker (React-Aria calendar) ---------- */
[data-testid="stDateInputCalendar"] {
    background-color: var(--bg-elevated) !important;
    color: var(--text-primary) !important;
    border: 1px solid var(--border-active) !important;
    border-radius: 16px !important;
    box-shadow: var(--shadow-pop) !important;
    padding: 6px !important;
}
[data-testid="stDateInputCalendar"] * { font-family: var(--font) !important; }
[data-testid="stDateInputCalendar"] header button,
[data-testid="stDateInputCalendar"] select,
[data-testid="stDateInputCalendar"] [role="combobox"] {
    background-color: transparent !important;
    color: var(--text-primary) !important;
    border-radius: 10px !important;
}
[data-testid="stDateInputCalendar"] select option { background: var(--bg-elevated); color: var(--text-primary); }
[data-testid="stDateInputCalendar"] header button:hover { background-color: var(--bg-surface) !important; }
[data-testid="stDateInputCalendar"] th { color: var(--text-muted) !important; font-weight: 600 !important; }
[data-testid="stDateInputCalendar"] [role="button"] {
    color: var(--text-primary) !important;
    border-radius: 10px !important;
}
[data-testid="stDateInputCalendar"] td [role="button"]:hover:not([data-disabled="true"]) {
    background-color: color-mix(in srgb, var(--accent-primary) 18%, transparent) !important;
}
[data-testid="stDateInputCalendar"] [data-outside-month="true"],
[data-testid="stDateInputCalendar"] [data-disabled="true"] { color: var(--text-muted) !important; opacity: 0.9; }
[data-testid="stDateInputCalendar"] [data-selected="true"] {
    background: var(--accent-gradient) !important;
    color: #FFFFFF !important;
    font-weight: 600;
}

/* ---------- native popovers (BaseWeb fallback, tooltips) ---------- */
div[data-baseweb="popover"] > div {
    background-color: var(--bg-elevated) !important;
    border: 1px solid var(--border-active) !important;
    border-radius: 16px !important;
    box-shadow: var(--shadow-pop) !important;
}
div[data-baseweb="calendar"],
div[data-baseweb="calendar"] * {
    background-color: transparent !important;
    color: var(--text-primary) !important;
    font-family: var(--font) !important;
}
div[data-baseweb="calendar"] [role="button"]:hover {
    background-color: color-mix(in srgb, var(--accent-primary) 16%, transparent) !important;
    border-radius: 10px !important;
}
div[data-baseweb="calendar"] [aria-selected="true"],
div[data-baseweb="calendar"] [aria-selected="true"] * {
    background: var(--accent-gradient) !important;
    color: #FFFFFF !important;
    border-radius: 10px !important;
}
[data-testid="stTooltipIcon"], [data-testid="stTooltipIcon"] svg { color: var(--text-muted) !important; }
[data-testid="stTooltipContent"] {
    background-color: var(--bg-elevated) !important;
    color: var(--text-primary) !important;
    border: 1px solid var(--border-active) !important;
    border-radius: 10px !important;
}

/* ---------- alerts & spinner ---------- */
[data-testid="stAlert"] {
    background-color: var(--bg-elevated) !important;
    border: 1px solid var(--border-active) !important;
    border-radius: var(--r-md) !important;
    color: var(--text-primary) !important;
}
[data-testid="stAlert"]:has([data-testid="stAlertContentError"]) { box-shadow: inset 3px 0 0 var(--danger); }
[data-testid="stAlert"]:has([data-testid="stAlertContentWarning"]) { box-shadow: inset 3px 0 0 var(--warning); }
[data-testid="stSpinner"] { color: var(--text-secondary) !important; }
[data-testid="stSpinner"] i,
[data-testid="stSpinner"] svg { border-top-color: var(--accent-primary) !important; }

/* ---------- page head (results) ---------- */
.rg-pagehead { margin: 8px 2px 2px; }
.rg-pagehead-main { display: flex; align-items: center; gap: 12px; flex-wrap: wrap; }
.rg-title {
    font-size: 30px; font-weight: 700; letter-spacing: -0.03em; line-height: 1.1;
    color: var(--text-primary);
}
.rg-subtitle { font-size: 13.5px; color: var(--text-muted); margin-top: 6px; }

/* Page-head row: title block on the left, "Download ZIP" pinned to the far right edge (flush
   with the KPI cards / command bar). As in the design, the pill sits ~4px below the title block's
   centre (its bottom edge just above the subtitle's): bottom-aligned, lifted by --dl-lift. */
.st-key-pagehead_row [data-testid="stHorizontalBlock"] {
    align-items: flex-end !important;
    flex-wrap: nowrap !important;
}
.st-key-pagehead_row [data-testid="stColumn"]:first-child {
    flex: 1 1 0 !important; width: auto !important; min-width: 0 !important;
}
.st-key-pagehead_row [data-testid="stColumn"]:last-child {
    flex: 0 0 auto !important; width: auto !important; min-width: 0 !important;
}
.st-key-pagehead_row [data-testid="stColumn"]:last-child > [data-testid="stVerticalBlock"] {
    align-items: flex-end;
}

/* ---------- download ZIP pill ---------- */
.st-key-download_zip_btn { width: auto !important; margin-bottom: 4.5px; }
.st-key-download_zip_btn [data-testid="stDownloadButton"] { display: flex; justify-content: flex-end; }
.st-key-download_zip_btn button {
    position: relative;
    box-sizing: border-box !important;
    height: 48px !important;
    min-height: 48px !important;
    min-width: 204px !important;
    padding: 0 24.5px 0 35px !important;  /* measured from the design: slightly more room before the icon */
    gap: 15px !important;
    display: inline-flex !important;
    align-items: center !important;
    justify-content: flex-start !important;
    border: 2px solid transparent !important;
    border-radius: 999px !important;
    background: var(--dl-fill) padding-box, var(--dl-ring) border-box !important;
    color: #FFFFFF !important;
    box-shadow: var(--dl-glow) !important;
    cursor: pointer;
    transition: transform 150ms ease-out, filter 150ms ease-out, box-shadow 150ms ease-out !important;
}
.st-key-download_zip_btn button:hover {
    color: #FFFFFF !important;
    filter: brightness(1.1);
    transform: translateY(-1px);
}
.st-key-download_zip_btn button:active { transform: translateY(0) scale(0.985); }
.st-key-download_zip_btn button p,
.st-key-download_zip_btn button [data-testid="stMarkdownContainer"] {
    margin: 0 !important;
    color: #FFFFFF !important;
    font-size: 16px !important;
    font-weight: 700 !important;
    line-height: 1 !important;
    letter-spacing: -0.005em !important;
    white-space: nowrap !important;
}
.st-key-download_zip_btn button > div,
.st-key-download_zip_btn button > div > span {
    display: inline-flex !important;
    align-items: center !important;
    justify-content: center !important;
    gap: 17px !important;
    margin: 0 !important;
    padding: 0 !important;
}
.st-key-download_zip_btn button > div > span > span { display: inline-flex; align-items: center; margin: 0 !important; }
/* Swap the icon-font glyph for the crisp 2px-stroke download icon used in the design. */
.st-key-download_zip_btn button [data-testid="stIconMaterial"] {
    flex: 0 0 20px;
    width: 20px !important;
    height: 20px !important;
    margin: 0 !important;
    font-size: 0 !important;
    color: transparent !important;
    background-color: #FFFFFF;
    -webkit-mask: var(--dl-icon) center / contain no-repeat;
    mask: var(--dl-icon) center / contain no-repeat;
}
/* NB: the SVG is percent-encoded on purpose. st.html's sanitizer drops a whole style block if its text contains a raw angle-bracket tag. */
.st-key-download_zip_btn { --dl-icon: url("data:image/svg+xml,%3Csvg%20xmlns='http://www.w3.org/2000/svg'%20viewBox='2%202%2020%2020'%20fill='none'%20stroke='black'%20stroke-width='1.8'%20stroke-linecap='round'%20stroke-linejoin='round'%3E%3Cpath%20d='M21%2015v4a2%202%200%200%201-2%202H5a2%202%200%200%201-2-2v-4'/%3E%3Cpolyline%20points='7%2010%2012%2015%2017%2010'/%3E%3Cline%20x1='12'%20y1='15'%20x2='12'%20y2='3'/%3E%3C/svg%3E"); }
@media (max-width: 640px) {
    .st-key-pagehead_row [data-testid="stHorizontalBlock"] { flex-wrap: wrap !important; row-gap: 14px; }
    .st-key-pagehead_row [data-testid="stColumn"]:first-child,
    .st-key-pagehead_row [data-testid="stColumn"]:last-child { flex: 1 1 100% !important; }
    .st-key-download_zip_btn { width: 100% !important; }
    .st-key-download_zip_btn [data-testid="stDownloadButton"],
    .st-key-download_zip_btn button { width: 100% !important; }
}

/* ---------- chips & pills ---------- */
.rg-chip {
    display: inline-flex; align-items: center; gap: 6px;
    padding: 5px 10px; border-radius: 999px;
    font-size: 12px; font-weight: 600; line-height: normal;
    color: color-mix(in srgb, var(--chip, var(--accent-text)) var(--chip-mix), var(--text-primary));
    background: color-mix(in srgb, var(--chip, var(--accent-primary)) 14%, transparent);
    border: 1px solid color-mix(in srgb, var(--chip, var(--accent-primary)) 24%, transparent);
    font-variant-numeric: tabular-nums;
}
.rg-dot { width: 8px; height: 8px; border-radius: 999px; background: var(--chip, var(--accent-primary)); }
.rg-pill {
    display: inline-flex; align-items: center; gap: 4px;
    padding: 3px 9px; border-radius: 999px;
    font-size: 12px; font-weight: 600; font-variant-numeric: tabular-nums;
}
.rg-pill.up   { color: var(--success-text); background: color-mix(in srgb, var(--success) 14%, transparent); }
.rg-pill.down { color: var(--danger-text); background: color-mix(in srgb, var(--danger) 14%, transparent); }
.rg-pill.flat { color: var(--text-secondary); background: var(--bg-surface); }

/* ---------- KPI cards ---------- */
.rg-kpi {
    position: relative;
    overflow: hidden;
    display: flex; flex-direction: column; gap: 16px;
    min-height: 150px;
    height: 100%; box-sizing: border-box;
    padding: 18px 20px 16px;
    background-color: var(--bg-elevated);
    border: 1px solid var(--border-subtle);
    border-radius: var(--r-lg);
    box-shadow: var(--shadow-card);
    transition: border-color 160ms ease-out;
}
.rg-kpi::before {
    content: ""; position: absolute; inset: 0; pointer-events: none;
    background: radial-gradient(280px 150px at 0% 0%, color-mix(in srgb, var(--kpi) var(--kpi-glow), transparent), transparent 72%);
}
.rg-kpi:hover { border-color: color-mix(in srgb, var(--kpi) 40%, var(--border-subtle)); }
.rg-kpi > * { position: relative; }
.rg-kpi-top { display: flex; align-items: center; justify-content: space-between; gap: 10px; }
.rg-kpi-label { font-size: 13px; font-weight: 600; color: var(--text-secondary); }
.rg-icon { width: 16px; height: 16px; display: block; }
.rg-kpi-icon {
    width: 32px; height: 32px; border-radius: 10px; flex: 0 0 auto;
    display: grid; place-items: center; color: var(--kpi);
    background: color-mix(in srgb, var(--kpi) 14%, transparent);
    border: 1px solid color-mix(in srgb, var(--kpi) 24%, transparent);
}
.rg-kpi-body { flex: 1 1 auto; display: flex; align-items: flex-end; justify-content: space-between; gap: 12px; }
.rg-kpi-row { display: flex; flex-direction: column; align-items: flex-start; gap: 10px; }
.rg-kpi-value {
    font-size: 34px; font-weight: 700; letter-spacing: -0.035em; line-height: 1;
    font-variant-numeric: tabular-nums;
    color: var(--text-primary);
}
.rg-kpi-sub { font-size: 12.5px; font-weight: 500; color: var(--text-secondary); margin-top: 9px; font-variant-numeric: tabular-nums; }
.rg-spark { flex: 0 0 auto; width: 101px; min-width: 0; max-width: none; height: auto; opacity: 0.95; }
.rg-pill, .rg-kpi-value { white-space: nowrap; }

/* equal-height KPI cards: stretch the Streamlit wrappers around each card */
[data-testid="stHorizontalBlock"]:has(.rg-kpi) { align-items: stretch; }
[data-testid="stColumn"]:has(.rg-kpi) { align-self: stretch; }
[data-testid="stColumn"]:has(.rg-kpi) > [data-testid="stVerticalBlock"],
[data-testid="stColumn"]:has(.rg-kpi) .stElementContainer,
[data-testid="stColumn"]:has(.rg-kpi) [data-testid="stHtml"] {
    height: 100%;
}

/* ---------- chart cards ---------- */
[class*="st-key-card_"] {
    position: relative;
    background-color: var(--bg-elevated);
    background-image: var(--card-sheen);
    border: 1px solid var(--border-subtle);
    border-radius: var(--r-lg);
    padding: 20px 22px 12px;
    box-shadow: var(--shadow-card);
    gap: 0.35rem !important;
}
.st-key-card_price, .st-key-card_regime { min-height: 408px; }
.rg-card-head {
    display: flex; align-items: flex-start; justify-content: space-between; gap: 12px;
    margin-bottom: 6px;
}
.rg-card-title { font-size: 16px; font-weight: 650; letter-spacing: -0.015em; color: var(--text-primary); }
.rg-card-sub { font-size: 12.5px; color: var(--text-muted); margin-top: 3px; }
.stPlotlyChart, [data-testid="stPlotlyChart"] { background: transparent !important; }

/* ---------- percentile snapshot (gauge) ---------- */
.rg-gauge-wrap { position: relative; width: 100%; max-width: 300px; margin: 8px auto 6px; }
.rg-gauge { display: block; width: 100%; height: auto; filter: drop-shadow(0 0 10px color-mix(in srgb, var(--accent-primary) var(--arc-glow), transparent)); }
.rg-gauge-center { position: absolute; left: 0; right: 0; bottom: 3%; text-align: center; }
.rg-gauge-main { font-size: 26px; font-weight: 700; letter-spacing: -0.03em; line-height: 1.1; color: var(--text-primary); }
.rg-gauge-sub { font-size: 11.5px; font-weight: 500; color: var(--text-muted); margin-top: 2px; }
.rg-legend { display: flex; flex-direction: column; margin-top: 4px; }
.rg-legend-row {
    display: flex; align-items: center; gap: 10px;
    padding: 10px 2px; border-top: 1px solid var(--border-subtle);
}
.rg-legend-name { font-size: 13px; font-weight: 500; color: var(--text-secondary); flex: 1; }
.rg-legend-zone { font-size: 12px; color: var(--text-muted); }
.rg-legend-val { font-size: 14px; font-weight: 700; color: var(--text-primary); font-variant-numeric: tabular-nums; min-width: 54px; text-align: right; }

/* ---------- empty state ---------- */
.rg-hero {
    position: relative; overflow: hidden;
    min-height: 60vh;
    display: flex; flex-direction: column; align-items: center; justify-content: center;
    text-align: center; padding: 48px 20px 120px;
    margin-top: 14px;
    border: 1px solid var(--border-subtle);
    border-radius: 28px;
    background-color: var(--bg-elevated);
    background-image: var(--card-sheen);
    box-shadow: var(--shadow-card);
}
.rg-orb { position: absolute; border-radius: 999px; filter: blur(80px); pointer-events: none; opacity: 0.5; animation: rg-drift 22s ease-in-out infinite alternate; }
.rg-orb.a { width: 340px; height: 340px; left: 8%;  top: -80px;  background: var(--accent-primary); }
.rg-orb.b { width: 300px; height: 300px; right: 6%; top: 20%;   background: var(--accent-secondary); animation-delay: -8s; }
@keyframes rg-drift { from { transform: translate3d(0, 0, 0) scale(1); } to { transform: translate3d(36px, 28px, 0) scale(1.12); } }
.rg-hero > :not(.rg-orb):not(.rg-bottom-wave) { position: relative; }
.rg-hero-title {
    max-width: 760px;
    font-size: clamp(30px, 4.4vw, 52px); font-weight: 750; letter-spacing: -0.04em; line-height: 1.06;
    color: var(--text-primary); margin-top: 22px;
}
.rg-hero-copy { max-width: 520px; font-size: 16px; line-height: 1.55; color: var(--text-secondary); margin-top: 16px; }
.rg-hero-chips { display: flex; gap: 10px; flex-wrap: wrap; justify-content: center; margin-top: 26px; }
.rg-hero-hint { font-size: 13px; color: var(--text-muted); margin-top: 22px; }
.rg-bottom-wave { position: absolute; bottom: 0; left: 0; width: 100%; height: 120px; pointer-events: none; opacity: 0.8; }

@media (prefers-reduced-motion: reduce) {
    .rg-orb { animation: none; }
    .stApp * { transition: none !important; }
}
@media (max-width: 900px) {
    .block-container { padding: 16px 16px 48px !important; }
    .rg-kpi-value { font-size: 28px; }
    .rg-brand-tag { display: none; }
    .st-key-card_price, .st-key-card_regime { min-height: 0; }
}
"""


def inject_theme_css(theme: str) -> None:
    """Inject Aurora CSS tokens and widget overrides for dark or light mode."""
    t = THEME_TOKENS["light"] if theme == "light" else THEME_TOKENS["dark"]
    root_vars = "\n".join(f"--{k.replace('_', '-')}: {v};" for k, v in t.items())
    # The crosshair-sync <script> rides along in this existing (zero-height) element so no
    # extra element / layout gap is added. It is a singleton, so re-injection is harmless.
    st.html(
        f"<style>\n{_FONT_IMPORT}\n:root {{\n{root_vars}\n}}\n{_BASE_CSS}\n</style>"
        + CROSSHAIR_SYNC_HTML,
        unsafe_allow_javascript=True,
    )


@st.cache_data(ttl=86400, max_entries=1, show_spinner=False)
def load_tickers_registry() -> pd.DataFrame:
    """Cache Tiingo supported tickers registry for 24h."""
    return get_tiingo_tickers()


@st.cache_data(ttl=3600, max_entries=50, show_spinner=False)
def load_ohlcv_data(ticker: str, start_date: str, end_date: str) -> pd.DataFrame:
    """Cache Tiingo EOD OHLCV responses to preserve free-tier rate limits."""
    return fetch_ohlcv_data(ticker=ticker, start_date=start_date, end_date=end_date)


def _latest_valid(series: pd.Series) -> float | None:
    """Return the most recent non-NaN float value from a Series, or None."""
    valid = series.dropna()
    if valid.empty:
        return None
    return float(valid.iloc[-1])


# ---------------------------------------------------------------------------
# Presentation helpers (read-only over already-computed data; no metric logic)
# ---------------------------------------------------------------------------
_ICONS = {
    "percent": '<line x1="19" y1="5" x2="5" y2="19"/><circle cx="6.5" cy="6.5" r="2.5"/><circle cx="17.5" cy="17.5" r="2.5"/>',
    "trend": '<polyline points="22 7 13.5 15.5 8.5 10.5 2 17"/><polyline points="16 7 22 7 22 13"/>',
    "pulse": '<polyline points="22 12 18 12 15 21 9 3 6 12 2 12"/>',
    "bars": '<path d="M7 20V11"/><path d="M12 20V4"/><path d="M17 20v-6"/>',
}


def _svg_img(svg: str, css_class: str = "", alt: str = "") -> str:
    """Embed SVG as a data-URI <img>. st.html strips inline <svg>, but keeps <img>."""
    b64 = base64.b64encode(svg.encode("utf-8")).decode("ascii")
    return f'<img class="{css_class}" alt="{html.escape(alt)}" src="data:image/svg+xml;base64,{b64}">'


def _icon_svg(name: str, color: str) -> str:
    return _svg_img(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="16" height="16" fill="none" '
        f'stroke="{color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        f"{_ICONS[name]}</svg>",
        "rg-icon",
    )


def _tail_values(series: pd.Series, n: int = 18) -> list[float]:
    """Last n valid observations as plain floats."""
    return [float(v) for v in series.dropna().iloc[-n:]]


def _delta_vs(series: pd.Series, lag: int = 5) -> tuple[str, str] | None:
    """(text, tone) for the change vs `lag` observations ago, or None if too short."""
    valid = series.dropna()
    if len(valid) <= lag:
        return None
    d = float(valid.iloc[-1] - valid.iloc[-1 - lag])
    if d > 0.05:
        return f"↑ {d:.1f} pts", "up"
    if d < -0.05:
        return f"↓ {abs(d):.1f} pts", "down"
    return "→ 0.0 pts", "flat"


def _dot_sparkline(
    values: list[float],
    color: str,
    vmin: float | None = None,
    vmax: float | None = None,
    rows: int = 7,
) -> str:
    """Dot-matrix sparkline (columns of dots, height ∝ value) as inline SVG."""
    if len(values) < 2:
        return ""
    lo = min(values) if vmin is None else vmin
    hi = max(values) if vmax is None else vmax
    span = (hi - lo) or 1.0
    step, radius = 5.6, 1.9
    width, height = len(values) * step, rows * step
    dots = []
    for i, v in enumerate(values):
        norm = max(0.0, min(1.0, (v - lo) / span))
        count = 2 + round(norm * (rows - 2))
        cx = i * step + step / 2
        for j in range(count):
            cy = height - (j * step + step / 2)
            dots.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{radius}"/>')
    return _svg_img(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width:.1f} {height:.1f}" '
        f'width="{width:.0f}" height="{height:.0f}" fill="{color}">{"".join(dots)}</svg>',
        "rg-spark",
    )


def _zone(value: float | None) -> str:
    """Quartile-style wording for a 0-100 percentile."""
    if value is None:
        return "—"
    if value < 25:
        return "Low"
    if value < 75:
        return "Mid"
    return "High"


def _render_kpi_card(
    label: str,
    value: str,
    sub_value: str,
    *,
    icon: str = "percent",
    accent: str = "#8B5CF6",
    delta: tuple[str, str] | None = None,
    spark_svg: str = "",
) -> None:
    """Render a single Aurora KPI card (label, hero value, delta pill, dot sparkline)."""
    pill = ""
    if delta is not None:
        pill = f'<span class="rg-pill {html.escape(delta[1])}" title="vs 5 sessions ago">{html.escape(delta[0])}</span>'
    st.html(
        f"""
        <div class="rg-kpi" style="--kpi:{accent}">
            <div class="rg-kpi-top">
                <div class="rg-kpi-label">{html.escape(label)}</div>
                <div class="rg-kpi-icon">{_icon_svg(icon, accent)}</div>
            </div>
            <div class="rg-kpi-body">
                <div>
                    <div class="rg-kpi-row">
                        <div class="rg-kpi-value">{html.escape(value)}</div>
                        {pill}
                    </div>
                    <div class="rg-kpi-sub">{html.escape(sub_value)}</div>
                </div>
                {spark_svg}
            </div>
        </div>
        """
    )


def _card_head(title: str, subtitle: str, meta_html: str = "") -> str:
    return (
        '<div class="rg-card-head"><div>'
        f'<div class="rg-card-title">{html.escape(title)}</div>'
        f'<div class="rg-card-sub">{html.escape(subtitle)}</div>'
        f"</div>{meta_html}</div>"
    )


def _value_chip(text: str, color: str) -> str:
    return f'<span class="rg-chip" style="--chip:{color}">{html.escape(text)}</span>'


_GROWTH_CHIP_COLORS = {"up": "var(--success)", "down": "var(--danger)", "flat": "var(--text-secondary)"}


def _price_stat_chips(growth: PriceGrowth) -> str:
    """Price-card header chips: growth (CAGR / Total Return) then the first -> last adjClose range."""
    price_range = format_price_range(growth)
    if price_range is None:
        return ""
    return (
        '<div style="display:flex;align-items:center;justify-content:flex-end;flex-wrap:wrap;gap:12px">'
        + _value_chip(format_growth(growth), _GROWTH_CHIP_COLORS[growth.tone])
        + _value_chip(price_range, "var(--accent-primary)")
        + "</div>"
    )


def _render_regime_card(
    rows: list[tuple[str, str, float | None]],
    ticker: str,
    window: int,
    track: str,
) -> None:
    """Concentric semi-gauge of the latest return / volatility / volume percentiles."""
    cx, cy = 130, 124
    arcs, legend = [], []
    for (label, color, val), r in zip(rows, (104, 82, 60)):
        d = f"M {cx - r} {cy} A {r} {r} 0 0 1 {cx + r} {cy}"
        arcs.append(
            f'<path d="{d}" pathLength="100" fill="none" stroke="{track}" stroke-width="12" stroke-linecap="round"/>'
        )
        if val is not None and val > 0:
            v = max(0.0, min(100.0, val))
            arcs.append(
                f'<path d="{d}" pathLength="100" fill="none" stroke="{color}" stroke-width="12" '
                f'stroke-linecap="round" stroke-dasharray="{v:.2f} 100"/>'
            )
        shown = f"{val:.1f}%" if val is not None else "—"
        legend.append(
            f'<div class="rg-legend-row" style="--chip:{color}"><span class="rg-dot"></span>'
            f'<span class="rg-legend-name">{html.escape(label)}</span>'
            f'<span class="rg-legend-zone">{_zone(val)}</span>'
            f'<span class="rg-legend-val">{shown}</span></div>'
        )
    gauge = _svg_img(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 260 134" width="260" height="134">'
        f'{"".join(arcs)}</svg>',
        "rg-gauge",
        alt=f"Latest percentiles for {ticker}",
    )
    st.html(
        f"""
        <div class="rg-gauge-wrap">
            {gauge}
            <div class="rg-gauge-center">
                <div class="rg-gauge-main">{html.escape(ticker)}</div>
                <div class="rg-gauge-sub">{window}d window</div>
            </div>
        </div>
        <div class="rg-legend">{"".join(legend)}</div>
        """
    )


_LOGO_PATH = "M3 15c3 0 3.5-7 6.5-7s3 8 6 8 3-5 5.5-5"


def _logo_glyph(size: int) -> str:
    return _svg_img(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="{size}" height="{size}" fill="none" '
        f'stroke="#fff" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="{_LOGO_PATH}"/></svg>'
    )


def _render_brand_bar() -> None:
    st.html(
        f"""
        <div class="rg-brand">
            <div class="rg-brand-left">
                <div class="rg-logo">{_logo_glyph(22)}</div>
                <div class="rg-brand-name">Regimizer</div>
            </div>
            <div class="rg-brand-tag">Market regime &amp; percentile analytics</div>
        </div>
        """
    )


def _toggle_theme() -> None:
    """Switch active theme between dark and light."""
    current = st.session_state.get("theme", "dark")
    st.session_state["theme"] = "light" if current == "dark" else "dark"


# --- Initialize Session State ---
st.session_state.setdefault("theme", "dark")
active_theme: str = st.session_state["theme"]
inject_theme_css(active_theme)
_render_brand_bar()

# --- Load Supported Tickers Registry ---
tickers_df: pd.DataFrame | None = None
try:
    tickers_df = load_tickers_registry()
except Exception as exc:
    st.warning(f"Ticker autocomplete unavailable: {exc}", title="Registry Notice")

# --- Top Control Bar ---
with st.container(key="command_bar"):
    col_ticker, col_start, col_end, col_window, col_compute, col_theme = st.columns(
        [1.25, 1.15, 1.15, 0.95, 0.95, 0.35],
        vertical_alignment="top",
    )

    with col_ticker:
        selected_ticker = ticker_name_input(tickers_df=tickers_df, key="ticker_input")

    # A ticker is valid only if it exactly matches the registry. Its coverage window
    # (startDate..endDate) is what the date pickers allow. No valid ticker -> locked.
    # (If the registry itself failed to load, validation is impossible, so any typed
    # ticker is accepted with fallback bounds instead of locking the app forever.)
    ticker_row = lookup_ticker(tickers_df, selected_ticker)
    if ticker_row is not None:
        date_bounds = compute_date_bounds(selected_ticker, ticker_row)
    elif tickers_df is None and selected_ticker:
        date_bounds = compute_date_bounds(selected_ticker, None)
    else:
        date_bounds = None

    with col_start:
        selected_start = start_date_input(date_bounds, key="start_date_input")
    with col_end:
        selected_end = end_date_input(date_bounds, key="end_date_input")
    with col_window:
        selected_window = window_length_input(key="window_input")
    with col_compute:
        compute_clicked = st.button(
            "Compute",
            icon=":material/play_arrow:",
            type="primary",
            width="stretch",
            key="compute_btn",
            disabled=date_bounds is None or selected_start is None or selected_end is None,
        )
    with col_theme:
        theme_icon = ":material/light_mode:" if active_theme == "dark" else ":material/dark_mode:"
        st.button(
            "",
            icon=theme_icon,
            key="theme_toggle_btn",
            help="Switch to light mode" if active_theme == "dark" else "Switch to dark mode",
            on_click=_toggle_theme,
        )

# --- Handle Compute Action ---
if compute_clicked:
    live_ticker = (st.session_state.get("ticker_input") or selected_ticker or "").strip().upper()
    if not live_ticker or date_bounds is None or live_ticker != date_bounds.ticker:
        st.error("Please select a valid ticker from the list first.", title="Invalid Input")
    elif (range_error := validate_date_range(date_bounds, selected_start, selected_end)) is not None:
        st.error(range_error[1], title=range_error[0])
    else:
        st.session_state["active_query"] = {
            "ticker": live_ticker,
            "start_date": selected_start.isoformat(),
            "end_date": selected_end.isoformat(),
            "window": int(selected_window),
        }

# --- Render Dashboard Results ---
active_query = st.session_state.get("active_query")
if not active_query:
    _t = THEME_TOKENS["light"] if active_theme == "light" else THEME_TOKENS["dark"]
    _chips = "".join(
        f'<span class="rg-chip" style="--chip:{METRIC_LINE_COLORS[k]}"><span class="rg-dot"></span>{name}</span>'
        for k, name in (
            ("return", "Return percentile"),
            ("volatility", "Volatility percentile"),
            ("volume", "Volume percentile"),
        )
    )
    _c1, _c2 = _t["accent_primary"], _t["accent_secondary"]
    _wave = _svg_img(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1440 120" preserveAspectRatio="none" width="1440" height="120">'
        '<defs><linearGradient id="g" x1="0" y1="0" x2="1440" y2="0" gradientUnits="userSpaceOnUse">'
        f'<stop offset="0" stop-color="{_c1}" stop-opacity="0.05"/>'
        f'<stop offset="0.5" stop-color="{_c2}" stop-opacity="0.6"/>'
        f'<stop offset="1" stop-color="{_c1}" stop-opacity="0.05"/></linearGradient></defs>'
        '<path d="M0,78 C240,18 480,108 720,66 C960,24 1200,96 1440,54 L1440,120 L0,120 Z" fill="url(#g)" fill-opacity="0.18"/>'
        '<path d="M0,78 C240,18 480,108 720,66 C960,24 1200,96 1440,54" stroke="url(#g)" stroke-width="1.75" fill="none"/></svg>',
        "rg-bottom-wave",
    )
    st.html(
        f"""
        <div class="rg-hero">
            <div class="rg-orb a"></div>
            <div class="rg-orb b"></div>
            <div class="rg-logo" style="width:56px;height:56px;border-radius:17px">{_logo_glyph(32)}</div>
            <div class="rg-hero-title">See where today sits in the market’s own history</div>
            <div class="rg-hero-copy">
                Regimizer ranks any ticker’s rolling return, volatility and volume against its full
                past, so you can tell a quiet tape from a stretched one at a glance.
            </div>
            <div class="rg-hero-chips">{_chips}</div>
            <div class="rg-hero-hint">Choose a ticker and date range above, then press Compute.</div>
            {_wave}
        </div>
        """
    )
else:
    q_ticker = active_query["ticker"]
    q_start = active_query["start_date"]
    q_end = active_query["end_date"]
    q_window = active_query["window"]

    try:
        with st.spinner(f"Fetching EOD data and computing {q_window}d metrics for {q_ticker}..."):
            ohlc_df = load_ohlcv_data(q_ticker, q_start, q_end)
            ret_df = returns_percentile(ohlc_df, q_window)
            vol_df = volatility_percentile(ohlc_df, q_window)
            volm_df = volume_percentile(ohlc_df, q_window)
            # One shared timeline for every chart (the fetched range, incl. the rolling warm-up).
            chart_x_range = time_range(ohlc_df["date"])
    except Exception as exc:
        st.error(str(exc), title="Computation Error")
        st.stop()

    # Extract latest values for KPI strip
    ret_pct_col = f"rolling_{q_window}d_return_pct"
    ret_perc_col = f"rolling_{q_window}d_return_percentile"
    vol_pct_col = f"rolling_{q_window}d_volatility_pct"
    vol_perc_col = f"rolling_{q_window}d_volatility_percentile"
    volm_ann_col = f"rolling_{q_window}d_annualized_volume"
    volm_perc_col = f"rolling_{q_window}d_volume_percentile"

    latest_ret_perc = _latest_valid(ret_df[ret_perc_col])
    latest_ret_pct = _latest_valid(ret_df[ret_pct_col])
    latest_vol_perc = _latest_valid(vol_df[vol_perc_col])
    latest_vol_pct = _latest_valid(vol_df[vol_pct_col])
    latest_volm_perc = _latest_valid(volm_df[volm_perc_col])
    latest_volm_ann = _latest_valid(volm_df[volm_ann_col])
    latest_price = _latest_valid(ohlc_df["adjClose"])
    price_stats = price_growth(ohlc_df)  # price-chart header only: CAGR / Total Return + first -> last price

    # --- Page head: title block (left) + "Download ZIP" (far right) ---
    def _build_zip() -> bytes:
        """Runs only when the user clicks Download (deferred), never on a normal rerun."""
        return build_analysis_zip(
            ticker=q_ticker,
            window=q_window,
            ohlcv=ohlc_df,
            returns=ret_df,
            volatility=vol_df,
            volume=volm_df,
        )

    with st.container(key="pagehead_row"):
        head_col, download_col = st.columns([1, 1], vertical_alignment="bottom", gap="medium")
        with head_col:
            st.html(
                f"""
                <div class="rg-pagehead">
                    <div class="rg-pagehead-main">
                        <div class="rg-title">{html.escape(q_ticker)}</div>
                        {_value_chip(f"{q_window}-day window", "var(--accent-primary)")}
                    </div>
                    <div class="rg-subtitle">Rolling percentile analysis · {html.escape(q_start)} → {html.escape(q_end)}</div>
                </div>
                """
            )
        with download_col:
            st.download_button(
                "Download ZIP",
                data=_build_zip,
                file_name=zip_filename(q_ticker, q_window, q_start, q_end),
                mime=ZIP_MIME,
                icon=":material/download:",
                key="download_zip_btn",
                on_click="ignore",
                width="content",
            )

    _tk = THEME_TOKENS["light"] if active_theme == "light" else THEME_TOKENS["dark"]
    c_ret, c_vol, c_volm = (METRIC_LINE_COLORS[k] for k in ("return", "volatility", "volume"))
    c_pct = _tk["danger"] if (latest_ret_pct or 0) < 0 else _tk["success"]

    # --- KPI Card Strip (4 cards) ---
    kpi1, kpi2, kpi3, kpi4 = st.columns(4, gap="medium")
    with kpi1:
        _render_kpi_card(
            "Return Percentile",
            f"{latest_ret_perc:.1f}%" if latest_ret_perc is not None else "—",
            f"{q_ticker} · {q_window}d window",
            icon="percent",
            accent=c_ret,
            delta=_delta_vs(ret_df[ret_perc_col]),
            spark_svg=_dot_sparkline(_tail_values(ret_df[ret_perc_col]), c_ret, 0, 100),
        )
    with kpi2:
        _render_kpi_card(
            f"Rolling Return ({q_window}d)",
            f"{latest_ret_pct:+.2f}%" if latest_ret_pct is not None else "—",
            f"adjClose: ${latest_price:,.2f}" if latest_price is not None else "adjClose: —",
            icon="trend",
            accent=c_pct,
            delta=_delta_vs(ret_df[ret_pct_col]),
            spark_svg=_dot_sparkline(_tail_values(ret_df[ret_pct_col]), c_pct),
        )
    with kpi3:
        _render_kpi_card(
            "Volatility Percentile",
            f"{latest_vol_perc:.1f}%" if latest_vol_perc is not None else "—",
            f"Ann. Vol: {latest_vol_pct:.2f}%" if latest_vol_pct is not None else "Ann. Vol: —",
            icon="pulse",
            accent=c_vol,
            delta=_delta_vs(vol_df[vol_perc_col]),
            spark_svg=_dot_sparkline(_tail_values(vol_df[vol_perc_col]), c_vol, 0, 100),
        )
    with kpi4:
        _render_kpi_card(
            "Volume Percentile",
            f"{latest_volm_perc:.1f}%" if latest_volm_perc is not None else "—",
            f"Ann. Vol: {latest_volm_ann:,.0f}" if latest_volm_ann is not None else "Ann. Vol: —",
            icon="bars",
            accent=c_volm,
            delta=_delta_vs(volm_df[volm_perc_col]),
            spark_svg=_dot_sparkline(_tail_values(volm_df[volm_perc_col]), c_volm, 0, 100),
        )

    chart_cfg = {"displayModeBar": False, "scrollZoom": False}

    # --- Price Chart (adjClose) + percentile snapshot ---
    col_price, col_regime = st.columns([2.2, 1], gap="medium")
    with col_price:
        with st.container(key="card_price"):
            st.html(
                _card_head(
                    f"{q_ticker} adjusted close",
                    "Dividend- and split-adjusted daily price",
                    _price_stat_chips(price_stats) if latest_price is not None else "",
                )
            )
            price_fig = build_price_chart(ohlc_df, q_ticker, theme=active_theme, x_range=chart_x_range)
            st.plotly_chart(
                price_fig,
                width="stretch",
                theme=None,
                config=chart_cfg,
                alt=f"{q_ticker} adjusted close price line chart from {q_start} to {q_end}",
            )
    with col_regime:
        with st.container(key="card_regime"):
            st.html(_card_head("Percentile snapshot", "Where the latest reading ranks in its own history"))
            _render_regime_card(
                [
                    ("Return", c_ret, latest_ret_perc),
                    ("Volatility", c_vol, latest_vol_perc),
                    ("Volume", c_volm, latest_volm_perc),
                ],
                q_ticker,
                q_window,
                _tk["track"],
            )

    # --- Stacked Pure Percentile Charts (0-100, no threshold bands) ---
    with st.container(key="card_return"):
        st.html(
            _card_head(
                f"Return percentile ({q_window}d)",
                "Rolling return ranked against its own history",
                _value_chip(f"{latest_ret_perc:.1f}%", c_ret) if latest_ret_perc is not None else "",
            )
        )
        ret_fig = build_percentile_chart(
            ret_df,
            ret_perc_col,
            f"Return Percentile ({q_window}d)",
            METRIC_LINE_COLORS["return"],
            theme=active_theme,
            x_range=chart_x_range,
        )
        st.plotly_chart(
            ret_fig,
            width="stretch",
            theme=None,
            config=chart_cfg,
            alt=f"{q_ticker} {q_window}-day rolling return percentile chart",
        )

    with st.container(key="card_volatility"):
        st.html(
            _card_head(
                f"Volatility percentile ({q_window}d)",
                "Annualized volatility ranked against its own history",
                _value_chip(f"{latest_vol_perc:.1f}%", c_vol) if latest_vol_perc is not None else "",
            )
        )
        vol_fig = build_percentile_chart(
            vol_df,
            vol_perc_col,
            f"Volatility Percentile ({q_window}d)",
            METRIC_LINE_COLORS["volatility"],
            theme=active_theme,
            x_range=chart_x_range,
        )
        st.plotly_chart(
            vol_fig,
            width="stretch",
            theme=None,
            config=chart_cfg,
            alt=f"{q_ticker} {q_window}-day annualized volatility percentile chart",
        )

    with st.container(key="card_volume"):
        st.html(
            _card_head(
                f"Volume percentile ({q_window}d)",
                "Annualized volume ranked against its own history",
                _value_chip(f"{latest_volm_perc:.1f}%", c_volm) if latest_volm_perc is not None else "",
            )
        )
        volm_fig = build_percentile_chart(
            volm_df,
            volm_perc_col,
            f"Volume Percentile ({q_window}d)",
            METRIC_LINE_COLORS["volume"],
            theme=active_theme,
            x_range=chart_x_range,
        )
        st.plotly_chart(
            volm_fig,
            width="stretch",
            theme=None,
            config=chart_cfg,
            alt=f"{q_ticker} {q_window}-day annualized volume percentile chart",
        )
