"""Conditional VaR (expected shortfall), 99% (positive loss, %). Raw metric only."""

import pandas as pd

from core.metrics.base import MetricSpec
from core.metrics.kit import expected_shortfall, positive, simple_returns, to_series, window_apply


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """-(mean of the returns at or below the 1st percentile), in percent."""
    r = simple_returns(positive(ohlc_df["adjClose"]))
    return to_series(window_apply(r, window, lambda x: expected_shortfall(x, 1)), ohlc_df.index)


SPEC = MetricSpec(
    id="cvar_99",
    name="CVaR 99% (expected shortfall)",
    group="tail_risk",
    description="The average loss on the worst 1% of days in the window, as a positive percentage.",
    compute=compute,
    min_window=2,
    required_columns=("adjClose",),
    direction="risk",
    color="#991B1B",
    value_format="pct",
    aliases=("cvar 99", "expected shortfall 99", "es 99"),
)
