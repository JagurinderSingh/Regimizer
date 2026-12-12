"""The main Regimizer screen: command bar, KPI cards, price chart and the percentile overlay."""

from __future__ import annotations

import html

import pandas as pd
import streamlit as st

from core.kpi import price_growth
from core.metrics.base import MetricSpec
from core.metrics.registry import get_metric
from core.pipeline import range_quality_summary
from exports.zip_export import ZIP_MIME, build_analysis_zip, zip_filename
from ui import state
from ui.charts.overlay_chart import OverlaySeries, build_overlay_chart
from ui.charts.price_chart import build_price_chart
from ui.charts.theme import time_range
from ui.components.brand import render_brand_bar, render_sidebar_head
from ui.components.date_input import compute_date_bounds, end_date_input, start_date_input, validate_date_range
from ui.components.kpi_cards import (
    card_head,
    delta_vs,
    dot_sparkline,
    logo_glyph,
    price_stat_chips,
    render_kpi_card,
    render_kpi_placeholder,
    svg_img,
    tail_values,
    value_chip,
)
from ui.components.legend_chips import LegendEntry, legend_chips_html
from ui.components.metric_picker import min_windows, render_metric_picker
from ui.components.ticker_input import lookup_ticker, ticker_name_input
from ui.components.window_input import window_length_input
from ui.data_access import load_metric_frame, load_ohlcv_data, load_tickers_registry
from ui.formatting import format_value
from ui.styles import inject_theme_css, theme_tokens

# The three metrics the ZIP has always contained; they keep their files and names.
ORIGINAL_ZIP_METRICS = {
    "returns": "rolling_return",
    "volatility": "close_to_close_vol",
    "volume": "volume",
}
# Existing icon per metric group (only the icons the app already has).
GROUP_ICONS = {
    "return_distribution": "trend",
    "volatility": "pulse",
    "tail_risk": "pulse",
    "risk_adjusted": "percent",
    "serial_dependence": "trend",
    "volume_liquidity": "bars",
    "market_relative": "percent",
}
CHART_CFG = {"displayModeBar": False, "scrollZoom": False}


def _toggle_theme() -> None:
    """Switch active theme between dark and light."""
    current = st.session_state.get(state.THEME, "dark")
    st.session_state[state.THEME] = "light" if current == "dark" else "dark"


def _close_ticker_dropdown() -> None:
    """Compute was pressed: the ticker suggestion list has done its job, close it."""
    st.session_state["ticker_input_open"] = False


def _latest_valid(series: pd.Series) -> float | None:
    """Return the most recent non-NaN float value from a Series, or None."""
    valid = series.dropna()
    return None if valid.empty else float(valid.iloc[-1])


def _latest_valid_date(frame: pd.DataFrame, column: str) -> pd.Timestamp | None:
    valid = frame.loc[frame[column].notna(), "date"]
    return None if valid.empty else pd.Timestamp(valid.iloc[-1])


def _selected_ids() -> list[str]:
    return list(st.session_state.get(state.SELECTED, []))


def _picker_window() -> int:
    """Window the picker should judge availability by: the computed one, else the input box."""
    active = st.session_state.get(state.ACTIVE_QUERY)
    if active:
        return int(active["window"])
    try:
        return int(st.session_state.get("window_input", 30) or 30)
    except (TypeError, ValueError):
        return 30


def _render_command_bar(tickers_df):
    """Header row: ticker, dates, window, Compute and the theme toggle. Returns the user's inputs."""
    active_theme = st.session_state[state.THEME]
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
                on_click=_close_ticker_dropdown,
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
    return selected_ticker, date_bounds, selected_start, selected_end, selected_window, compute_clicked


def _handle_compute(selected_ticker, date_bounds, selected_start, selected_end, selected_window) -> None:
    """Validate the inputs and store them as the active query."""
    live_ticker = (st.session_state.get("ticker_input") or selected_ticker or "").strip().upper()
    if not live_ticker or date_bounds is None or live_ticker != date_bounds.ticker:
        st.error("Please select a valid ticker from the list first.", title="Invalid Input")
        return
    range_error = validate_date_range(date_bounds, selected_start, selected_end)
    if range_error is not None:
        st.error(range_error[1], title=range_error[0])
        return

    window = int(selected_window)
    previous = st.session_state.get(state.ACTIVE_QUERY)
    window_changed = previous is None or int(previous["window"]) != window
    kept, dropped = state.prune_selection(_selected_ids(), min_windows(), window)
    st.session_state[state.ACTIVE_QUERY] = {
        "ticker": live_ticker,
        "start_date": selected_start.isoformat(),
        "end_date": selected_end.isoformat(),
        "window": window,
    }
    if dropped:
        known = [m for m in dropped if m in min_windows()]
        st.session_state[state.SELECTED] = kept
        if known:
            names = ", ".join(get_metric(m).name for m in known)
            verb = "needs" if len(known) == 1 else "need"
            st.session_state[state.NOTICE] = (
                f"{names} {verb} a longer window than {window} days, so it was switched off."
            )
    if dropped or window_changed:
        st.rerun()  # the left panel already rendered this run with the old window / selection


