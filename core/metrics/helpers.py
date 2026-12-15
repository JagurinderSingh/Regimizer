"""Shared input checks used by the pipeline (not by individual metric formulas)."""

from __future__ import annotations

import numbers
from typing import Iterable

import numpy as np
import pandas as pd


def validate_window(window: object, min_window: int = 1) -> int:
    """Return window as a plain int, or raise ValueError.

    Only a window that is not a whole number >= min_window is an error here. A window that is merely
    too short for a metric, or longer than the data, is not an error: see ``window_problem``.
    """
    ok_type = isinstance(window, numbers.Integral) and not isinstance(window, bool)
    if not ok_type or window < min_window:
        if min_window <= 1:
            raise ValueError("window_duration must be a positive integer.")
        raise ValueError(f"window_duration must be an integer >= {min_window}.")
    return int(window)


def window_problem(
    window: int,
    min_window: int,
    n_rows: int,
    fixed_label: str | None = None,
) -> str | None:
    """Why a (valid) window cannot give any value for this metric, or None if it can.

    The text is shown to the user in the metric's KPI card.
    """
    if window < min_window:
        unit = "day" if min_window == 1 else "days"
        suffix = f" ({fixed_label})" if fixed_label else ""
        return f"Needs a window of at least {min_window} {unit}{suffix}."
    if n_rows <= window:
        return f"The window is as long as the data ({n_rows} days) or longer."
    return None


def prepare_inputs(
    ohlc_df: pd.DataFrame | None,
    required_columns: Iterable[str],
) -> pd.DataFrame:
    """Validate the frame and return a sorted copy with a clean RangeIndex.

    Checks run in this order, each with the same message the app showed before:
    empty frame, missing columns.
    """
    if ohlc_df is None or not isinstance(ohlc_df, pd.DataFrame) or ohlc_df.empty:
        raise ValueError("Input OHLCV DataFrame is empty.")

    missing = {"date", *required_columns} - set(ohlc_df.columns)
    if missing:
        raise ValueError(f"Missing required columns: {sorted(missing)}")

    df = ohlc_df.copy(deep=True)
    df["date"] = pd.to_datetime(df["date"])
    return df.sort_values("date", kind="stable").reset_index(drop=True)


def finite_or_nan(values: pd.Series) -> pd.Series:
    """float64 copy with +/-inf (e.g. from a zero price) turned into NaN."""
    out = pd.to_numeric(values, errors="coerce").astype("float64")
    return out.mask(~np.isfinite(out) & out.notna())
