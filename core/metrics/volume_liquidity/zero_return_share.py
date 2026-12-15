"""Share of days with no price change (%). Raw metric only; ranking lives in core/percentiles.py."""

import pandas as pd

from core.metrics.base import MetricSpec
from core.metrics.kit import positive, simple_returns, to_series, window_apply


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """Percentage of the window's days whose adjusted close did not change (a classic illiquidity sign)."""
    r = simple_returns(positive(ohlc_df["adjClose"]))
    return to_series(window_apply(r, window, lambda x: (x == 0).mean(axis=1) * 100.0), ohlc_df.index)


SPEC = MetricSpec(
    id="zero_return_share",
    name="Zero-return days",
    group="volume_liquidity",
    description="Percentage of days in the window on which the price closed unchanged. High values point to thin trading.",
    compute=compute,
    min_window=1,
    required_columns=("adjClose",),
    direction="risk",
    color="#F9A8D4",
    value_format="pct",
    aliases=("unchanged days", "stale price", "lesmond", "zero returns"),
)
