"""STARR (stable tail-adjusted return ratio). Raw metric only; ranking lives in core/percentiles.py."""

import numpy as np
import pandas as pd

from core.metrics.base import MetricSpec
from core.metrics.kit import positive, safe_divide, simple_returns, to_series, window_apply


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """mean(r) / CVaR 95% (as a positive daily loss), per day. Blank when the worst 5% of days had no loss."""
    r = simple_returns(positive(ohlc_df["adjClose"]))

    def fn(x: np.ndarray) -> np.ndarray:
        tail = x <= np.percentile(x, 5, axis=1)[:, None]
        cvar = -(np.where(tail, x, 0.0).sum(axis=1) / tail.sum(axis=1))
        return safe_divide(x.mean(axis=1), np.where(cvar > 0, cvar, np.nan))

    return to_series(window_apply(r, window, fn), ohlc_df.index)


SPEC = MetricSpec(
    id="starr",
    name="STARR ratio",
    group="risk_adjusted",
    description="Average daily return divided by the average loss on the worst 5% of days (CVaR). A tail-risk version of Sharpe.",
    compute=compute,
    min_window=2,
    required_columns=("adjClose",),
    direction="good",
    color="#6EE7B7",
    value_format="ratio",
    aliases=("starr", "stable tail adjusted return", "return over cvar"),
)
