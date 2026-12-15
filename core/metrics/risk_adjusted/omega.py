"""Omega ratio with a zero threshold. Raw metric only; ranking lives in core/percentiles.py."""

import numpy as np
import pandas as pd

from core.metrics.base import MetricSpec
from core.metrics.kit import positive, safe_divide, simple_returns, to_series, window_apply


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """sum(max(r, 0)) / sum(max(-r, 0)). Blank when the window has no losing day."""
    r = simple_returns(positive(ohlc_df["adjClose"]))
    fn = lambda x: safe_divide(np.maximum(x, 0.0).sum(axis=1), np.maximum(-x, 0.0).sum(axis=1))
    return to_series(window_apply(r, window, fn), ohlc_df.index)


SPEC = MetricSpec(
    id="omega",
    name="Omega ratio",
    group="risk_adjusted",
    description="Total gains divided by total losses over the window. Above 1 means the gains outweighed the losses.",
    compute=compute,
    min_window=2,
    required_columns=("adjClose",),
    direction="good",
    color="#4ADE80",
    value_format="ratio",
    anchor=1.0,
    aliases=("omega", "gains over losses", "profit factor"),
)
