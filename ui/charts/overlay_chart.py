"""One Plotly chart with the percentile lines of every selected metric (0-100 axis).

Lines are drawn at full resolution (one point per trading day, straight segments, no smoothing),
so every date can be read by hovering. The hover shows each metric's percentile and its raw value.
With one metric the soft area fill is kept; with two or more, lines only (decision D7).
"""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd
import plotly.graph_objects as go

from ui.charts.theme import (
    build_area_scatter,
    get_plotly_layout,
    last_point_trace,
    padded_x_range,
    time_range,
)
from ui.formatting import BLANK, format_value

LINE_WIDTH = 1.75


@dataclass(frozen=True)
class OverlaySeries:
    """Everything the chart needs about one metric (plain data, no registry access)."""

    metric_id: str
    name: str
    color: str
    dates: pd.Series
    percentile: pd.Series
    raw: pd.Series
    value_format: str


def _raw_labels(raw: pd.Series, value_format: str) -> list[str]:
    return [format_value(v, value_format) if pd.notna(v) else BLANK for v in raw]


def build_overlay_chart(
    series: list[OverlaySeries],
    theme: str = "dark",
    x_range: tuple | None = None,
    height: int | None = None,
) -> go.Figure:
    """Percentile lines for 1+ metrics on one 0-100 chart. Raises ValueError if there are none.

    height is a fixed pixel height; the default (None) lets the chart fill its card.
    """
    if not series:
        raise ValueError("Overlay chart needs at least one metric.")
    for s in series:
        if len(s.dates) != len(s.percentile) or len(s.dates) != len(s.raw):
            raise ValueError(f"Metric {s.metric_id!r}: dates, percentile and raw values differ in length.")

    fig = go.Figure()
    single = len(series) == 1
    for s in series:
        kwargs = dict(
            x=s.dates,
            y=s.percentile,
            mode="lines",
            name=s.name,
            line=dict(color=s.color, width=LINE_WIDTH),
            customdata=_raw_labels(s.raw, s.value_format),
            hovertemplate="<b>%{y:.1f}</b>%  ·  %{customdata}<extra>" + s.name.replace("<", "&lt;") + "</extra>",
        )
        if single:
            fig.add_trace(build_area_scatter(color=s.color, theme=theme, fill="tozeroy", **kwargs))
        else:
            fig.add_trace(go.Scatter(**kwargs))
    for s in series:
        live = last_point_trace(s.dates, s.percentile, s.color, theme)
        if live is not None:
            fig.add_trace(live)

    layout = get_plotly_layout(theme)
    layout["height"] = height
    x_axis_range = padded_x_range(x_range if x_range is not None else time_range(series[0].dates))
    if x_axis_range is not None:
        layout["xaxis"]["range"] = x_axis_range
    layout["yaxis"]["range"] = [0, 100]
    layout["yaxis"]["ticksuffix"] = "%"
    layout["yaxis"]["tickvals"] = [0, 25, 50, 75, 100]
    fig.update_layout(**layout)
    return fig
