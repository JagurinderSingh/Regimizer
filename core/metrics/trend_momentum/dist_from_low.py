"""Distance above the window's lowest close (%). Raw metric only; ranking lives in core/percentiles.py."""

import pandas as pd

from core.metrics.base import MetricSpec
from core.metrics.kit import positive, to_series, window_apply


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """(close / lowest close of the window - 1) * 100; 0 means a new low, positive means above it."""
    price = positive(ohlc_df["adjClose"])
    return to_series(window_apply(price, window, lambda x: (x[:, -1] / x.min(axis=1) - 1.0) * 100.0), ohlc_df.index)


SPEC = MetricSpec(
    id="dist_from_low",
    name="Distance from window low",
    group="trend_momentum",
    description="How far today's close is above the lowest close of the window, in percent. A window of 252 gives the classic 52-week low distance.",
    compute=compute,
    min_window=2,
    required_columns=("adjClose",),
    direction="good",
    color="#14B8A6",
    value_format="pct",
    anchor=0.0,
    aliases=("52 week low", "off low", "new lows", "rebound from low", "proximity to low"),
)
