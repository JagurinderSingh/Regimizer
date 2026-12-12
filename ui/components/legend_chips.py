"""Legend chips for the overlay chart: colour dot, metric name and its latest percentile."""

from __future__ import annotations

import html
from dataclasses import dataclass

from ui.formatting import format_percentile


@dataclass(frozen=True)
class LegendEntry:
    name: str
    color: str
    latest_percentile: float | None


def legend_chips_html(entries: list[LegendEntry]) -> str:
    """Right-aligned row of the existing chip style, one per visible metric."""
    if not entries:
        return ""
    chips = "".join(
        f'<span class="rg-chip" style="--chip:{html.escape(e.color)}"><span class="rg-dot"></span>'
        f"{html.escape(e.name)} {format_percentile(e.latest_percentile)}</span>"
        for e in entries
    )
    return f'<div class="rg-legend-chips">{chips}</div>'
