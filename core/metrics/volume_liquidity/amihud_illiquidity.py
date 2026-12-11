"""Amihud illiquidity. Raw metric only; ranking lives in core/percentiles.py."""

import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view

from core.metrics.base import MetricSpec


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """mean(abs(r) / dollar volume) * 1e6, skipping zero-volume days."""
    price = ohlc_df["adjClose"].astype("float64")
    price = price.where((price > 0) & (price < np.inf))  # bad prices stay blank
    close = ohlc_df["close"].astype("float64")
    close = close.where((close > 0) & (close < np.inf))  # bad prices stay blank
    shares = ohlc_df["volume"].astype("float64")
    shares = shares.where((shares >= 0) & (shares < np.inf))  # zero is a real value
    dollars = close * shares  # raw price x raw volume = money actually traded
    r = price / price.shift(1) - 1
    # a no-trade day has no price impact to measure: mark it -1 so it is skipped, not blanked
    impact = (r.abs() / dollars.where(dollars > 0)).mask((dollars == 0) & r.notna(), -1.0)
    out = np.full(len(ohlc_df), np.nan)
    if len(ohlc_df) >= window:
        # each row of a view ends at its own date, so nothing later is ever read
        w_x = sliding_window_view(impact.to_numpy(), window)
        complete = ~np.isnan(w_x).any(axis=1)
        x = w_x[complete]
        values = np.full(len(complete), np.nan)
        traded = x >= 0
        days = traded.sum(axis=1)
        with np.errstate(divide="ignore", invalid="ignore"):
            values[complete] = np.where(traded, x, 0.0).sum(axis=1) / days * 1e6
        out[window - 1:] = values
    return pd.Series(out, index=ohlc_df.index)


SPEC = MetricSpec(
    id="amihud_illiquidity",
    name="Amihud illiquidity",
    group="volume_liquidity",
    description="Price move per dollar traded (scaled by a million): higher means harder to trade without moving the price.",
    compute=compute,
    min_window=1,
    required_columns=("adjClose", "close", "volume"),
    direction="risk",
    color="#A21CAF",
    value_format="number",
    aliases=("amihud", "illiquidity", "price impact"),
)
