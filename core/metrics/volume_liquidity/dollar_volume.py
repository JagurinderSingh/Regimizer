"""Annualized dollar volume. Raw metric only; ranking lives in core/percentiles.py."""

import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view

from core.config import TRADING_DAYS_PER_YEAR
from core.metrics.base import MetricSpec


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """mean(raw close * raw volume) * 252."""
    close = ohlc_df["close"].astype("float64")
    close = close.where((close > 0) & (close < np.inf))  # bad prices stay blank
    shares = ohlc_df["volume"].astype("float64")
    shares = shares.where((shares >= 0) & (shares < np.inf))  # zero is a real value
    dollars = close * shares  # raw price x raw volume = money actually traded
    out = np.full(len(ohlc_df), np.nan)
    if len(ohlc_df) >= window:
        # each row of a view ends at its own date, so nothing later is ever read
        w_d = sliding_window_view(dollars.to_numpy(), window)
        complete = ~np.isnan(w_d).any(axis=1)
        d = w_d[complete]
        values = np.full(len(complete), np.nan)
        values[complete] = d.mean(axis=1) * TRADING_DAYS_PER_YEAR
        out[window - 1:] = values
    return pd.Series(out, index=ohlc_df.index)


SPEC = MetricSpec(
    id="dollar_volume",
    name="Dollar volume (annualized)",
    group="volume_liquidity",
    description="Average daily money traded over the window, annualized.",
    compute=compute,
    min_window=1,
    required_columns=("close", "volume"),
    direction="neutral",
    color="#E879F9",
    value_format="compact",
    aliases=("turnover", "value traded"),
)
