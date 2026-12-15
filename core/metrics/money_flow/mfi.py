"""Money Flow Index. Raw metric only; ranking lives in core/percentiles.py."""

import numpy as np
import pandas as pd

from core.metrics.base import MetricSpec
from core.metrics.kit import non_negative, positive, shifted, to_series, window_apply


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """100 - 100 / (1 + positive money flow / negative money flow); money flow = typical price * volume, signed by the typical-price change."""
    h, low, c = (positive(ohlc_df[name]) for name in ("adjHigh", "adjLow", "adjClose"))
    typical = (h + low + c) / 3.0
    change = typical - shifted(typical, 1)
    flow = typical * non_negative(ohlc_df["adjVolume"])
    positive_flow = np.where(np.isnan(change) | np.isnan(flow), np.nan, np.where(change > 0, flow, 0.0))
    negative_flow = np.where(np.isnan(change) | np.isnan(flow), np.nan, np.where(change < 0, flow, 0.0))

    def fn(pos: np.ndarray, neg: np.ndarray) -> np.ndarray:
        up, down = pos.sum(axis=1), neg.sum(axis=1)
        with np.errstate(divide="ignore", invalid="ignore"):
            mfi = 100.0 - 100.0 / (1.0 + up / down)
        return np.where(down == 0, np.where(up > 0, 100.0, np.nan), mfi)

    return to_series(window_apply([positive_flow, negative_flow], window, fn), ohlc_df.index)


SPEC = MetricSpec(
    id="mfi",
    name="Money Flow Index (MFI)",
    group="money_flow",
    description="A volume-weighted RSI from 0 to 100: above 80 is often read as overbought, below 20 as oversold.",
    compute=compute,
    min_window=1,
    required_columns=("adjOpen", "adjHigh", "adjLow", "adjClose", "adjVolume"),
    direction="neutral",
    color="#4D7C0F",
    value_format="number",
    anchor=50.0,
    aliases=("mfi", "money flow index", "volume rsi", "volume weighted rsi"),
    uses_ohlc_range=True,
)
