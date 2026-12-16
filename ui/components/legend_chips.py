"""Header pills for the overlay chart: a date pill + one per metric (name, latest percentile, latest raw value)."""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from ui.components.live_pills import date_pill, metric_pill
from ui.formatting import format_raw_value


@dataclass(frozen=True)
class LegendEntry:
    name: str
    color: str
    latest_percentile: float | None
    latest_raw: str | None = None  # the raw value at that same point, already formatted


def legend_chips_html(entries: list[LegendEntry]) -> str:
    """Right-aligned row: the (not shown until hover) date pill, then a pill per visible metric.

    At rest every pill shows the metric's latest percentile and raw value; while a chart is hovered
    the script swaps in the values for the hovered date.
    """
    if not entries:
        return ""
    pills = "".join(metric_pill(e.name, e.color, e.latest_percentile, e.latest_raw) for e in entries)
    return f'<div class="rg-live rg-live-overlay rg-legend-chips"><div class="rg-live-row">{date_pill()}{pills}</div></div>'


def latest_raw_label(frame: pd.DataFrame, pct_col: str, raw_col: str, value_format: str) -> str | None:
    """The raw value on the same row as the latest valid percentile, formatted for its pill, without a percent sign (None if no valid percentile)."""
    valid = frame.loc[frame[pct_col].notna(), raw_col]
    return None if valid.empty else format_raw_value(valid.iloc[-1], value_format)
