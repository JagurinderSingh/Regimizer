"""Rachev ratio (5% tails). Raw metric only; ranking lives in core/percentiles.py."""

import numpy as np
import pandas as pd

from core.metrics.base import MetricSpec
from core.metrics.kit import positive, safe_divide, simple_returns, to_series, window_apply


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """mean of the returns at or above the 95th percentile / -(mean of the returns at or below the 5th)."""
    r = simple_returns(positive(ohlc_df["adjClose"]))

    def fn(x: np.ndarray) -> np.ndarray:
        q_hi, q_lo = np.percentile(x, [95, 5], axis=1)
        hi, lo = x >= q_hi[:, None], x <= q_lo[:, None]
        upper = np.where(hi, x, 0.0).sum(axis=1) / hi.sum(axis=1)
        lower = np.where(lo, x, 0.0).sum(axis=1) / lo.sum(axis=1)
        return safe_divide(upper, np.where(lower < 0, -lower, np.nan))

    return to_series(window_apply(r, window, fn), ohlc_df.index)


SPEC = MetricSpec(
    id="rachev",
    name="Rachev ratio",
    group="risk_adjusted",
    description="Average of the best 5% of days divided by the average loss of the worst 5%. Above 1 means big wins outweigh big losses.",
    compute=compute,
    min_window=2,
    required_columns=("adjClose",),
    direction="good",
    color="#86EFAC",
    value_format="ratio",
    anchor=1.0,
    aliases=("rachev", "tail gain over tail loss"),
)
