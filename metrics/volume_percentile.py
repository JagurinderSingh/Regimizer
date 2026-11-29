"""Compute point-in-time annualized rolling volume and expanding historical percentile."""

import pandas as pd


def volume_percentile(ohlc_df: pd.DataFrame, window_duration: int) -> pd.DataFrame:
    """Compute annualized rolling N-day volume and its expanding historical percentile rank."""
    if ohlc_df is None or ohlc_df.empty:
        raise ValueError("Input OHLCV DataFrame is empty.")

    required_cols = {"date", "adjVolume"}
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

    ann_vol_col = f"rolling_{window_duration}d_annualized_volume"
    percentile_col = f"rolling_{window_duration}d_volume_percentile"

    df[ann_vol_col] = df["adjVolume"].rolling(window=window_duration).mean() * 252
    df[percentile_col] = df[ann_vol_col].expanding().rank(pct=True) * 100

    return df[["date", ann_vol_col, percentile_col]]
