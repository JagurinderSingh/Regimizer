"""Conditional VaR (expected shortfall), 95% (positive loss, %). Raw metric only."""

import pandas as pd

from core.metrics.base import MetricSpec
from core.metrics.kit import expected_shortfall, positive, simple_returns, to_series, window_apply


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """-(mean of the returns at or below the 5th percentile), in percent."""
    r = simple_returns(positive(ohlc_df["adjClose"]))
    return to_series(window_apply(r, window, lambda x: expected_shortfall(x, 5)), ohlc_df.index)


SPEC = MetricSpec(
    id="cvar_95",
    name="CVaR 95% (expected shortfall)",
    group="tail_risk",
    description="The average loss on the worst 5% of days in the window, as a positive percentage.",
    compute=compute,
    min_window=2,
    required_columns=("adjClose",),
    direction="risk",
    color="#F87171",
    value_format="pct",
    aliases=("cvar", "expected shortfall", "es", "conditional value at risk", "average tail loss"),
)
