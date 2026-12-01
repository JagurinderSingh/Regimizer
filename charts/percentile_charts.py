"""Interactive Plotly percentile line chart builders (pure 0-100, no threshold bands)."""

import pandas as pd
import plotly.graph_objects as go

from charts.theme import build_area_scatter, get_plotly_layout, last_point_trace

METRIC_LINE_COLORS = {
    "return": "#0EA5E9",
    "volatility": "#F59E0B",
    "volume": "#D946EF",
}


def build_percentile_chart(
    metrics_df: pd.DataFrame,
    percentile_col: str,
    title: str,
    line_color: str,
    theme: str = "dark",
) -> go.Figure:
    """Build a pure 0-100 percentile line chart without threshold lines or bands."""
    if metrics_df is None or metrics_df.empty:
        raise ValueError("Metrics DataFrame is empty.")
    if "date" not in metrics_df.columns or percentile_col not in metrics_df.columns:
        raise ValueError(f"Metrics DataFrame must contain 'date' and '{percentile_col}'.")

    fig = go.Figure()
    fig.add_trace(
        build_area_scatter(
            color=line_color,
            theme=theme,
            fill="tozeroy",
            x=metrics_df["date"],
            y=metrics_df[percentile_col],
            mode="lines",
            name=title,
            line=dict(color=line_color, width=1.75),
            hovertemplate="Percentile  <b>%{y:.2f}%</b><extra></extra>",
        )
    )
    live = last_point_trace(metrics_df["date"], metrics_df[percentile_col], line_color, theme)
    if live is not None:
        fig.add_trace(live)

    layout = get_plotly_layout(theme)
    layout["height"] = 210
    layout["yaxis"]["range"] = [0, 100]
    layout["yaxis"]["ticksuffix"] = "%"
    layout["yaxis"]["tickvals"] = [0, 25, 50, 75, 100]
    fig.update_layout(**layout)
    return fig
