"""The main Regimizer screen: command bar, KPI cards, price chart and the percentile overlay."""

from __future__ import annotations

import html

import pandas as pd
import streamlit as st

from core.kpi import price_growth
from core.metrics.base import MetricSpec
from core.metrics.registry import get_metric, list_metrics
from core.pipeline import MetricResult, blank_result
from exports.zip_export import ZIP_MIME, build_analysis_zip, zip_filename
from ui import state
from ui.palette import sync_colors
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
from ui.components.legend_chips import LegendEntry, latest_raw_label, legend_chips_html
from ui.components.metric_picker import benchmark_metric_ids, render_metric_picker
from ui.components.ticker_input import lookup_ticker, ticker_name_input
from ui.components.window_input import window_length_input
from ui.data_access import load_metric_result, load_ohlcv_data, load_tickers_registry
from ui.formatting import format_value
from ui.labels import display_name, kpi_label, kpi_sub
from ui.styles import inject_theme_css, theme_tokens

# The three metrics with dedicated ZIP file names; each is written only when it is selected.
ORIGINAL_ZIP_METRICS = {
    "returns": "rolling_return",
    "volatility": "close_to_close_vol",
    "volume": "volume",
}
# Icon per metric group (see ICONS in ui/components/kpi_cards.py).
GROUP_ICONS = {
    "return_distribution": "trend",
    "volatility": "pulse",
    "tail_risk": "pulse",
    "risk_adjusted": "percent",
    "serial_dependence": "trend",
    "volume_liquidity": "bars",
    "trend_momentum": "gauge",
    "range_structure": "candles",
    "money_flow": "flow",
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


def _picker_ticker() -> str | None:
    """Ticker the picker judges benchmarks by: the computed one, else what is typed in the box."""
    active = st.session_state.get(state.ACTIVE_QUERY)
    if active:
        return active["ticker"]
    typed = st.session_state.get("ticker_input")
    return str(typed).strip().upper() if typed else None


def _sanitize_benchmark_state() -> None:
    """Make sure the stored benchmark is one of the five offered (a leftover symbol is cleared).

    Runs before the left panel is drawn, so a stale choice can never be shown ticked or used for a metric.
    """
    stored = st.session_state.get(state.BENCHMARK)
    query = st.session_state.get(state.ACTIVE_QUERY)
    query_benchmark = query.get("benchmark") if query else None
    benchmark, new_query_benchmark, kept, removed = state.sanitize_benchmarks(
        stored, query_benchmark, _selected_ids(), benchmark_metric_ids()
    )
    if benchmark != stored:
        st.session_state[state.BENCHMARK] = benchmark
    if query and new_query_benchmark != query_benchmark:
        st.session_state[state.ACTIVE_QUERY] = {**query, "benchmark": new_query_benchmark}
    if removed:
        st.session_state[state.SELECTED] = kept
        names = ", ".join(get_metric(m).name for m in removed)
        st.session_state[state.NOTICE] = (
            f"The saved benchmark is no longer available, so {names} {_plural(removed, 'was', 'were')} switched off. "
            "Choose a benchmark to use them again."
        )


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
            selected_window = window_length_input(selected_start, selected_end, key="window_input")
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


def _plural(items: list, singular: str, plural: str) -> str:
    return singular if len(items) == 1 else plural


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
    benchmark = state.normalize_benchmark(st.session_state.get(state.BENCHMARK))
    selection = _selected_ids()
    notices: list[str] = []

    if benchmark and state.is_blocked_benchmark(benchmark, live_ticker):
        # A ticker cannot be its own benchmark: untick it, and the metrics that needed it go off.
        st.session_state[state.BENCHMARK] = None
        selection, removed = state.drop_benchmark_metrics(selection, benchmark_metric_ids())
        text = f"{benchmark} is the ticker being analysed, so it cannot be its own benchmark and was unticked"
        if removed:
            names = ", ".join(get_metric(m).name for m in removed)
            text += f"; {names} {_plural(removed, 'was', 'were')} switched off"
        notices.append(text + ".")
        benchmark = None

    kept, unknown, over_cap = state.prune_selection(selection, [s.id for s in list_metrics()])
    if unknown:
        notices.append(
            f"{', '.join(unknown)} {_plural(unknown, 'is', 'are')} no longer available, so "
            f"{_plural(unknown, 'it was', 'they were')} switched off."
        )
    if over_cap:
        names = ", ".join(get_metric(m).name for m in over_cap)
        notices.append(f"Only {state.MAX_SELECTED} metrics can be on at once, so {names} {_plural(over_cap, 'was', 'were')} switched off.")

    st.session_state[state.ACTIVE_QUERY] = {
        "ticker": live_ticker,
        "start_date": selected_start.isoformat(),
        "end_date": selected_end.isoformat(),
        "window": window,
        "benchmark": benchmark,
    }
    selection_changed = kept != _selected_ids()
    if selection_changed:
        st.session_state[state.SELECTED] = kept
    if notices:
        st.session_state[state.NOTICE] = " ".join(notices)
    sidebar_stale = (
        previous is None or previous["ticker"] != live_ticker or previous.get("benchmark") != benchmark
    )
    if selection_changed or notices or sidebar_stale:
        st.rerun()  # the left panel already rendered this run with the old ticker / selection


def _render_empty_state(selected: list[str], theme: str) -> None:
    tokens = theme_tokens(theme)
    colors = sync_colors(st.session_state, selected)
    chips = "".join(
        f'<span class="rg-chip" style="--chip:{colors[m]}"><span class="rg-dot"></span>{html.escape(get_metric(m).name)}</span>'
        for m in selected
        if m in colors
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


def _short(exc: Exception) -> str:
    text = " ".join(str(exc).split())
    return text if len(text) <= 70 else text[:67] + "..."


def _result_for(q: dict, ohlc_df: pd.DataFrame, metric_id: str) -> MetricResult:
    """One metric's result. A metric that fails (or whose benchmark cannot be loaded) becomes a blank
    card with the reason, so the rest of the screen still renders.

    Only a market-relative metric is given the benchmark: every other metric ignores it, so switching
    the benchmark recomputes (and refetches) just the metrics that actually depend on it.
    """
    needs_benchmark = get_metric(metric_id).needs_benchmark
    benchmark = (state.normalize_benchmark(q.get("benchmark")) or "") if needs_benchmark else ""
    try:
        return load_metric_result(q["ticker"], q["start_date"], q["end_date"], q["window"], metric_id, benchmark)
    except Exception as exc:
        if needs_benchmark and benchmark:
            reason = f"Could not load {benchmark} data: {_short(exc)}"
        else:
            reason = f"Could not compute this metric: {_short(exc)}"
        return blank_result(ohlc_df, metric_id, q["window"], reason, benchmark or None)


def _kpi_for(
    spec: MetricSpec, result: MetricResult, window: int, last_date: pd.Timestamp, benchmark: str | None, color: str
) -> None:
    """One KPI card that follows one selected metric (latest percentile, raw value, trend).

    A blank metric keeps its card: the value is "—" and the line under it says why.
    """
    frame = result.frame
    pct_col, raw_col = spec.percentile_name(window), spec.raw_name(window)
    latest_pct = _latest_valid(frame[pct_col])
    latest_raw = _latest_valid(frame[raw_col])
    as_of = _latest_valid_date(frame, pct_col)
    sub, sub_title = kpi_sub(result, format_value(latest_raw, spec.value_format), as_of=as_of, last_date=last_date)
    render_kpi_card(
        kpi_label(spec, benchmark),
        f"{latest_pct:.1f}%" if latest_pct is not None else "—",
        sub,
        icon=GROUP_ICONS.get(spec.group, "percent"),
        accent=color,
        delta=delta_vs(frame[pct_col]),
        spark_svg=dot_sparkline(tail_values(frame[pct_col]), color, 0, 100),
        sub_title=sub_title,
    )


def _build_zip_bytes(q: dict, ohlc_df: pd.DataFrame, selected: list[str]) -> bytes:
    """The ZIP: the raw prices plus one file per selected metric, and nothing for metrics that are not selected.

    The three original metrics (rolling return, volatility, volume) keep their file names but are only
    included when selected. A blank metric still gets its file (all values empty). When a market-relative
    metric is selected the benchmark's own OHLCV is included too.
    """
    benchmark = state.normalize_benchmark(q.get("benchmark")) or ""
    chosen = list(dict.fromkeys(selected))  # selection order, no duplicates
    original_frames = {
        key: _result_for(q, ohlc_df, metric_id).frame
        for key, metric_id in ORIGINAL_ZIP_METRICS.items()
        if metric_id in chosen
    }
    original_ids = set(ORIGINAL_ZIP_METRICS.values())
    extra_ids = [m for m in chosen if m not in original_ids]
    extra = {m: _result_for(q, ohlc_df, m).frame for m in extra_ids}
    against_benchmark = [m for m in extra_ids if get_metric(m).needs_benchmark] if benchmark else []
    benchmark_ohlcv = None
    if against_benchmark:
        try:
            benchmark_ohlcv = load_ohlcv_data(benchmark, q["start_date"], q["end_date"])
        except Exception:
            benchmark_ohlcv = None  # the metric files are still written (blank), just without the prices
    return build_analysis_zip(
        ticker=q["ticker"],
        window=q["window"],
        ohlcv=ohlc_df,
        returns=original_frames.get("returns"),
        volatility=original_frames.get("volatility"),
        volume=original_frames.get("volume"),
        extra_metrics=extra,
        benchmark=benchmark or None,
        benchmark_metrics=against_benchmark,
        benchmark_ohlcv=benchmark_ohlcv,
    )


def _render_results(q: dict, theme: str) -> None:
    q_ticker, q_start, q_end, q_window = q["ticker"], q["start_date"], q["end_date"], q["window"]
    q_benchmark = state.normalize_benchmark(q.get("benchmark"))
    selected = _selected_ids()[: state.MAX_SELECTED]  # one colour slot per metric, so never more than the cap
    colors = sync_colors(st.session_state, selected)  # slot colours, by the order the metrics were switched on

    try:
        with st.spinner(f"Fetching EOD data and computing {q_window}d metrics for {q_ticker}..."):
            ohlc_df = load_ohlcv_data(q_ticker, q_start, q_end)
            # One shared timeline for every chart (the fetched range, incl. the rolling warm-up).
            chart_x_range = time_range(ohlc_df["date"])
            loaded = [(get_metric(m), _result_for(q, ohlc_df, m)) for m in selected]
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

    # --- KPI cards: one per selected metric, three slots ---
    kpi_cols = st.columns(state.MAX_SELECTED, gap="medium")
    for slot, col in enumerate(kpi_cols):
        with col:
            if slot < len(loaded):
                spec, result = loaded[slot]
                _kpi_for(spec, result, q_window, last_date, q_benchmark, colors[spec.id])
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
        for spec, result in loaded:
            frame = result.frame
            pct_col, raw_col = spec.percentile_name(q_window), spec.raw_name(q_window)
            name = display_name(spec, q_benchmark)
            entries.append(
                LegendEntry(
                    name,
                    colors[spec.id],
                    _latest_valid(frame[pct_col]),
                    latest_raw_label(frame, pct_col, raw_col, spec.value_format),
                )
            )
            series.append(
                OverlaySeries(spec.id, name, colors[spec.id], frame["date"], frame[pct_col], frame[raw_col], spec.value_format)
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
    _sanitize_benchmark_state()
    sync_colors(st.session_state, _selected_ids())
    theme: str = st.session_state[state.THEME]
    inject_theme_css(theme)

    with st.sidebar:
        render_sidebar_head(theme)
        render_metric_picker(_picker_ticker())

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
