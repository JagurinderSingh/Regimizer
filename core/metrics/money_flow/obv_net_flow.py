"""On-balance volume, as the share of volume that was net buying (-1 to 1). Raw metric only."""

import numpy as np
import pandas as pd

from core.metrics.base import MetricSpec
from core.metrics.kit import non_negative, positive, safe_divide, shifted, to_series, window_apply


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """sum(sign(close change) * volume) / sum(volume) over the window: the window's change in OBV, scaled by its volume."""
    c, v = positive(ohlc_df["adjClose"]), non_negative(ohlc_df["adjVolume"])
    signed = np.sign(c - shifted(c, 1)) * v
    fn = lambda s, vol: safe_divide(s.sum(axis=1), vol.sum(axis=1))
    return to_series(window_apply([signed, np.where(np.isnan(signed), np.nan, v)], window, fn), ohlc_df.index)


SPEC = MetricSpec(
    id="obv_net_flow",
    name="On-balance volume (net flow)",
    group="money_flow",
    description="Share of the window's volume that traded on up days minus down days, from -1 (all selling) to 1 (all buying). The change in on-balance volume, scaled by volume.",
    compute=compute,
    min_window=1,
    required_columns=("adjClose", "adjVolume"),
    direction="good",
    color="#84CC16",
    value_format="ratio",
    anchor=0.0,
    aliases=("obv", "on balance volume", "net volume", "buying pressure", "volume flow"),
)
