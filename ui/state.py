"""Session-state keys and the pure rules for the metric selection and the benchmark.

The rules live here (no Streamlit calls) so they can be tested on their own:
at most MAX_SELECTED metrics, in the order the user picked them, never twice; exactly one benchmark
at a time (or none); market-relative metrics need a benchmark.
"""

from __future__ import annotations

import datetime as dt
from typing import Iterable, Sequence

from core.config import BENCHMARK_SYMBOLS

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
CHIP_PREFIX = "chip_"

# The benchmarks a market-relative metric can be measured against: symbol -> (ETF name, index it tracks).
# Exactly five, in picker order (two per row: XLG OEF / SPY IJH / IJR). core.config.BENCHMARK_SYMBOLS
# is the single list of allowed symbols; the check below keeps the two from drifting apart.
BENCHMARKS: dict[str, tuple[str, str]] = {
    "XLG": ("Invesco S&P 500 Top 50 ETF", "S&P 500 Top 50 Index"),
    "OEF": ("iShares S&P 100 ETF", "S&P 100 Index"),
    "SPY": ("SPDR S&P 500 ETF Trust", "S&P 500 Index"),
    "IJH": ("iShares Core S&P Mid-Cap ETF", "S&P MidCap 400 Index"),
    "IJR": ("iShares Core S&P Small-Cap ETF", "S&P SmallCap 600 Index"),
}
assert tuple(BENCHMARKS) == BENCHMARK_SYMBOLS, "state.BENCHMARKS and core.config.BENCHMARK_SYMBOLS must match"

TRADING_DAYS_PER_CALENDAR_DAY = 252 / 365


def toggle_key(metric_id: str) -> str:
    return f"{TOGGLE_PREFIX}{metric_id}"


def benchmark_toggle_key(symbol: str) -> str:
    return f"{BENCHMARK_TOGGLE_PREFIX}{symbol}"


def chip_key(metric_id: str) -> str:
    return f"{CHIP_PREFIX}{metric_id}"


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
def normalize_benchmark(value: object) -> str | None:
    """`value` as one of the allowed benchmark symbols (trimmed, upper-case), else None.

    Anything else, such as a symbol left over from an older version, means "no benchmark".
    """
    if not isinstance(value, str):
        return None
    symbol = value.strip().upper()
    return symbol if symbol in BENCHMARKS else None


def choose_benchmark(current: str | None, symbol: str, on: bool) -> str | None:
    """The benchmark after the user ticks or unticks `symbol`: one at a time, the newest tick wins.

    The result is always one of BENCHMARKS or None, whatever was stored before.
    """
    current = normalize_benchmark(current)
    symbol = normalize_benchmark(symbol)
    if symbol is None:
        return current
    if on:
        return symbol
    return None if current == symbol else current


def sanitize_benchmarks(
    benchmark: object,
    query_benchmark: object,
    selected: Sequence[str],
    benchmark_metric_ids: Iterable[str],
) -> tuple[str | None, str | None, list[str], list[str]]:
    """Clean what is stored about the benchmark. Returns (benchmark, query_benchmark, selected, removed).

    A stored benchmark that is not one of BENCHMARKS (left over from an older version, say) is cleared, and
    the market-relative metrics, which cannot run without a benchmark, are switched off (`removed`).
    A computed query that points at a symbol that is not allowed falls back to the ticked benchmark.
    """
    clean = normalize_benchmark(benchmark)
    current = list(dict.fromkeys(selected))
    removed: list[str] = []
    if benchmark is not None and clean is None:
        current, removed = drop_benchmark_metrics(current, benchmark_metric_ids)
        return None, None, current, removed
    query_clean = normalize_benchmark(query_benchmark)
    if query_benchmark is not None and query_clean is None:
        query_clean = clean
    return clean, query_clean, current, removed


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
