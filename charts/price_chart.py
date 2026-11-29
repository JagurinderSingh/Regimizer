"""Interactive Plotly adjClose price chart builder."""

import pandas as pd
import plotly.graph_objects as go

from charts.theme import get_plotly_layout


def build_price_chart(
    ohlc_df: pd.DataFrame,
    ticker: str,
    theme: str = "dark",
) -> go.Figure:
    """Build an adjClose price line chart without mutating ohlc_df."""
    if ohlc_df is None or ohlc_df.empty:
        raise ValueError("OHLCV DataFrame is empty.")
    if "date" not in ohlc_df.columns or "adjClose" not in ohlc_df.columns:
        raise ValueError("OHLCV DataFrame must contain 'date' and 'adjClose' columns.")

    line_color = "#1E293B" if theme == "light" else "#E2E8F0"
    title_color = "#0F172A" if theme == "light" else "#F1F5F9"

    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=ohlc_df["date"],
            y=ohlc_df["adjClose"],
            mode="lines",
            name=f"{ticker} adjClose",
            line=dict(color=line_color, width=1.5),
            hovertemplate="%{x|%Y-%m-%d}<br>adjClose: $%{y:,.2f}<extra></extra>",
        )
    )

    layout = get_plotly_layout(theme)
    layout["height"] = 280
    layout["title"] = dict(
        text=f"{ticker} — Adjusted Close Price",
        font=dict(family="Inter, sans-serif", size=13, color=title_color),
        x=0,
        xanchor="left",
    )
    layout["yaxis"]["tickprefix"] = "$"
    fig.update_layout(**layout)
    return fig
