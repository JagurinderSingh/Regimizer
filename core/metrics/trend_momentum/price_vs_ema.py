"""Price distance from its exponential moving average (%). Raw metric only."""

import pandas as pd

from core.metrics.base import MetricSpec
from core.metrics.kit import WARMUP_WINDOWS, blank_leading, ema, positive, to_series


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """(adjusted close / EMA - 1) * 100, with EMA span = window (alpha = 2 / (window + 1))."""
    price = positive(ohlc_df["adjClose"])
    value = (price / ema(price, window) - 1.0) * 100.0
    return to_series(blank_leading(value, WARMUP_WINDOWS * window), ohlc_df.index)


SPEC = MetricSpec(
    id="price_vs_ema",
    name="Price vs moving average (EMA)",
    group="trend_momentum",
    description="How far today's price sits above or below its exponential moving average (span = window), in percent. The first three windows are blank while it settles.",
    compute=compute,
    min_window=2,
    required_columns=("adjClose",),
    direction="neutral",
    color="#2DD4BF",
    value_format="pct",
    aliases=("ema", "exponential moving average", "ema distance"),
    window_local=False,
)
