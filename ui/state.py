"""Session-state keys and the pure rules for the metric selection and the benchmark.

The rules live here (no Streamlit calls) so they can be tested on their own:
at most MAX_SELECTED metrics, in the order the user picked them, never twice; exactly one benchmark
at a time (or none); market-relative metrics need a benchmark.
"""

from __future__ import annotations

import datetime as dt
from typing import Iterable, Sequence

MAX_SELECTED = 3
DEFAULT_METRICS: tuple[str, ...] = ("rolling_return", "close_to_close_vol", "volume")

# --- session_state keys -----------------------------------------------------------------
THEME = "theme"
ACTIVE_QUERY = "active_query"
SELECTED = "selected_metrics"
SEARCH = "metric_search"
NOTICE = "selection_notice"
EXPANDED_GROUPS = "expanded_groups"
TOGGLE_PREFIX = "mt_"
BENCHMARK = "benchmark"
BENCHMARK_TOGGLE_PREFIX = "bm_"

# The benchmarks a market-relative metric can be measured against: symbol -> (ETF name, index it tracks).
BENCHMARKS: dict[str, tuple[str, str]] = {
    "SPY": ("SPDR S&P 500 ETF Trust", "S&P 500 Index"),
    "QQQ": ("Invesco QQQ Trust", "Nasdaq-100 Index"),
    "IWM": ("iShares Russell 2000 ETF", "Russell 2000 Index"),
    "DIA": ("SPDR Dow Jones Industrial Average ETF Trust", "Dow Jones Industrial Average"),
    "MDY": ("SPDR S&P MidCap 400 ETF Trust", "S&P MidCap 400 Index"),
}

TRADING_DAYS_PER_CALENDAR_DAY = 252 / 365


def toggle_key(metric_id: str) -> str:
    return f"{TOGGLE_PREFIX}{metric_id}"


def benchmark_toggle_key(symbol: str) -> str:
    return f"{BENCHMARK_TOGGLE_PREFIX}{symbol}"


# --- metric selection ---------------------------------------------------------------------
def apply_toggle(selected: Sequence[str], metric_id: str, on: bool) -> list[str]:
    """New selection after the user flips one metric. Turning on is ignored at the cap."""
    current = list(dict.fromkeys(selected))
    if on:
        if metric_id not in current and len(current) < MAX_SELECTED:
            current.append(metric_id)
        return current
    return [m for m in current if m != metric_id]


def at_cap(selected: Sequence[str]) -> bool:
    return len(set(selected)) >= MAX_SELECTED


def prune_selection(
    selected: Iterable[str],
    known_ids: Iterable[str],
) -> tuple[list[str], list[str], list[str]]:
    """Clean a selection. Returns (kept, unknown, over_cap).

    A metric that no longer exists is dropped as `unknown`; more than MAX_SELECTED are cut as `over_cap`.
    A window that is too short for a metric is NOT a reason to drop it: the metric stays on and its
    card explains why it is blank.
    """
    known = set(known_ids)
    kept: list[str] = []
    unknown: list[str] = []
    for metric_id in dict.fromkeys(selected):
        (kept if metric_id in known else unknown).append(metric_id)
    return kept[:MAX_SELECTED], unknown, kept[MAX_SELECTED:]


# --- benchmark ---------------------------------------------------------------------------
def choose_benchmark(current: str | None, symbol: str, on: bool) -> str | None:
    """The benchmark after the user ticks or unticks `symbol`: one at a time, the newest tick wins.

    The result is always one of BENCHMARKS or None, whatever was stored before.
    """
    current = current if current in BENCHMARKS else None
    if symbol not in BENCHMARKS:
        return current
    if on:
        return symbol
    return None if current == symbol else current


def is_blocked_benchmark(symbol: str, ticker: str | None) -> bool:
    """A ticker cannot be its own benchmark."""
    return bool(ticker) and symbol.upper() == str(ticker).strip().upper()


def drop_benchmark_metrics(selected: Sequence[str], benchmark_metric_ids: Iterable[str]) -> tuple[list[str], list[str]]:
    """Split a selection into (kept, removed), removing the market-relative metrics."""
    needs = set(benchmark_metric_ids)
    current = list(dict.fromkeys(selected))
    return [m for m in current if m not in needs], [m for m in current if m in needs]


def benchmark_help(symbol: str, *, blocked: bool = False) -> str:
    etf, index = BENCHMARKS[symbol]
    text = f"{etf}  \nTracks the {index}."
    if blocked:
        text += "  \nThis is the ticker being analysed, so it cannot be its own benchmark."
    return text


def estimate_trading_days(start: dt.date | None, end: dt.date | None) -> int | None:
    """Trading days in [start, end], estimated from the calendar (about 252 per 365 days). None if unknown."""
    if start is None or end is None:
        return None
    return max(1, round(((end - start).days + 1) * TRADING_DAYS_PER_CALENDAR_DAY))
