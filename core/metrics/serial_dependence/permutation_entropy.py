"""Permutation entropy of daily returns (order 3). Raw metric only; ranking lives in core/percentiles.py."""

import numpy as np
import pandas as pd

from core.metrics.base import MetricSpec
from core.metrics.kit import positive, simple_returns, to_series, window_apply

PATTERNS = 6  # 3! orderings of three consecutive values


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """Shannon entropy of the ordering patterns of consecutive return triples, divided by ln(6) (0 to 1)."""
    r = simple_returns(positive(ohlc_df["adjClose"]))

    def fn(x: np.ndarray) -> np.ndarray:
        a, b, c = x[:, :-2], x[:, 1:-1], x[:, 2:]
        # Ties keep their time order (a stable sort), so each triple maps to exactly one of 6 patterns.
        code = (a <= b) * 4 + (b <= c) * 2 + (a <= c)
        counts = np.stack([(code == v).sum(axis=1) for v in range(8)], axis=1).astype("float64")
        p = counts / counts.sum(axis=1, keepdims=True)
        with np.errstate(divide="ignore", invalid="ignore"):
            entropy = -np.where(p > 0, p * np.log(p), 0.0).sum(axis=1)
        return entropy / np.log(PATTERNS)

    return to_series(window_apply(r, window, fn), ohlc_df.index)


SPEC = MetricSpec(
    id="permutation_entropy",
    name="Permutation entropy",
    group="serial_dependence",
    description="How unpredictable the up-down ordering of consecutive returns is. 1 is completely random, lower means more repeating structure.",
    compute=compute,
    min_window=4,
    required_columns=("adjClose",),
    direction="neutral",
    color="#A78BFA",
    value_format="ratio",
    anchor=1.0,
    aliases=("entropy", "randomness", "ordinal patterns", "complexity"),
)
