"""Corwin-Schultz high-low spread (%). Raw metric only; ranking lives in core/percentiles.py."""

import numpy as np
import pandas as pd

from core.metrics.base import MetricSpec
from core.metrics.kit import positive, shifted, to_series, window_apply

_K = 3.0 - 2.0 * np.sqrt(2.0)


def daily_spread(high: np.ndarray, low: np.ndarray) -> np.ndarray:
    """Two-day Corwin-Schultz spread estimate for each day t (using days t-1 and t), negatives set to 0."""
    prev_h, prev_l = shifted(high, 1), shifted(low, 1)
    beta = np.log(prev_h / prev_l) ** 2 + np.log(high / low) ** 2
    gamma = np.log(np.maximum(prev_h, high) / np.minimum(prev_l, low)) ** 2
    alpha = (np.sqrt(2.0 * beta) - np.sqrt(beta)) / _K - np.sqrt(gamma / _K)
    spread = 2.0 * (np.exp(alpha) - 1.0) / (1.0 + np.exp(alpha))
    return np.maximum(spread, 0.0)


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """Mean of the daily two-day spread estimates over the window, in percent."""
    h, low = positive(ohlc_df["adjHigh"]), positive(ohlc_df["adjLow"])
    return to_series(window_apply(daily_spread(h, low), window, lambda x: x.mean(axis=1) * 100.0), ohlc_df.index)


SPEC = MetricSpec(
    id="corwin_schultz_spread",
    name="Corwin-Schultz spread",
    group="volume_liquidity",
    description="Bid-ask spread implied by the daily high-low ranges, in percent. Needs no quote data.",
    compute=compute,
    min_window=1,
    required_columns=("adjOpen", "adjHigh", "adjLow", "adjClose"),
    direction="risk",
    color="#F472B6",
    value_format="pct",
    aliases=("corwin schultz", "high low spread", "cs spread", "implied spread"),
    uses_ohlc_range=True,
)
