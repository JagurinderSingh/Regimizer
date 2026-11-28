"""Compute point-in-time rolling return and expanding historical return percentile."""

import pandas as pd


def returns_percentile(ohlc_df: pd.DataFrame, window_duration: int) -> pd.DataFrame:
    """Compute rolling N-day return (%) and its expanding historical percentile rank."""
    if ohlc_df is None or ohlc_df.empty:
        raise ValueError("Input OHLCV DataFrame is empty.")

    required_cols = {"date", "adjClose"}
    missing = required_cols - set(ohlc_df.columns)
    if missing:
        raise ValueError(f"Missing required columns: {sorted(missing)}")

    if not isinstance(window_duration, int) or window_duration < 1:
        raise ValueError("window_duration must be a positive integer.")

    if len(ohlc_df) <= window_duration:
        raise ValueError(
            f"Not enough rows ({len(ohlc_df)}) for window_duration={window_duration}."
        )

    df = ohlc_df.copy(deep=True)
    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values("date").reset_index(drop=True)

    return_pct_col = f"rolling_{window_duration}d_return_pct"
    percentile_col = f"rolling_{window_duration}d_return_percentile"

    df[return_pct_col] = df["adjClose"].pct_change(periods=window_duration) * 100
    df[percentile_col] = df[return_pct_col].expanding().rank(pct=True) * 100

    return df[["date", return_pct_col, percentile_col]]
