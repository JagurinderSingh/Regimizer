"""Hill tail index of the loss tail. Raw metric only; ranking lives in core/percentiles.py."""

import numpy as np
import pandas as pd

from core.metrics.base import MetricSpec
from core.metrics.kit import positive, simple_returns, to_series, window_apply

TAIL_SHARE = 0.10
MIN_TAIL_POINTS = 5


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """1 / mean(ln(L_i / L_(k+1))) over the k largest daily losses L, with k = max(5, 10% of the window)."""
    r = simple_returns(positive(ohlc_df["adjClose"]))
    k = max(MIN_TAIL_POINTS, int(TAIL_SHARE * window))

    def fn(x: np.ndarray) -> np.ndarray:
        losses = np.sort(np.where(x < 0, -x, 0.0), axis=1)[:, ::-1]  # largest loss first
        top, ref = losses[:, :k], losses[:, k]
        with np.errstate(divide="ignore", invalid="ignore"):
            gamma = np.log(top / ref[:, None]).mean(axis=1)
            alpha = 1.0 / gamma
        return np.where((ref > 0) & (gamma > 0), alpha, np.nan)

    if window <= k:
        return to_series(np.full(len(r), np.nan), ohlc_df.index)
    return to_series(window_apply(r, window, fn), ohlc_df.index)


SPEC = MetricSpec(
    id="hill_tail_index",
    name="Hill tail index (losses)",
    group="tail_risk",
    description="How quickly big losses thin out (Hill estimator on the worst 10% of days). Lower means fatter tails and more extreme losses.",
    compute=compute,
    min_window=50,
    required_columns=("adjClose",),
    direction="good",
    color="#E11D48",
    value_format="number",
    aliases=("hill", "tail index", "tail exponent", "power law", "fat tails"),
)
