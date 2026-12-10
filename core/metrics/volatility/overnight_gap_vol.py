"""Overnight gap volatility (annualized, %)."""

import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view

from core.config import TRADING_DAYS_PER_YEAR
from core.metrics.base import MetricSpec


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """std(ln(O_t / C_(t-1))) over `window` days."""
    o, h, low, c = (
        ohlc_df[name].astype("float64").where(lambda s: (s > 0) & (s < np.inf)).to_numpy()
        for name in ("adjOpen", "adjHigh", "adjLow", "adjClose")
    )
    out = np.full(len(c), np.nan)
    daily = np.full(len(c), np.nan)
    daily[1:] = np.log(o[1:] / c[:-1])
    if len(c) >= window:
        out[window - 1:] = sliding_window_view(daily, window).std(axis=1, ddof=1) * np.sqrt(TRADING_DAYS_PER_YEAR) * 100
    return pd.Series(out, index=ohlc_df.index)


SPEC = MetricSpec(
    id="overnight_gap_vol",
    name="Overnight gap volatility",
    group="volatility",
    description="Annualized variability of the gap from the previous close to the open, in percent.",
    compute=compute,
    min_window=2,
    required_columns=("adjOpen", "adjHigh", "adjLow", "adjClose"),
    direction="risk",
    color="#EAB308",
    value_format="pct",
    aliases=("overnight", "gap volatility"),
    uses_ohlc_range=True,
)
