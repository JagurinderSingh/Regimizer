"""Commodity Channel Index. Raw metric only; ranking lives in core/percentiles.py."""

import numpy as np
import pandas as pd

from core.metrics.base import MetricSpec
from core.metrics.kit import positive, safe_divide, to_series, window_apply


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """(typical price - its average) / (0.015 * mean absolute deviation), typical price = (H + L + C) / 3."""
    h, low, c = (positive(ohlc_df[name]) for name in ("adjHigh", "adjLow", "adjClose"))
    typical = (h + low + c) / 3.0

    def fn(x: np.ndarray) -> np.ndarray:
        mean = x.mean(axis=1)
        mad = np.abs(x - mean[:, None]).mean(axis=1)
        return safe_divide(x[:, -1] - mean, 0.015 * mad)

    return to_series(window_apply(typical, window, fn), ohlc_df.index)


SPEC = MetricSpec(
    id="cci",
    name="Commodity Channel Index (CCI)",
    group="trend_momentum",
    description="How far the typical price is from its average, in units of typical deviation. Beyond ±100 is often read as a strong move.",
    compute=compute,
    min_window=2,
    required_columns=("adjOpen", "adjHigh", "adjLow", "adjClose"),
    direction="neutral",
    color="#0F766E",
    value_format="number",
    anchor=0.0,
    aliases=("cci", "commodity channel", "channel index"),
    uses_ohlc_range=True,
)
