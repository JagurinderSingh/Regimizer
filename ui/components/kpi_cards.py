"""Presentation helpers shared by the monitor screen: SVG icons, chips, KPI cards.

Moved from app.py with their bodies unchanged (only the leading underscores were dropped).
Read-only over already-computed data; no metric logic.
"""

import base64
import html

import pandas as pd
import streamlit as st

from core.kpi import PriceGrowth, format_growth, format_price_range


ICONS = {
    "percent": '<line x1="19" y1="5" x2="5" y2="19"/><circle cx="6.5" cy="6.5" r="2.5"/><circle cx="17.5" cy="17.5" r="2.5"/>',
    "trend": '<polyline points="22 7 13.5 15.5 8.5 10.5 2 17"/><polyline points="16 7 22 7 22 13"/>',
    "pulse": '<polyline points="22 12 18 12 15 21 9 3 6 12 2 12"/>',
    "bars": '<path d="M7 20V11"/><path d="M12 20V4"/><path d="M17 20v-6"/>',
    # momentum gauge: a dial with a needle
    "gauge": '<path d="M4 18a8 8 0 1 1 16 0"/><line x1="12" y1="18" x2="16" y2="10"/>',
    # candlesticks: two candles, each a body with a wick
    "candles": '<line x1="8" y1="3" x2="8" y2="21"/><rect x="5.5" y="7" width="5" height="9" rx="1"/><line x1="17" y1="5" x2="17" y2="19"/><rect x="14.5" y="9" width="5" height="6" rx="1"/>',
    # money flow: opposing arrows
    "flow": '<path d="M4 8h13"/><polyline points="14 5 17 8 14 11"/><path d="M20 16H7"/><polyline points="10 13 7 16 10 19"/>',
}


def svg_img(svg: str, css_class: str = "", alt: str = "") -> str:
    """Embed SVG as a data-URI <img>. st.html strips inline <svg>, but keeps <img>."""
    b64 = base64.b64encode(svg.encode("utf-8")).decode("ascii")
    return f'<img class="{css_class}" alt="{html.escape(alt)}" src="data:image/svg+xml;base64,{b64}">'


def icon_svg(name: str, color: str) -> str:
    return svg_img(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="16" height="16" fill="none" '
        f'stroke="{color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        f"{ICONS[name]}</svg>",
        "rg-icon",
    )


def tail_values(series: pd.Series, n: int = 18) -> list[float]:
    """Last n valid observations as plain floats."""
    return [float(v) for v in series.dropna().iloc[-n:]]


def delta_vs(series: pd.Series, lag: int = 5) -> tuple[str, str] | None:
    """(text, tone) for the change vs `lag` observations ago, or None if too short."""
    valid = series.dropna()
    if len(valid) <= lag:
        return None
    d = float(valid.iloc[-1] - valid.iloc[-1 - lag])
    if d > 0.05:
        return f"↑ {d:.1f} pts", "up"
    if d < -0.05:
        return f"↓ {abs(d):.1f} pts", "down"
    return "→ 0.0 pts", "flat"


def dot_sparkline(
    values: list[float],
    color: str,
    vmin: float | None = None,
    vmax: float | None = None,
    rows: int = 7,
) -> str:
    """Dot-matrix sparkline (columns of dots, height ∝ value) as inline SVG."""
    if len(values) < 2:
        return ""
    lo = min(values) if vmin is None else vmin
    hi = max(values) if vmax is None else vmax
    span = (hi - lo) or 1.0
    step, radius = 5.6, 1.9
    width, height = len(values) * step, rows * step
    dots = []
    for i, v in enumerate(values):
        norm = max(0.0, min(1.0, (v - lo) / span))
        count = 2 + round(norm * (rows - 2))
        cx = i * step + step / 2
        for j in range(count):
            cy = height - (j * step + step / 2)
            dots.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{radius}"/>')
    return svg_img(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width:.1f} {height:.1f}" '
        f'width="{width:.0f}" height="{height:.0f}" fill="{color}">{"".join(dots)}</svg>',
        "rg-spark",
    )


def zone(value: float | None) -> str:
    """Quartile-style wording for a 0-100 percentile."""
    if value is None:
        return "—"
    if value < 25:
        return "Low"
    if value < 75:
        return "Mid"
    return "High"


def render_kpi_card(
    label: str,
    value: str,
    sub_value: str,
    *,
    icon: str = "percent",
    accent: str = "#8B5CF6",
    delta: tuple[str, str] | None = None,
    spark_svg: str = "",
    sub_title: str | None = None,
) -> None:
    """Render a single Aurora KPI card (label, hero value, delta pill, dot sparkline).

    `sub_title` is hover text for the line under the value (why the metric starts late or has a gap).
    """
    pill = ""
    if delta is not None:
        pill = f'<span class="rg-pill {html.escape(delta[1])}" title="vs 5 sessions ago">{html.escape(delta[0])}</span>'
    title_attr = f' title="{html.escape(sub_title, quote=True)}"' if sub_title else ""
    st.html(
        f"""
        <div class="rg-kpi" style="--kpi:{accent}">
            <div class="rg-kpi-top">
                <div class="rg-kpi-label">{html.escape(label)}</div>
                <div class="rg-kpi-icon">{icon_svg(icon, accent)}</div>
            </div>
            <div class="rg-kpi-body">
                <div>
                    <div class="rg-kpi-row">
                        <div class="rg-kpi-value">{html.escape(value)}</div>
                        {pill}
                    </div>
                    <div class="rg-kpi-sub"{title_attr}>{html.escape(sub_value)}</div>
                </div>
                {spark_svg}
            </div>
        </div>
        """
    )


def card_head(title: str, subtitle: str, meta_html: str = "") -> str:
    return (
        '<div class="rg-card-head"><div>'
        f'<div class="rg-card-title">{html.escape(title)}</div>'
        f'<div class="rg-card-sub">{html.escape(subtitle)}</div>'
        f"</div>{meta_html}</div>"
    )


def value_chip(text: str, color: str) -> str:
    return f'<span class="rg-chip" style="--chip:{color}">{html.escape(text)}</span>'


GROWTH_CHIP_COLORS = {"up": "var(--success)", "down": "var(--danger)", "flat": "var(--text-secondary)"}


def price_stat_chips(growth: PriceGrowth) -> str:
    """Price-card header chips: growth (CAGR / Total Return) then the first -> last adjClose range."""
    price_range = format_price_range(growth)
    if price_range is None:
        return ""
    return (
        '<div style="display:flex;align-items:center;justify-content:flex-end;flex-wrap:wrap;gap:12px">'
        + value_chip(format_growth(growth), GROWTH_CHIP_COLORS[growth.tone])
        + value_chip(price_range, "var(--accent-primary)")
        + "</div>"
    )


LOGO_PATH = "M3 15c3 0 3.5-7 6.5-7s3 8 6 8 3-5 5.5-5"


def logo_glyph(size: int) -> str:
    return svg_img(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="{size}" height="{size}" fill="none" '
        f'stroke="#fff" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="{LOGO_PATH}"/></svg>'
    )


def render_kpi_placeholder(accent: str = "#8B5CF6") -> None:
    """An empty KPI slot (fewer than three metrics selected), in the same card shape."""
    st.html(
        f"""
        <div class="rg-kpi rg-kpi-empty" style="--kpi:{accent}">
            <div class="rg-kpi-top"><div class="rg-kpi-label">No metric selected</div></div>
            <div class="rg-kpi-body"><div>
                <div class="rg-kpi-value">—</div>
                <div class="rg-kpi-sub">Pick a metric in the left panel</div>
            </div></div>
        </div>
        """
    )
