"""The single point-in-time percentile engine. Nothing else in the project ranks values.

A percentile at date t ranks the raw value at t against the raw values up to and including
t, and never against anything later. With the default tie handling ("average") it equals
``Series.expanding().rank(pct=True) * 100``.
"""

from __future__ import annotations

import numbers
from bisect import bisect_left, bisect_right, insort
from dataclasses import dataclass

import numpy as np
import pandas as pd

from core.config import PERCENTILE_MIN_HISTORY


@dataclass(frozen=True)
class RankPolicy:
    """How far back a value is ranked.

    lookback=None  -> expanding: rank against the whole history up to today.
    lookback=N     -> trailing: rank against the last N rows (including today), for metrics
                      that drift over time (volume, dollar volume, spreads).
    """

    lookback: int | None = None

    def __post_init__(self) -> None:
        if self.lookback is not None:
            if isinstance(self.lookback, bool) or not isinstance(self.lookback, numbers.Integral):
                raise ValueError("lookback must be None or a positive integer.")
            if self.lookback < 1:
                raise ValueError("lookback must be None or a positive integer.")

    @property
    def kind(self) -> str:
        return "expanding" if self.lookback is None else "trailing"


EXPANDING = RankPolicy()


def _positive_int(value: object, name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, numbers.Integral) or value < 1:
        raise ValueError(f"{name} must be a positive integer.")
    return int(value)


def point_in_time_percentile(
    raw: pd.Series,
    policy: RankPolicy = EXPANDING,
    min_history: int = PERCENTILE_MIN_HISTORY,
) -> pd.Series:
    """Percentile (0-100] of each value against its own past, using only data up to that row.

    * NaN and +/-inf raw values give a NaN percentile and are never added to the history.
    * Ties use the average rank (the same rule as pandas' rank(method='average')).
    * min_history is the number of valid values (including today's) needed before a
      percentile is shown; earlier rows are NaN.
    * The result has the same index as ``raw`` and is float64.
    """
    if not isinstance(raw, pd.Series):
        raise TypeError("raw must be a pandas Series.")
    if not isinstance(policy, RankPolicy):
        raise TypeError("policy must be a RankPolicy.")
    min_history = _positive_int(min_history, "min_history")

    values = pd.to_numeric(raw, errors="coerce").to_numpy(dtype=float)
    n = len(values)
    out = np.full(n, np.nan, dtype=float)
    finite = np.isfinite(values)

    lookback = policy.lookback
    history: list[float] = []  # sorted valid values currently inside the window

    for i in range(n):
        if lookback is not None and i >= lookback:
            leaving = values[i - lookback]  # row that just fell out of the window
            if finite[i - lookback]:
                del history[bisect_left(history, leaving)]

        if not finite[i]:
            continue

        x = values[i]
        insort(history, x)
        count = len(history)
        if count < min_history:
            continue

        lo = bisect_left(history, x)
        hi = bisect_right(history, x)
        average_rank = lo + (hi - lo + 1) / 2.0  # ranks lo+1 .. hi, averaged
        out[i] = average_rank / count * 100.0

    return pd.Series(out, index=raw.index, dtype="float64")
