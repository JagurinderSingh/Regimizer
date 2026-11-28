"""Compute point-in-time annualized rolling volatility and expanding historical percentile."""

import numpy as np
import pandas as pd


def volatility_percentile(ohlc_df: pd.DataFrame, window_duration: int) -> pd.DataFrame:
    """Compute annualized rolling N-day volatility (%) and its expanding historical percentile rank."""
    if ohlc_df is None or ohlc_df.empty:
        raise ValueError("Input OHLCV DataFrame is empty.")

    required_cols = {"date", "adjClose"}
    missing = required_cols - set(ohlc_df.columns)
    if missing:
        raise ValueError(f"Missing required columns: {sorted(missing)}")

    if not isinstance(window_duration, int) or window_duration < 2:
        raise ValueError("window_duration must be an integer >= 2.")

    if len(ohlc_df) <= window_duration:
        raise ValueError(
            f"Not enough rows ({len(ohlc_df)}) for window_duration={window_duration}."
        )

    df = ohlc_df.copy(deep=True)
    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values("date").reset_index(drop=True)

    vol_pct_col = f"rolling_{window_duration}d_volatility_pct"
    percentile_col = f"rolling_{window_duration}d_volatility_percentile"

    daily_returns = df["adjClose"].pct_change()
    df[vol_pct_col] = daily_returns.rolling(window=window_duration).std() * np.sqrt(252) * 100
    df[percentile_col] = df[vol_pct_col].expanding().rank(pct=True) * 100

    return df[["date", vol_pct_col, percentile_col]]
