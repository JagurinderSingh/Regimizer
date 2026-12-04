"""Shared Plotly layout configurations matching the Aurora dark and light tokens."""

from copy import deepcopy
from typing import Any

import pandas as pd
import plotly.graph_objects as go

FONT_FAMILY = "Inter, -apple-system, 'Segoe UI', sans-serif"
TRANSPARENT = "rgba(0,0,0,0)"

# Gap (px) between the plot area and the tick labels on both axes.
TICK_LABEL_STANDOFF = 8
# Breathing room added to each end of the time axis, as a fraction of the date span. It keeps the
# first/last points off the very edge of the hover area and leaves room for the last-point marker.
X_RANGE_PAD = 0.005


def hex_to_rgba(color: str, alpha: float) -> str:
    """Convert '#RRGGBB' to an 'rgba(r,g,b,a)' string."""
    c = color.lstrip("#")
    r, g, b = int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16)
    return f"rgba({r},{g},{b},{alpha})"


def _build_layout(
    *,
    text: str,
    muted: str,
    grid: str,
    spike: str,
    hover_bg: str,
    hover_text: str,
    hover_border: str,
) -> dict[str, Any]:
    """Assemble a shared layout: transparent canvas, dotted hairline grid, chip tooltip."""
    axis = dict(
        showline=False,
        zeroline=False,
        ticks="",
        ticklabelstandoff=TICK_LABEL_STANDOFF,
        tickfont=dict(family=FONT_FAMILY, size=11, color=muted),
    )
    return dict(
        paper_bgcolor=TRANSPARENT,
        plot_bgcolor=TRANSPARENT,
        font=dict(family=FONT_FAMILY, size=12, color=text),
        xaxis=dict(
            **axis,
            showgrid=False,
            hoverformat="%b %d, %Y",
            showspikes=True,
            spikemode="across",
            spikesnap="cursor",
            spikedash="dash",
            spikethickness=1,
            spikecolor=spike,
        ),
        yaxis=dict(
            **axis,
            showgrid=True,
            gridcolor=grid,
            gridwidth=1,
            griddash="dot",
            automargin=True,
        ),
        margin=dict(l=8, r=12, t=8, b=28),
        hoverlabel=dict(
            bgcolor=hover_bg,
            font_color=hover_text,
            font_family=FONT_FAMILY,
            font_size=12,
            bordercolor=hover_border,
            align="left",
        ),
        hovermode="x unified",
        showlegend=False,
    )


PLOTLY_LAYOUT_DARK: dict[str, Any] = _build_layout(
    text="#C3C4D1",
    muted="#A8A9BA",
    grid="rgba(255,255,255,0.07)",
    spike="rgba(196,181,253,0.45)",
    hover_bg="#1B1B24",
    hover_text="#F5F5F8",
    hover_border="#383A47",
)

PLOTLY_LAYOUT_LIGHT: dict[str, Any] = _build_layout(
    text="#3F4259",
    muted="#5C607A",
    grid="rgba(16,18,40,0.08)",
    spike="rgba(88,72,214,0.40)",
    hover_bg="#0E0F1A",
    hover_text="#FFFFFF",
    hover_border="#0E0F1A",
)


def time_range(dates: Any) -> tuple[pd.Timestamp, pd.Timestamp] | None:
    """First and last calendar date of a date column (tz-naive); None if it has no valid dates.

    Accepts datetimes or ISO strings, with or without a UTC suffix.
    """
    parsed = pd.to_datetime(pd.Series(dates), utc=True, errors="coerce").dropna()
    if parsed.empty:
        return None
    parsed = parsed.dt.tz_localize(None)
    return parsed.min().normalize(), parsed.max().normalize()


def padded_x_range(x_range: tuple[Any, Any] | None) -> list[str] | None:
    """Explicit x-axis range for a (start, end) pair, with a small symmetric pad on each side.

    An explicit range is used instead of autorange because Plotly pads the autorange for the
    last-point marker on the right only (about 40 days on a 2-year chart), which leaves a blank
    strip after the last date and a dead hover zone. Fixing the range also makes every chart span
    the same timeline, including a percentile chart's NaN warm-up period.
    """
    if x_range is None:
        return None
    start, end = pd.Timestamp(x_range[0]), pd.Timestamp(x_range[1])
    if start.tzinfo is not None:
        start = start.tz_convert("UTC").tz_localize(None)
    if end.tzinfo is not None:
        end = end.tz_convert("UTC").tz_localize(None)
    if end < start:
        start, end = end, start
    pad = max((end - start) * X_RANGE_PAD, pd.Timedelta(days=1))
    fmt = "%Y-%m-%d %H:%M:%S"
    return [(start - pad).strftime(fmt), (end + pad).strftime(fmt)]


def get_plotly_layout(theme: str = "dark") -> dict[str, Any]:
    """Return a fresh copy of the Plotly layout dict for 'dark' or 'light' mode."""
    base = PLOTLY_LAYOUT_LIGHT if theme == "light" else PLOTLY_LAYOUT_DARK
    return deepcopy(base)


def build_area_scatter(
    *,
    color: str,
    theme: str,
    fill: str,
    **scatter_kwargs: Any,
) -> go.Scatter:
    """Scatter line with a vertical fade-out fill; falls back to a flat fill on old Plotly."""
    peak = 0.22 if theme == "light" else 0.34
    try:
        return go.Scatter(
            fill=fill,
            fillgradient=dict(
                type="vertical",
                colorscale=[[0.0, hex_to_rgba(color, 0.0)], [1.0, hex_to_rgba(color, peak)]],
            ),
            **scatter_kwargs,
        )
    except (ValueError, TypeError):
        return go.Scatter(fill=fill, fillcolor=hex_to_rgba(color, 0.10), **scatter_kwargs)


def last_point_trace(
    x: pd.Series,
    y: pd.Series,
    color: str,
    theme: str,
) -> go.Scatter | None:
    """Marker on the most recent valid observation (None if the series is empty)."""
    y_valid = pd.to_numeric(y, errors="coerce").dropna()
    if y_valid.empty:
        return None
    idx = y_valid.index[-1]
    ring = "#FFFFFF" if theme == "light" else "#111116"
    return go.Scatter(
        x=[x.loc[idx]],
        y=[y_valid.loc[idx]],
        mode="markers",
        marker=dict(size=9, color=color, line=dict(color=ring, width=2.5)),
        # The marker sits at the very end of the timeline; never let the plot area clip it.
        cliponaxis=False,
        hoverinfo="skip",
        showlegend=False,
    )
