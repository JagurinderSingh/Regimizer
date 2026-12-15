"""Relative Strength Index (Wilder). Raw metric only; ranking lives in core/percentiles.py."""

import numpy as np
import pandas as pd

from core.metrics.base import MetricSpec
from core.metrics.kit import WARMUP_WINDOWS, blank_leading, positive, shifted, to_series, wilder


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """100 - 100 / (1 + average gain / average loss), both Wilder-smoothed over `window` days."""
    price = positive(ohlc_df["adjClose"])
    change = price - shifted(price, 1)
    gain, loss = wilder(np.maximum(change, 0.0), window), wilder(np.maximum(-change, 0.0), window)
    with np.errstate(divide="ignore", invalid="ignore"):
        rsi = 100.0 - 100.0 / (1.0 + gain / loss)
    rsi = np.where(loss == 0, np.where(gain > 0, 100.0, np.nan), rsi)  # no losses: 100; no moves at all: undefined
    rsi = np.where(np.isnan(gain) | np.isnan(loss), np.nan, rsi)
    return to_series(blank_leading(rsi, WARMUP_WINDOWS * window), ohlc_df.index)


SPEC = MetricSpec(
    id="rsi",
    name="Relative Strength Index (RSI)",
    group="trend_momentum",
    description="Wilder's momentum gauge from 0 to 100: above 70 is often read as overbought, below 30 as oversold. The first three windows are blank while it settles.",
    compute=compute,
    min_window=2,
    required_columns=("adjClose",),
    direction="neutral",
    color="#0D9488",
    value_format="number",
    anchor=50.0,
    aliases=("rsi", "relative strength", "overbought", "oversold", "momentum oscillator"),
    window_local=False,
)
