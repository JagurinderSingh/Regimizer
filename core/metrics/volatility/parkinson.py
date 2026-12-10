"""Parkinson range volatility (annualized, %)."""

import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view

from core.config import TRADING_DAYS_PER_YEAR
from core.metrics.base import MetricSpec


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """sqrt(mean(ln(H/L)^2) / (4 ln 2)) over `window` bars."""
    o, h, low, c = (
        ohlc_df[name].astype("float64").where(lambda s: (s > 0) & (s < np.inf)).to_numpy()
        for name in ("adjOpen", "adjHigh", "adjLow", "adjClose")
    )
    out = np.full(len(c), np.nan)
    daily = np.log(h / low) ** 2 / (4 * np.log(2))
    if len(c) >= window:
        mean = sliding_window_view(daily, window).mean(axis=1)
        out[window - 1:] = np.sqrt(mean) * np.sqrt(TRADING_DAYS_PER_YEAR) * 100
    return pd.Series(out, index=ohlc_df.index)


SPEC = MetricSpec(
    id="parkinson_vol",
    name="Parkinson volatility",
    group="volatility",
    description="Annualized volatility estimated from each day's high-low range, in percent.",
    compute=compute,
    min_window=1,
    required_columns=("adjOpen", "adjHigh", "adjLow", "adjClose"),
    direction="risk",
    color="#FBBF24",
    value_format="pct",
    aliases=("parkinson", "range volatility"),
    uses_ohlc_range=True,
)
