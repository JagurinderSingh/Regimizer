"""Interactive Plotly adjClose price chart builder."""

import pandas as pd
import plotly.graph_objects as go

from ui.charts.theme import (
    build_area_scatter,
    get_plotly_layout,
    last_point_trace,
    padded_x_range,
    time_range,
)


def build_price_chart(
    ohlc_df: pd.DataFrame,
    ticker: str,
    theme: str = "dark",
    x_range: tuple | None = None,
    height: int | None = None,
) -> go.Figure:
    """Build an adjClose price line chart without mutating ohlc_df.

    x_range is the (start, end) timeline to show; it defaults to the span of ohlc_df["date"].
    height is a fixed pixel height; the default (None) lets the chart fill its card, whose size
    is set in styles_layout.css so the price and percentile cards fit one screen together.
    """
    if ohlc_df is None or ohlc_df.empty:
        raise ValueError("OHLCV DataFrame is empty.")
    if "date" not in ohlc_df.columns or "adjClose" not in ohlc_df.columns:
        raise ValueError("OHLCV DataFrame must contain 'date' and 'adjClose' columns.")

    line_color = "#6C5CE7" if theme == "light" else "#A78BFA"
    prices = pd.to_numeric(ohlc_df["adjClose"], errors="coerce")

    fig = go.Figure()

    layout = get_plotly_layout(theme)
    layout["height"] = height
    layout["yaxis"]["tickprefix"] = "$"
    x_axis_range = padded_x_range(x_range if x_range is not None else time_range(ohlc_df["date"]))
    if x_axis_range is not None:
        layout["xaxis"]["range"] = x_axis_range

    valid = prices.dropna()
    if not valid.empty:
        lo, hi = float(valid.min()), float(valid.max())
        pad = (hi - lo) * 0.06 or hi * 0.02 or 1.0
        floor = lo - pad * 1.5
        layout["yaxis"]["range"] = [floor, hi + pad]
        # Invisible floor trace gives the gradient fill a baseline without forcing y=0.
        fig.add_trace(
            go.Scatter(
                x=ohlc_df["date"],
                y=[floor] * len(ohlc_df),
                mode="lines",
                line=dict(width=0),
                hoverinfo="skip",
                showlegend=False,
            )
        )

    fig.add_trace(
        build_area_scatter(
            color=line_color,
            theme=theme,
            fill="tonexty" if not valid.empty else "none",
            x=ohlc_df["date"],
            y=ohlc_df["adjClose"],
            mode="lines",
            name=f"{ticker} adjClose",
            line=dict(color=line_color, width=2),
            hovertemplate="adjClose  <b>$%{y:,.2f}</b><extra></extra>",
        )
    )
    live = last_point_trace(ohlc_df["date"], prices, line_color, theme)
    if live is not None:
        fig.add_trace(live)

    fig.update_layout(**layout)
    return fig
