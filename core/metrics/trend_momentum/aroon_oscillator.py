"""Aroon oscillator. Raw metric only; ranking lives in core/percentiles.py."""

import numpy as np
import pandas as pd

from core.metrics.base import MetricSpec
from core.metrics.kit import positive, to_series, window_apply


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """Aroon Up - Aroon Down, each 100 * (window - days since the high / low) / window over the last window + 1 days."""
    h, low = positive(ohlc_df["adjHigh"]), positive(ohlc_df["adjLow"])

    def fn(hh: np.ndarray, ll: np.ndarray) -> np.ndarray:
        since_high = np.argmax(hh[:, ::-1], axis=1)  # most recent high when it is repeated
        since_low = np.argmin(ll[:, ::-1], axis=1)
        return 100.0 * (since_low - since_high) / window

    return to_series(window_apply([h, low], window + 1, fn), ohlc_df.index)


SPEC = MetricSpec(
    id="aroon_oscillator",
    name="Aroon oscillator",
    group="trend_momentum",
    description="How recently the window's high was set compared with its low, from -100 to 100. Positive means the high is fresher.",
    compute=compute,
    min_window=2,
    required_columns=("adjOpen", "adjHigh", "adjLow", "adjClose"),
    direction="good",
    color="#99F6E4",
    value_format="number",
    anchor=0.0,
    aliases=("aroon", "aroon up", "aroon down", "time since high", "trend age"),
    uses_ohlc_range=True,
)
