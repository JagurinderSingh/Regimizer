"""Small numeric building blocks shared by the metric files.

Everything here is pure numpy. A "window" ending at row i holds rows i-window+1 .. i, so no value
ever reads a later row. A window that contains a missing value gives a missing result.
"""

from __future__ import annotations

from typing import Callable, Sequence

import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view

WARMUP_WINDOWS = 3  # recursive indicators: the first three windows are blank


def positive(series: pd.Series) -> np.ndarray:
    """float array where prices that are missing, zero, negative or infinite become NaN."""
    s = series.astype("float64")
    return s.where((s > 0) & (s < np.inf)).to_numpy()


def non_negative(series: pd.Series) -> np.ndarray:
    """float array for volumes: zero is a real value, negative / missing / infinite become NaN."""
    s = series.astype("float64")
    return s.where((s >= 0) & (s < np.inf)).to_numpy()


def simple_returns(prices: np.ndarray) -> np.ndarray:
    """P_t / P_(t-1) - 1; the first value (and any value next to a bad price) is NaN."""
    out = np.full(len(prices), np.nan)
    if len(prices) > 1:
        out[1:] = prices[1:] / prices[:-1] - 1
    return out


def log_returns(prices: np.ndarray) -> np.ndarray:
    out = np.full(len(prices), np.nan)
    if len(prices) > 1:
        out[1:] = np.log(prices[1:] / prices[:-1])
    return out


def shifted(values: np.ndarray, k: int = 1) -> np.ndarray:
    """values[t - k] aligned to row t (NaN for the first k rows)."""
    out = np.full(len(values), np.nan)
    if k < len(values):
        out[k:] = values[:-k] if k else values
    return out


def window_apply(
    arrays: Sequence[np.ndarray] | np.ndarray,
    window: int,
    fn: Callable[..., np.ndarray],
) -> np.ndarray:
    """Apply `fn` to every complete trailing window; returns one value per row.

    `arrays` is one 1-D array or several of the same length. `fn` receives one (m, window) array per
    input (only windows with no NaN in any input) and returns an (m,) array. Row i of the output
    describes the window that ends at row i; rows without a complete window are NaN.
    """
    if isinstance(arrays, np.ndarray):
        arrays = [arrays]
    n = len(arrays[0])
    out = np.full(n, np.nan)
    if window < 1 or n < window:
        return out
    views = [sliding_window_view(np.asarray(a, dtype="float64"), window) for a in arrays]
    complete = np.ones(len(views[0]), dtype=bool)
    for v in views:
        complete &= ~np.isnan(v).any(axis=1)
    if not complete.any():
        return out
    result = np.asarray(fn(*[v[complete] for v in views]), dtype="float64")
    values = np.full(len(complete), np.nan)
    values[complete] = result
    out[window - 1:] = values
    return out


def varies(x: np.ndarray) -> np.ndarray:
    """True for each row (window) whose values are not all equal; spread statistics are undefined otherwise."""
    return np.ptp(x, axis=1) > 0


def blank_leading(values: np.ndarray, rows: int) -> np.ndarray:
    """Copy with the first `rows` entries set to NaN (warm-up of a recursive indicator)."""
    out = np.array(values, dtype="float64", copy=True)
    out[: max(0, int(rows))] = np.nan
    return out


