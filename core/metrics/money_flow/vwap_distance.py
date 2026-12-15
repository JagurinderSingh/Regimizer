"""Distance from the rolling VWAP (%). Raw metric only; ranking lives in core/percentiles.py."""

import numpy as np
import pandas as pd

from core.metrics.base import MetricSpec
from core.metrics.kit import non_negative, positive, safe_divide, to_series, window_apply


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """(close / VWAP - 1) * 100, VWAP = sum(typical price * volume) / sum(volume) over the window."""
    h, low, c = (positive(ohlc_df[name]) for name in ("adjHigh", "adjLow", "adjClose"))
    typical, v = (h + low + c) / 3.0, non_negative(ohlc_df["adjVolume"])
    traded = typical * v

    def fn(t: np.ndarray, vol: np.ndarray, close: np.ndarray) -> np.ndarray:
        vwap = safe_divide(t.sum(axis=1), vol.sum(axis=1))
        return (close[:, -1] / vwap - 1.0) * 100.0

    return to_series(window_apply([traded, np.where(np.isnan(traded), np.nan, v), c], window, fn), ohlc_df.index)


SPEC = MetricSpec(
    id="vwap_distance",
    name="Distance from rolling VWAP",
    group="money_flow",
    description="How far today's close is above or below the volume-weighted average price of the window, in percent.",
    compute=compute,
    min_window=1,
    required_columns=("adjOpen", "adjHigh", "adjLow", "adjClose", "adjVolume"),
    direction="neutral",
    color="#84CC16",
    value_format="pct",
    anchor=0.0,
    aliases=("vwap", "volume weighted average price", "anchored vwap", "fair value"),
    uses_ohlc_range=True,
)
