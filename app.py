"""Regimizer — Quantitative Market Regime & Percentile Analytics Dashboard."""

import html

import pandas as pd
import streamlit as st

from charts.percentile_charts import METRIC_LINE_COLORS, build_percentile_chart
from charts.price_chart import build_price_chart
from data.tickers_registry import get_tiingo_tickers
from data.tiingo_data_fetcher import fetch_ohlcv_data
from metrics.returns_percentile import returns_percentile
from metrics.volatility_percentile import volatility_percentile
from metrics.volume_percentile import volume_percentile
from ui.date_input import end_date_input, start_date_input
from ui.ticker_input import ticker_name_input
from ui.window_input import window_length_input

st.set_page_config(
    page_title="Regimizer",
    layout="wide",
    initial_sidebar_state="collapsed",
)

THEME_TOKENS = {
    "dark": {
        "bg_base": "#0A0E1A",
        "bg_elevated": "#111827",
        "bg_surface": "#1A1F2E",
        "bg_input": "#0F1420",
        "border_subtle": "#1E293B",
        "border_active": "#334155",
        "text_primary": "#F1F5F9",
        "text_secondary": "#94A3B8",
        "text_muted": "#64748B",
        "text_inverse": "#0A0E1A",
        "accent_primary": "#3B82F6",
        "accent_primary_hover": "#2563EB",
    },
    "light": {
        "bg_base": "#F8FAFC",
        "bg_elevated": "#FFFFFF",
        "bg_surface": "#F1F5F9",
        "bg_input": "#FFFFFF",
        "border_subtle": "#E2E8F0",
        "border_active": "#CBD5E1",
        "text_primary": "#0F172A",
        "text_secondary": "#475569",
        "text_muted": "#94A3B8",
        "text_inverse": "#FFFFFF",
        "accent_primary": "#3B82F6",
        "accent_primary_hover": "#2563EB",
    },
}