def safe_divide(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """a / b with 0 or NaN denominators giving NaN (never inf)."""
    a = np.asarray(a, dtype="float64")
    b = np.asarray(b, dtype="float64")
    with np.errstate(all="ignore"):
        out = a / b
    return np.where((b != 0) & np.isfinite(out), out, np.nan)


def ema(values: np.ndarray, span: float) -> np.ndarray:
    """Exponential moving average, alpha = 2 / (span + 1), seeded with the first valid value.

    A missing value gives a missing output at that row; the average carries on from the last valid
    value afterwards. This is the usual 'adjust=False' EMA.
    """
    alpha = 2.0 / (span + 1.0)
    out = np.full(len(values), np.nan)
    state = np.nan
    for i, x in enumerate(values):
        if np.isnan(x):
            continue
        state = x if np.isnan(state) else state + alpha * (x - state)
        out[i] = state
    return out


def wilder(values: np.ndarray, period: int) -> np.ndarray:
    """Wilder smoothing: seeded with the mean of the first `period` valid values, then
    s = (s * (period - 1) + x) / period. Missing values give missing outputs and are skipped.
    """
    out = np.full(len(values), np.nan)
    seed: list[float] = []
    state = np.nan
    for i, x in enumerate(values):
        if np.isnan(x):
            continue
        if np.isnan(state):
            seed.append(x)
            if len(seed) == period:
                state = float(np.mean(seed))
                out[i] = state
        else:
            state = (state * (period - 1) + x) / period
            out[i] = state
    return out


def to_series(values: np.ndarray, index: pd.Index) -> pd.Series:
    return pd.Series(values, index=index, dtype="float64")


def true_range(high: np.ndarray, low: np.ndarray, close: np.ndarray) -> np.ndarray:
    """max(H - L, abs(H - previous close), abs(L - previous close)); NaN when any input is missing (first row too)."""
    prev = shifted(close, 1)
    return np.maximum.reduce([high - low, np.abs(high - prev), np.abs(low - prev)])


def sample_skew(x: np.ndarray) -> np.ndarray:
    """Adjusted Fisher-Pearson sample skewness per row (the pandas .skew() formula); NaN if undefined."""
    n = x.shape[1]
    d = x - x.mean(axis=1, keepdims=True)
    m2, m3 = (d ** 2).mean(axis=1), (d ** 3).mean(axis=1)
    if n < 3:
        return np.full(len(x), np.nan)
    with np.errstate(divide="ignore", invalid="ignore"):
        out = np.sqrt(n * (n - 1)) / (n - 2) * m3 / m2 ** 1.5
    return np.where(varies(x), out, np.nan)


def sample_excess_kurt(x: np.ndarray) -> np.ndarray:
    """Adjusted sample excess kurtosis per row (the pandas .kurt() formula); NaN if undefined."""
    n = x.shape[1]
    d = x - x.mean(axis=1, keepdims=True)
    m2, m4 = (d ** 2).mean(axis=1), (d ** 4).mean(axis=1)
    if n < 4:
        return np.full(len(x), np.nan)
    with np.errstate(divide="ignore", invalid="ignore"):
        g2 = m4 / m2 ** 2 - 3.0
        out = (n - 1) / ((n - 2) * (n - 3)) * ((n + 1) * g2 + 6.0)
    return np.where(varies(x), out, np.nan)


Z_05 = -1.6448536269514722  # standard normal 5th percentile (scipy.stats.norm.ppf(0.05))


def expected_shortfall(x: np.ndarray, pct: float) -> np.ndarray:
    """-(mean of the values at or below the `pct`-th percentile) * 100 per row (a positive loss in percent)."""
    q = np.percentile(x, pct, axis=1)
    tail = x <= q[:, None]
    return -(np.where(tail, x, 0.0).sum(axis=1) / tail.sum(axis=1)) * 100.0


def lag_corr(x: np.ndarray, lag: int) -> np.ndarray:
    """Pearson correlation of each row with itself `lag` steps earlier, over the window's pairs; NaN if undefined."""
    now, before = x[:, lag:], x[:, :-lag]
    a = now - now.mean(axis=1, keepdims=True)
    b = before - before.mean(axis=1, keepdims=True)
    ok = (np.ptp(now, axis=1) > 0) & (np.ptp(before, axis=1) > 0)
    with np.errstate(divide="ignore", invalid="ignore"):
        corr = (a * b).sum(axis=1) / np.sqrt((a ** 2).sum(axis=1) * (b ** 2).sum(axis=1))
    return np.where(ok, np.clip(corr, -1.0, 1.0), np.nan)


def ols_slope(x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """Least-squares slope of each row of y (m, k) on the shared x (k,), ignoring NaN entries; NaN if under 2 points."""
    valid = ~np.isnan(y)
    n = valid.sum(axis=1)
    xv = np.where(valid, x[None, :], 0.0)
    yv = np.where(valid, y, 0.0)
    sx, sy = xv.sum(axis=1), yv.sum(axis=1)
    sxy, sxx = (xv * yv).sum(axis=1), (xv ** 2).sum(axis=1)
    with np.errstate(divide="ignore", invalid="ignore"):
        slope = (sxy - sx * sy / n) / (sxx - sx ** 2 / n)
    return np.where(n >= 2, slope, np.nan)


def directional_indicators(high: np.ndarray, low: np.ndarray, close: np.ndarray, period: int) -> tuple[np.ndarray, np.ndarray]:
    """Wilder's (+DI, -DI) in percent. A row is missing when its high, low or close (or the previous close) is."""
    tr = true_range(high, low, close)
    up = high - shifted(high, 1)
    down = shifted(low, 1) - low
    plus_dm = np.where((up > down) & (up > 0), up, 0.0)
    minus_dm = np.where((down > up) & (down > 0), down, 0.0)
    plus_dm = np.where(np.isnan(tr) | np.isnan(up) | np.isnan(down), np.nan, plus_dm)
    minus_dm = np.where(np.isnan(tr) | np.isnan(up) | np.isnan(down), np.nan, minus_dm)
    tr = np.where(np.isnan(plus_dm), np.nan, tr)  # keep the three smoothed series on exactly the same rows
    smooth_tr = wilder(tr, period)
    return 100.0 * safe_divide(wilder(plus_dm, period), smooth_tr), 100.0 * safe_divide(wilder(minus_dm, period), smooth_tr)


def log_trend(x: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray, float]:
    """Least-squares line through ln(price) against 0..n-1 for each row: (slope, SSE, SST, Stt)."""
    n = x.shape[1]
    y = np.log(x)
    t = np.arange(n, dtype="float64")
    t -= t.mean()
    stt = float((t ** 2).sum())
    yc = y - y.mean(axis=1, keepdims=True)
    sty = (yc * t).sum(axis=1)
    slope = sty / stt
    syy = (yc ** 2).sum(axis=1)
    sse = np.maximum(syy - slope * sty, 0.0)
    return slope, sse, syy, stt


def centered_pair(x: np.ndarray, y: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Per row: (dx, dy, sum dx*dy, sum dx^2, sum dy^2) where dx, dy are the values minus their row means."""
    dx = x - x.mean(axis=1, keepdims=True)
    dy = y - y.mean(axis=1, keepdims=True)
    return dx, dy, (dx * dy).sum(axis=1), (dx ** 2).sum(axis=1), (dy ** 2).sum(axis=1)
