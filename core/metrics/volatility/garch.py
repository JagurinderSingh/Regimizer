"""GARCH(1,1) volatility forecast (annualized, %). Raw metric only; ranking lives in core/percentiles.py."""

import numpy as np
import pandas as pd

from core.config import TRADING_DAYS_PER_YEAR
from core.metrics.base import MetricSpec
from core.metrics.kit import positive, simple_returns, to_series

REFIT_EVERY = 21  # trading days between refits


def _fit(segment: np.ndarray):
    """(omega, alpha, beta, last conditional variance) of a zero-mean normal GARCH(1,1), or None."""
    from arch import arch_model  # imported here so the rest of the app works without the library

    if np.ptp(segment) == 0:
        return None
    try:
        res = arch_model(segment, mean="Zero", vol="GARCH", p=1, q=1, dist="normal", rescale=False).fit(
            disp="off", show_warning=False
        )
    except Exception:
        return None
    if res.convergence_flag != 0:
        return None
    omega, alpha, beta = (float(res.params[k]) for k in ("omega", "alpha[1]", "beta[1]"))
    last_variance = float(res.conditional_volatility[-1]) ** 2
    if not np.isfinite([omega, alpha, beta, last_variance]).all():
        return None
    return omega, alpha, beta, last_variance


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """Next-day volatility forecast made at each date, from a GARCH(1,1) refitted every 21 days.

    Each fit uses only the last `window` returns up to the refit date (so nothing later is read);
    between refits the parameters are fixed and the variance is updated with each new return:
    forecast(t) = omega + alpha * r_t^2 + beta * variance(t).
    """
    r = simple_returns(positive(ohlc_df["adjClose"])) * 100.0  # percent
    n = len(r)
    out = np.full(n, np.nan)
    t = window
    while t < n:
        segment = r[t - window + 1: t + 1]
        stop = min(n, t + REFIT_EVERY)
        fit = None if np.isnan(segment).any() else _fit(segment)
        if fit is not None:
            omega, alpha, beta, variance = fit
            for row in range(t, stop):
                if np.isnan(r[row]):
                    variance = omega + (alpha + beta) * variance  # a missing day carries no news
                    continue
                variance = omega + alpha * r[row] ** 2 + beta * variance  # forecast for row + 1
                out[row] = np.sqrt(variance) * np.sqrt(TRADING_DAYS_PER_YEAR)
        t = stop
    return to_series(out, ohlc_df.index)


SPEC = MetricSpec(
    id="garch_vol",
    name="GARCH volatility",
    group="volatility",
    description="Annualized next-day volatility forecast from a GARCH(1,1) model refitted every 21 days on the window, in percent. Slow to compute.",
    compute=compute,
    min_window=100,
    required_columns=("adjClose",),
    direction="risk",
    color="#EA580C",
    value_format="pct",
    aliases=("garch", "conditional volatility", "volatility forecast"),
    heavy=True,
    window_local=False,
)
