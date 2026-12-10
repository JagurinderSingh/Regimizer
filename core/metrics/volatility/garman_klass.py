"""Garman-Klass volatility (annualized, %)."""

import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view

from core.config import TRADING_DAYS_PER_YEAR
from core.metrics.base import MetricSpec


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """sqrt(mean(0.5 ln(H/L)^2 - (2 ln 2 - 1) ln(C/O)^2)) over `window` bars."""
    o, h, low, c = (
        ohlc_df[name].astype("float64").where(lambda s: (s > 0) & (s < np.inf)).to_numpy()
        for name in ("adjOpen", "adjHigh", "adjLow", "adjClose")
    )
    out = np.full(len(c), np.nan)
    daily = 0.5 * np.log(h / low) ** 2 - (2 * np.log(2) - 1) * np.log(c / o) ** 2
    if len(c) >= window:
        mean = sliding_window_view(daily, window).mean(axis=1)
        mean = np.where(mean >= 0, mean, np.nan)  # undefined when negative
        out[window - 1:] = np.sqrt(mean) * np.sqrt(TRADING_DAYS_PER_YEAR) * 100
    return pd.Series(out, index=ohlc_df.index)


SPEC = MetricSpec(
    id="garman_klass_vol",
    name="Garman-Klass volatility",
    group="volatility",
    description="Annualized volatility estimated from each day's open, high, low and close, in percent.",
    compute=compute,
    min_window=1,
    required_columns=("adjOpen", "adjHigh", "adjLow", "adjClose"),
    direction="risk",
    color="#B45309",
    value_format="pct",
    aliases=("garman klass", "gk"),
    uses_ohlc_range=True,
)
