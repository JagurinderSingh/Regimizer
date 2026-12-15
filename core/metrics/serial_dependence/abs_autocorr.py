"""Lag-1 autocorrelation of absolute returns. Raw metric only; ranking lives in core/percentiles.py."""

import numpy as np
import pandas as pd

from core.metrics.base import MetricSpec
from core.metrics.kit import lag_corr, positive, simple_returns, to_series, window_apply


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """Correlation of (abs(r_i), abs(r_(i-1))) over the window: how strongly big moves follow big moves."""
    r = simple_returns(positive(ohlc_df["adjClose"]))
    return to_series(window_apply(r, window, lambda x: lag_corr(np.abs(x), 1)), ohlc_df.index)


SPEC = MetricSpec(
    id="abs_autocorr",
    name="Absolute-return autocorrelation",
    group="serial_dependence",
    description="Whether big moves (up or down) tend to be followed by big moves. Positive means volatility comes in bursts.",
    compute=compute,
    min_window=3,
    required_columns=("adjClose",),
    direction="neutral",
    color="#C7D2FE",
    value_format="ratio",
    aliases=("volatility persistence", "absolute autocorrelation", "abs return autocorrelation"),
)
