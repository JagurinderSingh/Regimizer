"""Left-panel metric picker. Reads the registry, so adding a metric never needs a UI change.

Rules: at most MAX_SELECTED metrics (hard cap); market-relative metrics stay greyed out until a
benchmark is ticked (one benchmark at a time); a window that is too short for a metric never switches
it off, its card explains why it is blank; search matches name, id and aliases.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping, Sequence

import streamlit as st

from core.metrics.base import GROUPS, MetricSpec
from core.metrics.registry import list_metrics
from ui import state
from ui.palette import sync_colors

GROUP_LABELS = {
    "return_distribution": "Return distribution",
    "volatility": "Volatility",
    "tail_risk": "Tail risk & drawdown",
    "risk_adjusted": "Risk-adjusted",
    "serial_dependence": "Serial dependence",
    "volume_liquidity": "Volume & liquidity",
    "trend_momentum": "Trend & momentum",
    "range_structure": "Range & candle structure",
    "money_flow": "Money flow",
    "market_relative": "Market-relative",
}
BENCHMARK_GROUP = "market_relative"
NEEDS_BENCHMARK_REASON = "Choose a benchmark first."
# Metrics the catalog marks as coarse (many ties or blanks, so their percentile moves in steps).
COARSE_METRICS = frozenset({"jump_share", "hit_rate", "drawdown_duration", "runs_test_z", "roll_spread"})


@dataclass(frozen=True)
class Availability:
    enabled: bool
    reason: str | None = None


def search_specs(query: str, specs: Sequence[MetricSpec]) -> list[MetricSpec]:
    """Specs matching every word of `query` in name, id or aliases (case-insensitive).

    An empty or blank query returns everything, in the given order.
    """
    words = (query or "").lower().replace("_", " ").split()
    if not words:
        return list(specs)
    out = []
    for spec in specs:
        haystack = " ".join((spec.name, spec.id.replace("_", " "), *spec.aliases)).lower()
        if all(w in haystack for w in words):
            out.append(spec)
    return out


def availability(spec: MetricSpec, selected: Sequence[str], benchmark: str | None = None) -> Availability:
    """Can this metric be switched ON right now? (A metric that is already on can always go off.)"""
    if spec.id in selected:
        return Availability(True)
    if spec.needs_benchmark and not benchmark:
        return Availability(False, NEEDS_BENCHMARK_REASON)
    if state.at_cap(selected):
        return Availability(False, f"Up to {state.MAX_SELECTED} metrics at a time. Turn one off first.")
    return Availability(True)


def grouped_specs() -> dict[str, list[MetricSpec]]:
    """{group: specs} in catalog order, groups without metrics left out."""
    by_group: dict[str, list[MetricSpec]] = {g: [] for g in GROUPS}
    for spec in list_metrics():
        by_group[spec.group].append(spec)
    return {g: items for g, items in by_group.items() if items}


def benchmark_metric_ids() -> list[str]:
    return [s.id for s in list_metrics() if s.needs_benchmark]


def _join_names(ids: Sequence[str]) -> str:
    from core.metrics.registry import get_metric

    return ", ".join(get_metric(m).name for m in ids)


def _on_toggle(metric_id: str) -> None:
    on = bool(st.session_state.get(state.toggle_key(metric_id), False))
    st.session_state[state.SELECTED] = state.apply_toggle(st.session_state.get(state.SELECTED, []), metric_id, on)
    st.session_state.pop(state.NOTICE, None)


def _on_chip_remove(metric_id: str) -> None:
    """The x on a chip: switch that metric off (same rule as its toggle)."""
    st.session_state[state.SELECTED] = state.apply_toggle(st.session_state.get(state.SELECTED, []), metric_id, False)
    st.session_state.pop(state.NOTICE, None)


def _on_benchmark_toggle(symbol: str) -> None:
    """Tick = this benchmark and no other. Untick = no benchmark, and the market-relative metrics go off.

    With results already on screen the active query follows at once (no Compute needed), so the
    numbers update to the new benchmark on the next run.
    """
    on = bool(st.session_state.get(state.benchmark_toggle_key(symbol), False))
    new = state.choose_benchmark(st.session_state.get(state.BENCHMARK), symbol, on)  # always one of the five, or None
    st.session_state[state.BENCHMARK] = new
    st.session_state.pop(state.NOTICE, None)
    if new is None:
        kept, removed = state.drop_benchmark_metrics(st.session_state.get(state.SELECTED, []), benchmark_metric_ids())
        if removed:
            st.session_state[state.SELECTED] = kept
            verb = "needs" if len(removed) == 1 else "need"
            st.session_state[state.NOTICE] = (
                f"{_join_names(removed)} {verb} a benchmark, so {'it was' if len(removed) == 1 else 'they were'} "
                "switched off. Choose a benchmark to use them again."
            )
    query = st.session_state.get(state.ACTIVE_QUERY)
    if query is not None and query.get("benchmark") != new:
        st.session_state[state.ACTIVE_QUERY] = {**query, "benchmark": new}


def _dot_css(colors: Mapping[str, str]) -> str:
    """Colour variable for the dots of the switched-on metrics only (the only per-metric style).

    A metric that is off has no colour yet: its dot stays neutral until it is switched on and
    takes the next free slot colour.
    """
    rules = "".join(
        f".st-key-{state.toggle_key(m)},.st-key-{state.chip_key(m)}{{--dot:{c};}}" for m, c in colors.items()
    )
    return f"<style>{rules}</style>"


def _counter_html(selected: Sequence[str]) -> str:
    n = len(selected)
    hint = "Limit reached" if n >= state.MAX_SELECTED else f"Up to {state.MAX_SELECTED}"
    return (
        f'<div class="rg-picker-count"><span><b>{n}</b> of {state.MAX_SELECTED} selected</span>'
        f"<span>{hint}</span></div>"
    )


def _render_selected_chips(selected: Sequence[str]) -> None:
    """One chip per switched-on metric, in the order picked; the x switches it off.

    Drawn from the live selection on every run, so it follows each toggle, each x and each metric
    that is switched off because the benchmark was removed.
    """
    if not selected:
        return
    from core.metrics.registry import get_metric

    with st.container(key="selected_chips"):
        for metric_id in selected:
            spec = get_metric(metric_id)
            st.button(
                spec.name,
                key=state.chip_key(metric_id),
                icon=":material/close:",
                help=f"Switch off {spec.name}",
                on_click=_on_chip_remove,
                args=(metric_id,),
            )


def _toggle_help(spec: MetricSpec, avail: Availability) -> str:
    parts = [spec.description]
    if spec.id in COARSE_METRICS:
        parts.append("Coarse: many ties or blanks, so its percentile moves in steps.")
    if spec.fixed_label:
        parts.append(f"Fixed parameters ({spec.fixed_label}): the numbers do not change with the window.")
    if avail.reason:
        parts.append(avail.reason)
    return "  \n".join(parts)


def _render_benchmark_block(ticker: str | None) -> None:
    """One checkbox per benchmark (exactly the five in state.BENCHMARKS), two per row; ticking one clears
    the others. Shown above the market-relative metrics."""
    current = state.normalize_benchmark(st.session_state.get(state.BENCHMARK))
    st.html('<div class="rg-picker-note rg-bm-head">Benchmark (choose one)</div>')
    with st.container(key="benchmark_grid"):
        for symbol in state.BENCHMARKS:
            blocked = state.is_blocked_benchmark(symbol, ticker)
            key = state.benchmark_toggle_key(symbol)
            st.session_state[key] = symbol == current and not blocked  # the stored choice is the source of truth
            st.checkbox(
                symbol,
                key=key,
                disabled=blocked,
                help=state.benchmark_help(symbol, blocked=blocked),
                on_change=_on_benchmark_toggle,
                args=(symbol,),
            )


def render_metric_picker(ticker: str | None = None) -> None:
    """Render the search box and the grouped toggles (call inside ``with st.sidebar``).

    `ticker` is the ticker being analysed; it cannot be its own benchmark.
    """
    selected: list[str] = list(st.session_state.get(state.SELECTED, []))
    benchmark: str | None = state.normalize_benchmark(st.session_state.get(state.BENCHMARK))
    all_groups = grouped_specs()
    st.html(_dot_css(sync_colors(st.session_state, selected)))

    query = st.text_input(
        "Search metrics",
        key=state.SEARCH,
        type="search",
        live="300ms",
        placeholder="Search metrics...",
        label_visibility="collapsed",
    )
    st.html(_counter_html(selected))
    _render_selected_chips(selected)

    searching = bool((query or "").strip())
    initially_open = st.session_state.setdefault(state.EXPANDED_GROUPS, _initial_open_groups(selected))
    shown_any = False
    for group, specs in all_groups.items():
        matches = search_specs(query, specs)
        if not matches:
            continue
        shown_any = True
        with st.expander(GROUP_LABELS[group], expanded=searching or group in initially_open):
            if group == BENCHMARK_GROUP:
                _render_benchmark_block(ticker)
            for spec in matches:
                avail = availability(spec, selected, benchmark)
                key = state.toggle_key(spec.id)
                st.session_state[key] = spec.id in selected  # the selection list is the source of truth
                st.toggle(
                    spec.name,
                    key=key,
                    disabled=not avail.enabled,
                    help=_toggle_help(spec, avail),
                    on_change=_on_toggle,
                    args=(spec.id,),
                )
    if not shown_any:
        st.html('<div class="rg-picker-note">No metric matches your search.</div>')


def _initial_open_groups(selected: Sequence[str]) -> set[str]:
    """Groups open when the panel first loads: the ones holding the starting selection."""
    registry = {s.id: s.group for s in list_metrics()}
    opened = {registry[m] for m in selected if m in registry}
    return opened or {next(iter(grouped_specs()))}