def _render_empty_state(selected: list[str], theme: str) -> None:
    tokens = theme_tokens(theme)
    chips = "".join(
        f'<span class="rg-chip" style="--chip:{get_metric(m).color}"><span class="rg-dot"></span>{html.escape(get_metric(m).name)}</span>'
        for m in selected
    )
    c1, c2 = tokens["accent_primary"], tokens["accent_secondary"]
    wave = svg_img(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1440 120" preserveAspectRatio="none" width="1440" height="120">'
        '<defs><linearGradient id="g" x1="0" y1="0" x2="1440" y2="0" gradientUnits="userSpaceOnUse">'
        f'<stop offset="0" stop-color="{c1}" stop-opacity="0.05"/>'
        f'<stop offset="0.5" stop-color="{c2}" stop-opacity="0.6"/>'
        f'<stop offset="1" stop-color="{c1}" stop-opacity="0.05"/></linearGradient></defs>'
        '<path d="M0,78 C240,18 480,108 720,66 C960,24 1200,96 1440,54 L1440,120 L0,120 Z" fill="url(#g)" fill-opacity="0.18"/>'
        '<path d="M0,78 C240,18 480,108 720,66 C960,24 1200,96 1440,54" stroke="url(#g)" stroke-width="1.75" fill="none"/></svg>',
        "rg-bottom-wave",
    )
    st.html(
        f"""
        <div class="rg-hero">
            <div class="rg-orb a"></div>
            <div class="rg-orb b"></div>
            <div class="rg-logo" style="width:56px;height:56px;border-radius:17px">{logo_glyph(32)}</div>
            <div class="rg-hero-title">See where today sits in the market’s own history</div>
            <div class="rg-hero-copy">
                Regimizer ranks any ticker’s rolling metrics against their full
                past, so you can tell a quiet tape from a stretched one at a glance.
            </div>
            <div class="rg-hero-chips">{chips}</div>
            <div class="rg-hero-hint">Choose a ticker and date range above, then press Compute.</div>
            {wave}
        </div>
        """
    )


def _kpi_for(spec: MetricSpec, frame: pd.DataFrame, window: int, last_date: pd.Timestamp) -> None:
    """One KPI card that follows one selected metric (latest percentile, raw value, trend)."""
    pct_col, raw_col = spec.percentile_name(window), spec.raw_name(window)
    latest_pct = _latest_valid(frame[pct_col])
    latest_raw = _latest_valid(frame[raw_col])
    as_of = _latest_valid_date(frame, pct_col)
    sub = f"Raw: {format_value(latest_raw, spec.value_format)}"
    if as_of is not None and as_of < last_date:
        sub += f" · as of {as_of.date().isoformat()}"  # the metric is blank on the latest dates
    render_kpi_card(
        f"{spec.name} percentile",
        f"{latest_pct:.1f}%" if latest_pct is not None else "—",
        sub,
        icon=GROUP_ICONS.get(spec.group, "percent"),
        accent=spec.color,
        delta=delta_vs(frame[pct_col]),
        spark_svg=dot_sparkline(tail_values(frame[pct_col]), spec.color, 0, 100),
    )


def _build_zip_bytes(q: dict, ohlc_df: pd.DataFrame, selected: list[str]) -> bytes:
    """The ZIP: the three original files, plus one file per selected metric beyond those three."""
    args = (q["ticker"], q["start_date"], q["end_date"], q["window"])
    frames = {key: load_metric_frame(*args, metric_id) for key, metric_id in ORIGINAL_ZIP_METRICS.items()}
    original_ids = set(ORIGINAL_ZIP_METRICS.values())
    extra = {m: load_metric_frame(*args, m) for m in selected if m not in original_ids}
    return build_analysis_zip(
        ticker=q["ticker"],
        window=q["window"],
        ohlcv=ohlc_df,
        returns=frames["returns"],
        volatility=frames["volatility"],
        volume=frames["volume"],
        extra_metrics=extra,
    )


