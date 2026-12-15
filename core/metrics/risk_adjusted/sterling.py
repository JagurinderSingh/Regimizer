"""Sterling ratio over the window. Raw metric only; ranking lives in core/percentiles.py."""

import numpy as np
import pandas as pd

from core.metrics.base import MetricSpec
from core.metrics.kit import positive, to_series, window_apply


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """Window return (%) / (max drawdown (%) + 10), the classic Sterling denominator."""
    price = positive(ohlc_df["adjClose"])

    def fn(x: np.ndarray) -> np.ndarray:
        growth = (x[:, -1] / x[:, 0] - 1.0) * 100.0
        depth = (1.0 - x / np.maximum.accumulate(x, axis=1)).max(axis=1) * 100.0
        return growth / (depth + 10.0)

    # `window` returns span `window + 1` prices, as in Calmar.
    return to_series(window_apply(price, window + 1, fn), ohlc_df.index)


SPEC = MetricSpec(
    id="sterling",
    name="Sterling ratio",
    group="risk_adjusted",
    description="The window's return divided by its deepest drawdown plus 10 percentage points, so a tiny drawdown cannot inflate it.",
    compute=compute,
    min_window=1,
    required_columns=("adjClose",),
    direction="good",
    color="#34D399",
    value_format="ratio",
    aliases=("sterling",),
)