def inject_theme_css(theme: str) -> None:
    """Inject DESIGN.md CSS tokens and widget overrides for dark or light mode."""
    t = THEME_TOKENS["light"] if theme == "light" else THEME_TOKENS["dark"]
    st.html(
        f"""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');

        :root {{
            --bg-base: {t['bg_base']};
            --bg-elevated: {t['bg_elevated']};
            --bg-surface: {t['bg_surface']};
            --bg-input: {t['bg_input']};
            --border-subtle: {t['border_subtle']};
            --border-active: {t['border_active']};
            --text-primary: {t['text_primary']};
            --text-secondary: {t['text_secondary']};
            --text-muted: {t['text_muted']};
            --text-inverse: {t['text_inverse']};
            --accent-primary: {t['accent_primary']};
            --accent-primary-hover: {t['accent_primary_hover']};
        }}

        #MainMenu {{ visibility: hidden; }}
        footer {{ visibility: hidden; }}
        header[data-testid="stHeader"],
        [data-testid="stToolbar"],
        [data-testid="stDecoration"] {{
            display: none !important;
            height: 0 !important;
        }}

        .stApp {{
            background-color: var(--bg-base);
            color: var(--text-primary);
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
        }}

        .block-container {{
            max-width: 100% !important;
            padding-left: 32px !important;
            padding-right: 32px !important;
            padding-top: 24px !important;
        }}

        label, .stTextInput label, .stNumberInput label, .stDateInput label {{
            font-family: 'Inter', sans-serif !important;
            font-size: 12px !important;
            font-weight: 500 !important;
            color: var(--text-secondary) !important;
        }}

        .stTextInput input,
        .stNumberInput input,
        .stDateInput input {{
            background-color: var(--bg-input) !important;
            border: 1px solid var(--border-subtle) !important;
            color: var(--text-primary) !important;
            font-family: 'JetBrains Mono', monospace !important;
            font-size: 14px !important;
            border-radius: 6px !important;
        }}

        .stTextInput input {{
            text-transform: uppercase !important;
        }}

        .stTextInput input:focus,
        .stNumberInput input:focus,
        .stDateInput input:focus {{
            border-color: var(--border-active) !important;
            box-shadow: none !important;
        }}

        .st-key-compute_btn {{
            margin-top: 26px !important;
        }}

        .st-key-compute_btn button {{
            background-color: var(--accent-primary) !important;
            color: var(--text-inverse) !important;
            border: none !important;
            border-radius: 6px !important;
            height: 38px !important;
            font-family: 'Inter', sans-serif !important;
            font-weight: 600 !important;
            font-size: 13px !important;
            letter-spacing: 0.04em !important;
            text-transform: uppercase !important;
            transition: background-color 150ms ease-out !important;
        }}

        .st-key-compute_btn button:hover {{
            background-color: var(--accent-primary-hover) !important;
            color: var(--text-inverse) !important;
        }}

        .st-key-theme_toggle_btn {{
            margin-top: 26px !important;
        }}

        .st-key-theme_toggle_btn button {{
            width: 38px !important;
            height: 38px !important;
            padding: 0 !important;
            background-color: transparent !important;
            color: var(--text-secondary) !important;
            border: 1px solid var(--border-subtle) !important;
            border-radius: 6px !important;
            transition: border-color 150ms ease-out, color 150ms ease-out !important;
        }}

        .st-key-theme_toggle_btn button:hover {{
            border-color: var(--border-active) !important;
            color: var(--text-primary) !important;
        }}

        .st-key-ticker_input {{
            width: 300px !important;
            max-width: 100% !important;
        }}

        .st-key-ticker_input_dropdown {{
            position: absolute !important;
            top: 76px !important;
            left: 0 !important;
            z-index: 1000 !important;
            width: 300px !important;
            max-width: 100% !important;
            background-color: var(--bg-elevated) !important;
            border: 1px solid var(--border-active) !important;
            border-radius: 8px !important;
            padding: 0 !important;
            margin-top: 0 !important;
            gap: 0 !important;
            overflow: hidden !important;
            box-shadow: 0 16px 40px rgba(0, 0, 0, 0.45) !important;
        }}

        .st-key-ticker_input_dropdown button {{
            background-color: transparent !important;
            border: none !important;
            border-bottom: 1px solid var(--border-subtle) !important;
            border-radius: 0 !important;
            color: var(--text-primary) !important;
            display: flex !important;
            justify-content: flex-start !important;
            align-items: center !important;
            text-align: left !important;
            padding: 9px 12px !important;
            height: auto !important;
            min-height: 0 !important;
            width: 100% !important;
            font-family: 'Inter', sans-serif !important;
            transition: background-color 120ms ease-out !important;
        }}

        .st-key-ticker_input_dropdown > div:last-child button {{
            border-bottom: none !important;
        }}

        .st-key-ticker_input_dropdown button > div {{
            width: 100% !important;
            display: flex !important;
            justify-content: flex-start !important;
            align-items: center !important;
            gap: 10px !important;
            text-align: left !important;
        }}

        .st-key-ticker_input_dropdown button:hover {{
            background-color: rgba(59, 130, 246, 0.14) !important;
            color: var(--text-primary) !important;
        }}

        .regimizer-hero-empty {{
            position: relative;
            min-height: 62vh;
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            overflow: hidden;
            margin-top: 12px;
        }}

        .regimizer-hero-glow {{
            width: 240px;
            height: 2px;
            background: radial-gradient(circle, rgba(59, 130, 246, 0.85) 0%, rgba(59, 130, 246, 0) 75%);
            box-shadow: 0 0 28px 6px rgba(59, 130, 246, 0.25);
            margin-top: 14px;
        }}

        .regimizer-wordmark {{
            font-family: 'Inter', sans-serif;
            font-size: 26px;
            font-weight: 600;
            letter-spacing: 0.26em;
            color: var(--text-primary);
            margin-top: 14px;
            user-select: none;
        }}

        .regimizer-wordmark span {{
            color: #3B82F6;
            font-style: italic;
        }}

        .regimizer-bottom-wave {{
            position: absolute;
            bottom: 0;
            left: 0;
            width: 100%;
            pointer-events: none;
            opacity: 0.55;
        }}

        .st-key-ticker_input_dropdown button p {{
            font-family: 'Inter', sans-serif !important;
            font-size: 13px !important;
            line-height: 1.4 !important;
            margin: 0 !important;
            text-align: left !important;
            width: 100% !important;
        }}

        .st-key-ticker_input_dropdown button code {{
            font-family: 'JetBrains Mono', monospace !important;
            font-size: 11px !important;
            background-color: var(--bg-surface) !important;
            color: var(--text-secondary) !important;
            border: 1px solid var(--border-subtle) !important;
            padding: 1px 6px !important;
            border-radius: 4px !important;
        }}

        .regimizer-kpi-card {{
            background-color: var(--bg-elevated);
            border: 1px solid var(--border-subtle);
            border-radius: 8px;
            padding: 16px;
            min-height: 92px;
            transition: border-color 150ms ease-out;
        }}

        .regimizer-kpi-card:hover {{
            border-color: var(--border-active);
        }}

        .regimizer-kpi-label {{
            font-family: 'Inter', sans-serif;
            font-size: 11px;
            font-weight: 500;
            text-transform: uppercase;
            letter-spacing: 0.08em;
            color: var(--text-secondary);
            margin-bottom: 6px;
        }}

        .regimizer-kpi-value {{
            font-family: 'JetBrains Mono', monospace;
            font-size: 28px;
            font-weight: 500;
            font-variant-numeric: tabular-nums;
            color: var(--text-primary);
            line-height: 1.15;
        }}

        .regimizer-kpi-sub {{
            font-family: 'JetBrains Mono', monospace;
            font-size: 13px;
            font-weight: 400;
            font-variant-numeric: tabular-nums;
            color: var(--text-secondary);
            margin-top: 6px;
        }}
        </style>
        """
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


def _render_kpi_card(label: str, value: str, sub_value: str) -> None:
    """Render a single DESIGN.md-compliant KPI card."""
    st.html(
        f"""
        <div class="regimizer-kpi-card">
            <div class="regimizer-kpi-label">{html.escape(label)}</div>
            <div class="regimizer-kpi-value">{html.escape(value)}</div>
            <div class="regimizer-kpi-sub">{html.escape(sub_value)}</div>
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

# --- Load Supported Tickers Registry ---
tickers_df: pd.DataFrame | None = None
try:
    tickers_df = load_tickers_registry()
except Exception as exc:
    st.warning(f"Ticker autocomplete unavailable: {exc}", title="Registry Notice")

# --- Top Control Bar ---
col_ticker, col_start, col_end, col_window, col_compute, col_theme = st.columns(
    [1.25, 1.15, 1.15, 0.95, 0.95, 0.35],
    vertical_alignment="top",
)

with col_ticker:
    selected_ticker = ticker_name_input(tickers_df=tickers_df, key="ticker_input")
with col_start:
    selected_start = start_date_input(key="start_date_input")
with col_end:
    selected_end = end_date_input(key="end_date_input")
with col_window:
    selected_window = window_length_input(key="window_input")
with col_compute:
    compute_clicked = st.button(
        "COMPUTE",
        icon=":material/play_arrow:",
        type="primary",
        width="stretch",
        key="compute_btn",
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
    if not live_ticker:
        st.error("Please enter a valid ticker symbol.", title="Invalid Input")
    elif selected_start >= selected_end:
        st.error("Start date must be earlier than end date.", title="Invalid Date Range")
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
    st.html(
        """
        <div class="regimizer-hero-empty">
            <svg width="108" height="48" viewBox="0 0 108 48" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
                <defs>
                    <linearGradient id="regWaveA" x1="0" y1="24" x2="108" y2="24" gradientUnits="userSpaceOnUse">
                        <stop offset="0%" stop-color="#1D4ED8" stop-opacity="0.15"/>
                        <stop offset="50%" stop-color="#38BDF8" stop-opacity="1"/>
                        <stop offset="100%" stop-color="#2563EB" stop-opacity="0.25"/>
                    </linearGradient>
                    <linearGradient id="regWaveB" x1="0" y1="24" x2="108" y2="24" gradientUnits="userSpaceOnUse">
                        <stop offset="0%" stop-color="#3B82F6" stop-opacity="0.1"/>
                        <stop offset="55%" stop-color="#60A5FA" stop-opacity="0.85"/>
                        <stop offset="100%" stop-color="#1E40AF" stop-opacity="0.15"/>
                    </linearGradient>
                </defs>
                <path d="M4 34 C 24 34, 30 8, 52 14 C 72 19, 78 38, 104 16" stroke="url(#regWaveA)" stroke-width="5.5" stroke-linecap="round" fill="none"/>
                <path d="M8 28 C 28 38, 38 14, 58 22 C 76 29, 86 24, 102 12" stroke="url(#regWaveB)" stroke-width="2.5" stroke-linecap="round" fill="none"/>
            </svg>
            <div class="regimizer-wordmark">REGIM<span>IZER</span></div>
            <div class="regimizer-hero-glow"></div>
            <svg class="regimizer-bottom-wave" viewBox="0 0 1440 120" preserveAspectRatio="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
                <defs>
                    <linearGradient id="bottomWaveGrad" x1="0" y1="0" x2="1440" y2="0" gradientUnits="userSpaceOnUse">
                        <stop offset="0%" stop-color="#1E3A8A" stop-opacity="0.1"/>
                        <stop offset="50%" stop-color="#3B82F6" stop-opacity="0.45"/>
                        <stop offset="100%" stop-color="#1E3A8A" stop-opacity="0.1"/>
                    </linearGradient>
                </defs>
                <path d="M0,78 C240,18 480,108 720,66 C960,24 1200,96 1440,54 L1440,120 L0,120 Z" fill="url(#bottomWaveGrad)" fill-opacity="0.14"/>
                <path d="M0,78 C240,18 480,108 720,66 C960,24 1200,96 1440,54" stroke="url(#bottomWaveGrad)" stroke-width="1.5" fill="none"/>
            </svg>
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

    # --- KPI Card Strip (4 cards) ---
    kpi1, kpi2, kpi3, kpi4 = st.columns(4)
    with kpi1:
        _render_kpi_card(
            "Return Percentile",
            f"{latest_ret_perc:.1f}%" if latest_ret_perc is not None else "—",
            f"{q_ticker} · {q_window}d window",
        )
    with kpi2:
        _render_kpi_card(
            f"Rolling Return ({q_window}d)",
            f"{latest_ret_pct:+.2f}%" if latest_ret_pct is not None else "—",
            f"adjClose: ${latest_price:,.2f}" if latest_price is not None else "adjClose: —",
        )
    with kpi3:
        _render_kpi_card(
            "Volatility Percentile",
            f"{latest_vol_perc:.1f}%" if latest_vol_perc is not None else "—",
            f"Ann. Vol: {latest_vol_pct:.2f}%" if latest_vol_pct is not None else "Ann. Vol: —",
        )
    with kpi4:
        _render_kpi_card(
            "Volume Percentile",
            f"{latest_volm_perc:.1f}%" if latest_volm_perc is not None else "—",
            f"Ann. Vol: {latest_volm_ann:,.0f}" if latest_volm_ann is not None else "Ann. Vol: —",
        )

    # --- Price Chart (adjClose) ---
    chart_cfg = {"displayModeBar": False, "scrollZoom": False}
    price_fig = build_price_chart(ohlc_df, q_ticker, theme=active_theme)
    st.plotly_chart(
        price_fig,
        width="stretch",
        theme=None,
        config=chart_cfg,
        alt=f"{q_ticker} adjusted close price line chart from {q_start} to {q_end}",
    )

    # --- Stacked Pure Percentile Charts (0-100, no threshold bands) ---
    ret_fig = build_percentile_chart(
        ret_df,
        ret_perc_col,
        f"Return Percentile ({q_window}d)",
        METRIC_LINE_COLORS["return"],
        theme=active_theme,
    )
    st.plotly_chart(
        ret_fig,
        width="stretch",
        theme=None,
        config=chart_cfg,
        alt=f"{q_ticker} {q_window}-day rolling return percentile chart",
    )

    vol_fig = build_percentile_chart(
        vol_df,
        vol_perc_col,
        f"Volatility Percentile ({q_window}d)",
        METRIC_LINE_COLORS["volatility"],
        theme=active_theme,
    )
    st.plotly_chart(
        vol_fig,
        width="stretch",
        theme=None,
        config=chart_cfg,
        alt=f"{q_ticker} {q_window}-day annualized volatility percentile chart",
    )

    volm_fig = build_percentile_chart(
        volm_df,
        volm_perc_col,
        f"Volume Percentile ({q_window}d)",
        METRIC_LINE_COLORS["volume"],
        theme=active_theme,
    )
    st.plotly_chart(
        volm_fig,
        width="stretch",
        theme=None,
        config=chart_cfg,
        alt=f"{q_ticker} {q_window}-day annualized volume percentile chart",
    )
