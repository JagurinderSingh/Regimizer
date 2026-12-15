"""EWMA volatility (annualized, %). Raw metric only; ranking lives in core/percentiles.py."""

import numpy as np
import pandas as pd

from core.config import TRADING_DAYS_PER_YEAR
from core.metrics.base import MetricSpec
from core.metrics.kit import WARMUP_WINDOWS, blank_leading, ema, positive, simple_returns, to_series


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """sqrt of the exponentially weighted mean of r^2 (span = window, alpha = 2 / (window + 1)), annualized."""
    r = simple_returns(positive(ohlc_df["adjClose"]))
    variance = ema(r ** 2, window)
    vol = np.sqrt(variance) * np.sqrt(TRADING_DAYS_PER_YEAR) * 100.0
    return to_series(blank_leading(vol, WARMUP_WINDOWS * window), ohlc_df.index)


SPEC = MetricSpec(
    id="ewma_vol",
    name="EWMA volatility",
    group="volatility",
    description="Annualized volatility that weights recent days more than old ones (span = window), in percent. The first three windows are blank while it settles.",
    compute=compute,
    min_window=2,
    required_columns=("adjClose",),
    direction="risk",
    color="#FB923C",
    value_format="pct",
    aliases=("riskmetrics", "exponentially weighted volatility", "exponential volatility"),
    window_local=False,
)
