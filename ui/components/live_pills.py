"""HTML for the header pills that follow the pointer (price card and percentile overlay card).

Python renders each pill in its *resting* state (what is shown while no chart is hovered). While a
chart is hovered, ``ui/charts/crosshair_sync.py`` rewrites only the text inside ``.rg-live-v`` and
restores it on leave, so the markup here is the contract between the two:

  .rg-live            row of pills for one card (``rg-live-price`` / ``rg-live-overlay``)
  .rg-live-growth     CAGR / Total Return pill          (price card)
  .rg-live-range      first -> last price pill          (price card)
  .rg-live-metric     one pill per metric, in line order (overlay card): dot, name, colon, percentile, '·', raw
    .rg-live-pct      percentile slot, .rg-live-raw raw-value slot
  .rg-live-date       grey date pill, first in the row, hidden at rest (both cards)
  .rg-live-slot       a text slot; .rg-live-v is the live text inside it

  .rg-live-row        the visible pills (every pill hugs its current text and resizes as the text changes)

The row is wrapped by ``.rg-live``, which the script also fills with an invisible *ghost* copy of the
row (``.rg-live-ghost``) where each slot holds its widest possible text. The ghost is never seen; it only
keeps the header's total width and height constant, so pills may grow and shrink freely without the row
wrapping or the chart below being resized.
"""

from __future__ import annotations

import html

from core.kpi import PriceGrowth, format_growth, format_price_range
from ui.formatting import BLANK, format_percentile

GROWTH_CHIP_COLORS = {"up": "var(--success)", "down": "var(--danger)", "flat": "var(--text-secondary)"}
DATE_CHIP_COLOR = "var(--text-muted)"


def slot(text: str, css_class: str = "") -> str:
    """One text slot holding the live text (``.rg-live-v``)."""
    classes = f"rg-live-slot {css_class}".strip()
    return f'<span class="{classes}"><span class="rg-live-v">{html.escape(text)}</span></span>'


def date_pill() -> str:
    """Grey date pill; not shown until a chart is hovered. It is the first (left-most) pill and the row is
    flush right, so when it appears the other pills stay where they are."""
    return (
        f'<span class="rg-chip rg-live-date" style="--chip:{DATE_CHIP_COLOR}" aria-hidden="true">'
        '<span class="rg-live-slot"><span class="rg-live-v"></span></span></span>'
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
        '<div class="rg-live rg-live-price"><div class="rg-live-row">'
        + date_pill()
        + growth_pill(growth)
        + range_pill(price_range)
        + "</div></div>"
    )


def metric_pill(name: str, color: str, percentile: float | None, raw_label: str | None) -> str:
    """One metric: colour dot, name, ':' separator, percentile in percent, '·', raw value (latest valid point at rest)."""
    pct = BLANK if percentile is None else format_percentile(percentile) + "%"
    safe_name = html.escape(name)
    return (
        f'<span class="rg-chip rg-live-metric" style="--chip:{html.escape(color)}">'
        '<span class="rg-dot"></span>'
        f'<span class="rg-live-name" title="{html.escape(name, quote=True)}">{safe_name}</span>'
        '<span class="rg-live-colon" aria-hidden="true">:</span>'
        f'{slot(pct, "rg-live-pct")}'
        '<span class="rg-live-sep" aria-hidden="true">·</span>'
        f'{slot(raw_label or BLANK, "rg-live-raw")}'
        "</span>"
    )
