"""Rolling N-day return (%). Raw metric only; ranking lives in core/percentiles.py."""

import pandas as pd

from core.metrics.base import MetricSpec


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """Percent change of adjClose over `window` rows: (P_t / P_{t-window} - 1) * 100."""
    price = ohlc_df["adjClose"]
    return (price / price.shift(window) - 1) * 100


SPEC = MetricSpec(
    id="rolling_return",
    name="Rolling return",
    group="return_distribution",
    description="Dividend- and split-adjusted price change over the rolling window, in percent.",
    compute=compute,
    min_window=1,
    required_columns=("adjClose",),
    direction="good",
    color="#0EA5E9",
    value_format="pct",
    aliases=("return", "momentum", "rate of change", "roc"),
    raw_column="rolling_{window}d_return_pct",
    percentile_column="rolling_{window}d_return_percentile",
)
