"""Interactive Plotly percentile line chart builders (pure 0-100, no threshold bands)."""

import pandas as pd
import plotly.graph_objects as go

from charts.theme import get_plotly_layout

METRIC_LINE_COLORS = {
    "return": "#3B82F6",
    "volatility": "#F59E0B",
    "volume": "#8B5CF6",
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

    title_color = "#0F172A" if theme == "light" else "#F1F5F9"

    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=metrics_df["date"],
            y=metrics_df[percentile_col],
            mode="lines",
            name=title,
            line=dict(color=line_color, width=1.5),
            hovertemplate="%{x|%Y-%m-%d}<br>Percentile: %{y:.2f}%<extra></extra>",
        )
    )

    layout = get_plotly_layout(theme)
    layout["height"] = 200
    layout["title"] = dict(
        text=title,
        font=dict(family="Inter, sans-serif", size=13, color=title_color),
        x=0,
        xanchor="left",
    )
    layout["yaxis"]["range"] = [0, 100]
    layout["yaxis"]["ticksuffix"] = "%"
    fig.update_layout(**layout)
    return fig
