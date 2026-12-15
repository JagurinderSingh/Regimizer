"""Kappa 3 (third-order lower partial moment ratio) with a zero threshold. Raw metric only."""

import numpy as np
import pandas as pd

from core.metrics.base import MetricSpec
from core.metrics.kit import positive, safe_divide, simple_returns, to_series, window_apply


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """mean(r) / (mean(max(-r, 0)^3))^(1/3), per day (not annualized). Blank when the window has no losing day."""
    r = simple_returns(positive(ohlc_df["adjClose"]))
    fn = lambda x: safe_divide(x.mean(axis=1), np.cbrt((np.maximum(-x, 0.0) ** 3).mean(axis=1)))
    return to_series(window_apply(r, window, fn), ohlc_df.index)


SPEC = MetricSpec(
    id="kappa_3",
    name="Kappa 3",
    group="risk_adjusted",
    description="Average daily return per unit of downside risk, where big losses are punished more heavily than in Sortino.",
    compute=compute,
    min_window=2,
    required_columns=("adjClose",),
    direction="good",
    color="#16A34A",
    value_format="ratio",
    aliases=("kappa", "lower partial moment", "lpm3"),
)
