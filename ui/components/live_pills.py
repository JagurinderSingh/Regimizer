"""HTML for the header pills that follow the pointer (price card and percentile overlay card).

Python renders each pill in its *resting* state (what is shown while no chart is hovered). While a
chart is hovered, ``ui/charts/crosshair_sync.py`` rewrites only the text inside ``.rg-live-v`` and
restores it on leave, so the markup here is the contract between the two:

  .rg-live            row of pills for one card (``rg-live-price`` / ``rg-live-overlay``)
  .rg-live-growth     CAGR / Total Return pill          (price card)
  .rg-live-range      first -> last price pill          (price card)
  .rg-live-metric     one pill per metric, in line order (overlay card)
    .rg-live-pct      percentile slot, .rg-live-raw raw-value slot
  .rg-live-date       grey date pill, first in the row, hidden at rest (both cards)
  .rg-live-slot       a text slot; .rg-live-v is the live text inside it

The script adds invisible ``.rg-live-sz`` sizer spans to each slot (the widest text the slot can
ever show), so a pill keeps one width while its text changes and nothing around it moves.
"""

from __future__ import annotations

import html

from core.kpi import PriceGrowth, format_growth, format_price_range
from ui.formatting import BLANK, format_percentile

GROWTH_CHIP_COLORS = {"up": "var(--success)", "down": "var(--danger)", "flat": "var(--text-secondary)"}
DATE_CHIP_COLOR = "var(--text-muted)"
# Reserves the date pill's width before the script has measured every month (a wide month + 2-digit day).
DATE_PLACEHOLDER = "May 30, 2026"


def slot(text: str, css_class: str = "") -> str:
    """One text slot holding the live text (``.rg-live-v``)."""
    classes = f"rg-live-slot {css_class}".strip()
    return f'<span class="{classes}"><span class="rg-live-v">{html.escape(text)}</span></span>'


def date_pill() -> str:
    """Grey date pill; hidden until a chart is hovered. It is the first pill and keeps its space, so the
    other pills sit exactly where they would without it and never move when it appears."""
    return (
        f'<span class="rg-chip rg-live-date" style="--chip:{DATE_CHIP_COLOR}" aria-hidden="true">'
        f'<span class="rg-live-slot"><span class="rg-live-v"></span>'
        f'<span class="rg-live-sz" aria-hidden="true">{DATE_PLACEHOLDER}</span></span></span>'
    )


def growth_pill(growth: PriceGrowth) -> str:
    return (
        f'<span class="rg-chip rg-live-growth" style="--chip:{GROWTH_CHIP_COLORS[growth.tone]}">'
        f"{slot(format_growth(growth))}</span>"
    )


def range_pill(price_range: str) -> str:
    return f'<span class="rg-chip rg-live-range" style="--chip:var(--accent-primary)">{slot(price_range)}</span>'


def price_pills_html(growth: PriceGrowth) -> str:
    """Price-card header: the (hidden at rest) date pill, growth, first -> last price. '' with no valid price."""
    price_range = format_price_range(growth)
    if price_range is None:
        return ""
    return (
        '<div class="rg-live rg-live-price">'
        + date_pill()
        + growth_pill(growth)
        + range_pill(price_range)
        + "</div>"
    )


def metric_pill(name: str, color: str, percentile: float | None, raw_label: str | None) -> str:
    """One metric: colour dot, name, percentile in percent, raw value (latest valid point at rest)."""
    pct = BLANK if percentile is None else format_percentile(percentile) + "%"
    safe_name = html.escape(name)
    return (
        f'<span class="rg-chip rg-live-metric" style="--chip:{html.escape(color)}">'
        '<span class="rg-dot"></span>'
        f'<span class="rg-live-name" title="{html.escape(name, quote=True)}">{safe_name}</span>'
        f'{slot(pct, "rg-live-pct")}'
        '<span class="rg-live-sep" aria-hidden="true">·</span>'
        f'{slot(raw_label or BLANK, "rg-live-raw")}'
        "</span>"
    )
