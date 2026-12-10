"""Rogers-Satchell volatility (annualized, %)."""

import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view

from core.config import TRADING_DAYS_PER_YEAR
from core.metrics.base import MetricSpec


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """sqrt(mean(ln(H/C) ln(H/O) + ln(L/C) ln(L/O))) over `window` bars."""
    o, h, low, c = (
        ohlc_df[name].astype("float64").where(lambda s: (s > 0) & (s < np.inf)).to_numpy()
        for name in ("adjOpen", "adjHigh", "adjLow", "adjClose")
    )
    out = np.full(len(c), np.nan)
    daily = np.log(h / c) * np.log(h / o) + np.log(low / c) * np.log(low / o)
    if len(c) >= window:
        mean = sliding_window_view(daily, window).mean(axis=1)
        mean = np.where(mean >= 0, mean, np.nan)  # undefined when negative
        out[window - 1:] = np.sqrt(mean) * np.sqrt(TRADING_DAYS_PER_YEAR) * 100
    return pd.Series(out, index=ohlc_df.index)


SPEC = MetricSpec(
    id="rogers_satchell_vol",
    name="Rogers-Satchell volatility",
    group="volatility",
    description="Annualized range-based volatility that is not inflated by a steady trend, in percent.",
    compute=compute,
    min_window=1,
    required_columns=("adjOpen", "adjHigh", "adjLow", "adjClose"),
    direction="risk",
    color="#CA8A04",
    value_format="pct",
    aliases=("rogers satchell", "rs"),
    uses_ohlc_range=True,
)
