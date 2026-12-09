"""Shared input checks used by the pipeline (not by individual metric formulas)."""

from __future__ import annotations

import numbers
from typing import Iterable

import numpy as np
import pandas as pd


def validate_window(window: object, min_window: int) -> int:
    """Return window as a plain int, or raise ValueError with the app's existing messages."""
    ok_type = isinstance(window, numbers.Integral) and not isinstance(window, bool)
    if not ok_type or window < min_window:
        if min_window <= 1:
            raise ValueError("window_duration must be a positive integer.")
        raise ValueError(f"window_duration must be an integer >= {min_window}.")
    return int(window)


def prepare_inputs(
    ohlc_df: pd.DataFrame | None,
    required_columns: Iterable[str],
    window: object,
    min_window: int,
) -> tuple[pd.DataFrame, int]:
    """Validate the frame and window, and return (sorted copy with RangeIndex, int window).

    Checks run in this order, each with the same message the app showed before:
    empty frame, missing columns, bad window, not enough rows.
    """
    if ohlc_df is None or not isinstance(ohlc_df, pd.DataFrame) or ohlc_df.empty:
        raise ValueError("Input OHLCV DataFrame is empty.")

    missing = {"date", *required_columns} - set(ohlc_df.columns)
    if missing:
        raise ValueError(f"Missing required columns: {sorted(missing)}")

    window = validate_window(window, min_window)

    if len(ohlc_df) <= window:
        raise ValueError(f"Not enough rows ({len(ohlc_df)}) for window_duration={window}.")

    df = ohlc_df.copy(deep=True)
    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values("date", kind="stable").reset_index(drop=True)
    return df, window


def finite_or_nan(values: pd.Series) -> pd.Series:
    """float64 copy with +/-inf (e.g. from a zero price) turned into NaN."""
    out = pd.to_numeric(values, errors="coerce").astype("float64")
    return out.mask(~np.isfinite(out) & out.notna())
