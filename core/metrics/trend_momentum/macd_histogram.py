"""MACD histogram (fixed 12 / 26 / 9), as a percentage of price. Raw metric only."""

import pandas as pd

from core.metrics.base import MetricSpec
from core.metrics.kit import blank_leading, ema, positive, safe_divide, to_series

FAST, SLOW, SIGNAL = 12, 26, 9
WARMUP_ROWS = 3 * SLOW + SIGNAL  # three windows of the slowest average, plus the signal line


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """(MACD - signal) / adjusted close * 100, MACD = EMA12 - EMA26 and signal = EMA9 of MACD. Ignores `window`."""
    price = positive(ohlc_df["adjClose"])
    macd = ema(price, FAST) - ema(price, SLOW)
    histogram = macd - ema(macd, SIGNAL)
    return to_series(blank_leading(safe_divide(histogram, price) * 100.0, WARMUP_ROWS), ohlc_df.index)


SPEC = MetricSpec(
    id="macd_histogram",
    name="MACD histogram (12/26/9)",
    group="trend_momentum",
    description="The gap between the MACD line and its 9-day signal line, as a percentage of price. Positive means momentum is building, negative means it is fading. Fixed 12/26/9; the first 87 days are blank while it settles.",
    compute=compute,
    min_window=SLOW + SIGNAL,
    required_columns=("adjClose",),
    direction="good",
    color="#0D9488",
    value_format="pct",
    anchor=0.0,
    aliases=("macd", "moving average convergence divergence", "momentum histogram", "signal line"),
    window_independent=True,
    fixed_label="fixed 12/26/9",
    raw_column="macd_histogram_12_26_9_pct",
    percentile_column="macd_histogram_12_26_9_percentile",
    window_local=False,
)
