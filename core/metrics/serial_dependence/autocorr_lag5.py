"""Lag-5 autocorrelation of daily returns. Raw metric only; ranking lives in core/percentiles.py."""

import pandas as pd

from core.metrics.base import MetricSpec
from core.metrics.kit import lag_corr, positive, simple_returns, to_series, window_apply

LAG = 5


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """Correlation of (r_i, r_(i-5)) over the window's pairs."""
    r = simple_returns(positive(ohlc_df["adjClose"]))
    return to_series(window_apply(r, window, lambda x: lag_corr(x, LAG)), ohlc_df.index)


SPEC = MetricSpec(
    id="autocorr_lag5",
    name="Lag-5 autocorrelation",
    group="serial_dependence",
    description="Whether a day's return tends to repeat (positive) or reverse (negative) the return five days earlier.",
    compute=compute,
    min_window=7,
    required_columns=("adjClose",),
    direction="neutral",
    color="#818CF8",
    value_format="ratio",
    aliases=('lag5', 'weekly autocorrelation', 'five day autocorrelation'),
)
