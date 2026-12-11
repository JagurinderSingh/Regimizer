"""Runs test Z score. Raw metric only; ranking lives in core/percentiles.py."""

import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view

from core.metrics.base import MetricSpec


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """Wald-Wolfowitz Z of the up/down sequence in the window."""
    price = ohlc_df["adjClose"].astype("float64")
    price = price.where((price > 0) & (price < np.inf))  # bad prices stay blank
    r = (price / price.shift(1) - 1).to_numpy()
    out = np.full(len(r), np.nan)
    if len(r) >= window:
        w = sliding_window_view(r, window)  # row i holds only returns up to its own date
        complete = ~np.isnan(w).any(axis=1)
        x = w[complete]
        values = np.full(len(w), np.nan)
        sign = np.sign(x)  # +1 up, -1 down; unchanged days (0) are left out of the sequence
        position = np.where(sign != 0, np.arange(window), 0)
        # carry the last up/down sign across unchanged days, so they neither start nor break a streak
        carried = np.take_along_axis(sign, np.maximum.accumulate(position, axis=1), axis=1)
        switches = (carried[:, 1:] != carried[:, :-1]) & (carried[:, :-1] != 0)
        runs = switches.sum(axis=1) + 1
        up = (sign > 0).sum(axis=1).astype(float)
        down = (sign < 0).sum(axis=1).astype(float)
        n = up + down
        product = 2 * up * down
        with np.errstate(divide="ignore", invalid="ignore"):
            mean = product / n + 1
            variance = product * (product - n) / (n ** 2 * (n - 1))
            z = (runs - mean) / np.sqrt(variance)
        values[complete] = np.where((up > 0) & (down > 0) & (variance > 0), z, np.nan)
        out[window - 1:] = values
    return pd.Series(out, index=ohlc_df.index)


SPEC = MetricSpec(
    id="runs_test_z",
    name="Runs test Z",
    group="serial_dependence",
    description="Negative means longer up or down streaks than chance would give; positive means more switching. Moves in steps.",
    compute=compute,
    min_window=2,
    required_columns=("adjClose",),
    direction="neutral",
    color="#4F46E5",
    value_format="number",
    aliases=("runs", "wald wolfowitz", "streaks"),
)