def _render_results(q: dict, theme: str) -> None:
    q_ticker, q_start, q_end, q_window = q["ticker"], q["start_date"], q["end_date"], q["window"]
    selected = _selected_ids()

    try:
        with st.spinner(f"Fetching EOD data and computing {q_window}d metrics for {q_ticker}..."):
            ohlc_df = load_ohlcv_data(q_ticker, q_start, q_end)
            loaded = [
                (get_metric(m), load_metric_frame(q_ticker, q_start, q_end, q_window, m)) for m in selected
            ]
            # One shared timeline for every chart (the fetched range, incl. the rolling warm-up).
            chart_x_range = time_range(ohlc_df["date"])
    except Exception as exc:
        st.error(str(exc), title="Computation Error")
        st.stop()

    latest_price = _latest_valid(ohlc_df["adjClose"])
    price_stats = price_growth(ohlc_df)  # price-chart header only: CAGR / Total Return + first -> last price
    last_date = pd.Timestamp(ohlc_df["date"].max())

    # --- Page head: title block (left) + "Download ZIP" (far right) ---
    with st.container(key="pagehead_row"):
        head_col, download_col = st.columns([1, 1], vertical_alignment="bottom", gap="medium")
        with head_col:
            st.html(
                f"""
                <div class="rg-pagehead">
                    <div class="rg-pagehead-main">
                        <div class="rg-title">{html.escape(q_ticker)}</div>
                        {value_chip(f"{q_window}-day window", "var(--accent-primary)")}
                    </div>
                    <div class="rg-subtitle">Rolling percentile analysis · {html.escape(q_start)} → {html.escape(q_end)}</div>
                </div>
                """
            )
        with download_col:
            st.download_button(
                "Download ZIP",
                # The selection is captured now: the file is built later, outside this script run.
                data=lambda chosen=tuple(selected): _build_zip_bytes(q, ohlc_df, list(chosen)),
                file_name=zip_filename(q_ticker, q_window, q_start, q_end),
                mime=ZIP_MIME,
                icon=":material/download:",
                key="download_zip_btn",
                on_click="ignore",
                width="content",
            )

    # --- Data-quality notice: only when flagged rows could affect a selected metric ---
    if any(spec.uses_ohlc_range for spec, _ in loaded):
        note = range_quality_summary(ohlc_df).message()
        if note:
            st.warning(note, title="Data quality notice")

    # --- KPI cards: one per selected metric, three slots ---
    kpi_cols = st.columns(state.MAX_SELECTED, gap="medium")
    for slot, col in enumerate(kpi_cols):
        with col:
            if slot < len(loaded):
                _kpi_for(*loaded[slot], q_window, last_date)
            else:
                render_kpi_placeholder()

    # --- Price chart (adjClose) ---
    with st.container(key="card_price"):
        st.html(
            card_head(
                f"{q_ticker} adjusted close",
                "Dividend- and split-adjusted daily price",
                price_stat_chips(price_stats) if latest_price is not None else "",
            )
        )
        st.plotly_chart(
            build_price_chart(ohlc_df, q_ticker, theme=theme, x_range=chart_x_range),
            width="stretch",
            theme=None,
            config=CHART_CFG,
            alt=f"{q_ticker} adjusted close price line chart from {q_start} to {q_end}",
        )

    # --- Percentile overlay: every selected metric on one 0-100 band ---
    with st.container(key="card_overlay"):
        entries, series = [], []
        for spec, frame in loaded:
            pct_col, raw_col = spec.percentile_name(q_window), spec.raw_name(q_window)
            entries.append(LegendEntry(spec.name, spec.color, _latest_valid(frame[pct_col])))
            series.append(
                OverlaySeries(spec.id, spec.name, spec.color, frame["date"], frame[pct_col], frame[raw_col], spec.value_format)
            )
        st.html(
            card_head(
                f"Percentile overlay ({q_window}d)",
                "Each metric ranked against its own past, using only data available at each date",
                legend_chips_html(entries),
            )
        )
        if series:
            st.plotly_chart(
                build_overlay_chart(series, theme=theme, x_range=chart_x_range),
                width="stretch",
                theme=None,
                config=CHART_CFG,
                alt=f"{q_ticker} {q_window}-day percentile overlay: " + ", ".join(s.name for s in series),
            )
        else:
            st.html('<div class="rg-overlay-empty">Switch on up to 3 metrics in the left panel to compare them here.</div>')


def run() -> None:
    """Render the whole screen (called by app.py on every Streamlit rerun)."""
    st.session_state.setdefault(state.THEME, "dark")
    st.session_state.setdefault(state.SELECTED, list(state.DEFAULT_METRICS))
    theme: str = st.session_state[state.THEME]
    inject_theme_css(theme)

    with st.sidebar:
        render_sidebar_head(theme)
        render_metric_picker(_picker_window())

    render_brand_bar(theme)

    tickers_df: pd.DataFrame | None = None
    try:
        tickers_df = load_tickers_registry()
    except Exception as exc:
        st.warning(f"Ticker autocomplete unavailable: {exc}", title="Registry Notice")

    selected_ticker, date_bounds, start, end, window, compute_clicked = _render_command_bar(tickers_df)
    if compute_clicked:
        _handle_compute(selected_ticker, date_bounds, start, end, window)

    notice = st.session_state.pop(state.NOTICE, None)
    if notice:
        st.warning(notice, title="Metrics adjusted")

    active_query = st.session_state.get(state.ACTIVE_QUERY)
    if not active_query:
        _render_empty_state(_selected_ids(), theme)
    else:
        _render_results(active_query, theme)
