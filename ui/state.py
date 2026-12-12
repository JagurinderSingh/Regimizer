"""Session-state keys and the pure rules for the metric selection.

The selection rules live here (no Streamlit calls) so they can be tested on their own:
at most MAX_SELECTED metrics, in the order the user picked them, never twice.
"""

from __future__ import annotations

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


def toggle_key(metric_id: str) -> str:
    return f"{TOGGLE_PREFIX}{metric_id}"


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
    min_windows: dict[str, int],
    window: int,
) -> tuple[list[str], list[str]]:
    """Drop metrics that are unknown or need a larger window. Returns (kept, dropped)."""
    kept: list[str] = []
    dropped: list[str] = []
    for metric_id in dict.fromkeys(selected):
        if metric_id in min_windows and window >= min_windows[metric_id]:
            kept.append(metric_id)
        else:
            dropped.append(metric_id)
    return kept[:MAX_SELECTED], dropped + kept[MAX_SELECTED:]
