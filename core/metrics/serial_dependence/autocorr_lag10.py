"""Lag-10 autocorrelation of daily returns. Raw metric only; ranking lives in core/percentiles.py."""

import pandas as pd

from core.metrics.base import MetricSpec
from core.metrics.kit import lag_corr, positive, simple_returns, to_series, window_apply

LAG = 10


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """Correlation of (r_i, r_(i-10)) over the window's pairs."""
    r = simple_returns(positive(ohlc_df["adjClose"]))
    return to_series(window_apply(r, window, lambda x: lag_corr(x, LAG)), ohlc_df.index)


SPEC = MetricSpec(
    id="autocorr_lag10",
    name="Lag-10 autocorrelation",
    group="serial_dependence",
    description="Whether a day's return tends to repeat (positive) or reverse (negative) the return ten days earlier.",
    compute=compute,
    min_window=12,
    required_columns=("adjClose",),
    direction="neutral",
    color="#A5B4FC",
    value_format="ratio",
    aliases=('lag10', 'two week autocorrelation', 'ten day autocorrelation'),
)
