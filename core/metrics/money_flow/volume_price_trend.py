"""Volume-price trend, as a volume-weighted mean return (%). Raw metric only."""

import numpy as np
import pandas as pd

from core.metrics.base import MetricSpec
from core.metrics.kit import non_negative, positive, safe_divide, simple_returns, to_series, window_apply


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """sum(volume * return) / sum(volume) over the window, in percent: the window's change in VPT scaled by volume."""
    r = simple_returns(positive(ohlc_df["adjClose"]))
    v = non_negative(ohlc_df["adjVolume"])
    flow = r * v
    fn = lambda f, vol: safe_divide(f.sum(axis=1), vol.sum(axis=1)) * 100.0
    return to_series(window_apply([flow, np.where(np.isnan(flow), np.nan, v)], window, fn), ohlc_df.index)


SPEC = MetricSpec(
    id="volume_price_trend",
    name="Volume-price trend (net)",
    group="money_flow",
    description="Average daily return weighted by each day's volume, in percent. Positive when heavy-volume days were the up days.",
    compute=compute,
    min_window=1,
    required_columns=("adjClose", "adjVolume"),
    direction="good",
    color="#65A30D",
    value_format="pct",
    anchor=0.0,
    aliases=("vpt", "volume price trend", "volume weighted return", "volume trend"),
)
