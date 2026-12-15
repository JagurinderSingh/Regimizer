"""Bollinger %B. Raw metric only; ranking lives in core/percentiles.py."""

import numpy as np
import pandas as pd

from core.metrics.base import MetricSpec
from core.metrics.kit import positive, safe_divide, to_series, window_apply


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """(close - lower band) / (upper band - lower band), bands at the window's mean +/- 2 population standard deviations."""
    price = positive(ohlc_df["adjClose"])

    def fn(x: np.ndarray) -> np.ndarray:
        mean, sd = x.mean(axis=1), x.std(axis=1, ddof=0)
        return safe_divide(x[:, -1] - (mean - 2.0 * sd), 4.0 * sd)

    return to_series(window_apply(price, window, fn), ohlc_df.index)


SPEC = MetricSpec(
    id="bollinger_pct_b",
    name="Bollinger %B",
    group="trend_momentum",
    description="Where the price sits inside its Bollinger bands: 0 at the lower band, 1 at the upper band, beyond that outside them.",
    compute=compute,
    min_window=2,
    required_columns=("adjClose",),
    direction="neutral",
    color="#0EA5A4",
    value_format="ratio",
    anchor=0.5,
    aliases=("percent b", "%b", "band position", "bollinger position"),
)
