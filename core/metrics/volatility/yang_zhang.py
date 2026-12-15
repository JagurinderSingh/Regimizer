"""Yang-Zhang volatility (annualized, %). Raw metric only; ranking lives in core/percentiles.py."""

import numpy as np
import pandas as pd

from core.config import TRADING_DAYS_PER_YEAR
from core.metrics.base import MetricSpec
from core.metrics.kit import positive, shifted, to_series, window_apply


def compute(ohlc_df: pd.DataFrame, window: int) -> pd.Series:
    """sqrt(var_overnight + k * var_open_close + (1 - k) * var_rogers_satchell), k = 0.34 / (1.34 + (n + 1) / (n - 1))."""
    o, h, low, c = (positive(ohlc_df[name]) for name in ("adjOpen", "adjHigh", "adjLow", "adjClose"))
    overnight = np.log(o / shifted(c, 1))
    open_close = np.log(c / o)
    rogers_satchell = np.log(h / c) * np.log(h / o) + np.log(low / c) * np.log(low / o)
    k = 0.34 / (1.34 + (window + 1) / (window - 1)) if window > 1 else np.nan

    def fn(ro: np.ndarray, rc: np.ndarray, rs: np.ndarray) -> np.ndarray:
        variance = ro.var(axis=1, ddof=1) + k * rc.var(axis=1, ddof=1) + (1 - k) * rs.mean(axis=1)
        return np.sqrt(np.maximum(variance, 0.0)) * np.sqrt(TRADING_DAYS_PER_YEAR) * 100.0

    return to_series(window_apply([overnight, open_close, rogers_satchell], window, fn), ohlc_df.index)


SPEC = MetricSpec(
    id="yang_zhang_vol",
    name="Yang-Zhang volatility",
    group="volatility",
    description="Annualized volatility that combines overnight gaps, the open-to-close move and the day's range, in percent.",
    compute=compute,
    min_window=2,
    required_columns=("adjOpen", "adjHigh", "adjLow", "adjClose"),
    direction="risk",
    color="#FCD34D",
    value_format="pct",
    aliases=("yang zhang", "yz", "range volatility", "drift-independent volatility"),
    uses_ohlc_range=True,
)
