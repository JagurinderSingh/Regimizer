"""Parametric (normal) Value at Risk, 95% (positive loss, %). Raw metric only."""

import pandas as pd

from core.metrics.base import MetricSpec
from core.metrics.kit import Z_05, positive, simple_returns, to_series, window_apply


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """-(mean + z * std) with z = -1.6449 and the sample std, in percent."""
    r = simple_returns(positive(ohlc_df["adjClose"]))
    fn = lambda x: -(x.mean(axis=1) + Z_05 * x.std(axis=1, ddof=1)) * 100.0
    return to_series(window_apply(r, window, fn), ohlc_df.index)


SPEC = MetricSpec(
    id="parametric_var_95",
    name="Value at Risk 95% (normal)",
    group="tail_risk",
    description="The 5%-worst-day loss implied by the window's average and volatility, assuming a bell curve. Positive percentage.",
    compute=compute,
    min_window=2,
    required_columns=("adjClose",),
    direction="risk",
    color="#FCA5A5",
    value_format="pct",
    aliases=("gaussian var", "normal var", "variance-covariance var", "parametric var"),
)
