"""Chaikin Money Flow. Raw metric only; ranking lives in core/percentiles.py."""

import numpy as np
import pandas as pd

from core.metrics.base import MetricSpec
from core.metrics.kit import non_negative, positive, safe_divide, to_series, window_apply


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """sum(CLV * volume) / sum(volume) over the window, CLV = ((C - L) - (H - C)) / (H - L)."""
    h, low, c = (positive(ohlc_df[name]) for name in ("adjHigh", "adjLow", "adjClose"))
    v = non_negative(ohlc_df["adjVolume"])
    flow = safe_divide((c - low) - (h - c), h - low) * v
    fn = lambda f, vol: safe_divide(f.sum(axis=1), vol.sum(axis=1))
    return to_series(window_apply([flow, np.where(np.isnan(flow), np.nan, v)], window, fn), ohlc_df.index)


SPEC = MetricSpec(
    id="chaikin_money_flow",
    name="Chaikin Money Flow",
    group="money_flow",
    description="Whether volume is piling in near the highs (positive, accumulation) or near the lows (negative, distribution) of each day's range, from -1 to 1.",
    compute=compute,
    min_window=1,
    required_columns=("adjOpen", "adjHigh", "adjLow", "adjClose", "adjVolume"),
    direction="good",
    color="#A3E635",
    value_format="ratio",
    anchor=0.0,
    aliases=("cmf", "chaikin", "accumulation distribution", "money flow", "accumulation"),
    uses_ohlc_range=True,
)
