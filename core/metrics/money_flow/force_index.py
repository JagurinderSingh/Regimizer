"""Force Index, scaled by dollar volume (%). Raw metric only; ranking lives in core/percentiles.py."""

import numpy as np
import pandas as pd

from core.metrics.base import MetricSpec
from core.metrics.kit import WARMUP_WINDOWS, blank_leading, ema, non_negative, positive, safe_divide, shifted, to_series


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """EMA(price change * volume) / EMA(price * volume) * 100, both with span = window."""
    c, v = positive(ohlc_df["adjClose"]), non_negative(ohlc_df["adjVolume"])
    force = (c - shifted(c, 1)) * v
    dollars = np.where(np.isnan(force), np.nan, c * v)  # same rows as `force`, so both averages start together
    value = safe_divide(ema(force, window), ema(dollars, window)) * 100.0
    return to_series(blank_leading(value, WARMUP_WINDOWS * window), ohlc_df.index)


SPEC = MetricSpec(
    id="force_index",
    name="Force Index (% of dollar volume)",
    group="money_flow",
    description="Elder's Force Index (price change times volume, smoothed) divided by smoothed dollar volume so years are comparable. Positive means buyers are in control. The first three windows are blank while it settles.",
    compute=compute,
    min_window=1,
    required_columns=("adjClose", "adjVolume"),
    direction="good",
    color="#BEF264",
    value_format="pct",
    anchor=0.0,
    aliases=("force index", "elder", "buying force", "price volume force"),
    window_local=False,
)
