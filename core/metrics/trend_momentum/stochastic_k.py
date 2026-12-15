"""Stochastic %K. Raw metric only; ranking lives in core/percentiles.py."""

import numpy as np
import pandas as pd

from core.metrics.base import MetricSpec
from core.metrics.kit import positive, safe_divide, to_series, window_apply


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """100 * (close - lowest low) / (highest high - lowest low) over the window."""
    h, low, c = (positive(ohlc_df[name]) for name in ("adjHigh", "adjLow", "adjClose"))

    def fn(hh: np.ndarray, ll: np.ndarray, cc: np.ndarray) -> np.ndarray:
        lowest, highest = ll.min(axis=1), hh.max(axis=1)
        return 100.0 * safe_divide(cc[:, -1] - lowest, highest - lowest)

    return to_series(window_apply([h, low, c], window, fn), ohlc_df.index)


SPEC = MetricSpec(
    id="stochastic_k",
    name="Stochastic oscillator (%K)",
    group="trend_momentum",
    description="Where today's close sits between the window's lowest low (0) and highest high (100).",
    compute=compute,
    min_window=1,
    required_columns=("adjOpen", "adjHigh", "adjLow", "adjClose"),
    direction="neutral",
    color="#14B8A6",
    value_format="number",
    anchor=50.0,
    aliases=("stochastic", "stoch", "%k", "range position"),
    uses_ohlc_range=True,
)
