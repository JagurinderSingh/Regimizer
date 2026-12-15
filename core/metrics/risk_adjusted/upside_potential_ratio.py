"""Upside potential ratio with a zero threshold. Raw metric only."""

import numpy as np
import pandas as pd

from core.metrics.base import MetricSpec
from core.metrics.kit import positive, safe_divide, simple_returns, to_series, window_apply


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """mean(max(r, 0)) / sqrt(mean(max(-r, 0)^2)). Blank when the window has no losing day."""
    r = simple_returns(positive(ohlc_df["adjClose"]))
    fn = lambda x: safe_divide(np.maximum(x, 0.0).mean(axis=1), np.sqrt((np.maximum(-x, 0.0) ** 2).mean(axis=1)))
    return to_series(window_apply(r, window, fn), ohlc_df.index)


SPEC = MetricSpec(
    id="upside_potential_ratio",
    name="Upside potential ratio",
    group="risk_adjusted",
    description="Average upside per day divided by downside deviation. Rewards gains and penalises only losses.",
    compute=compute,
    min_window=2,
    required_columns=("adjClose",),
    direction="good",
    color="#059669",
    value_format="ratio",
    aliases=("upr", "sortino van der meer", "upside potential"),
)
