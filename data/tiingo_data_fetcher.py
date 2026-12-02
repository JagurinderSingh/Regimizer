"""Fetch historical End-of-Day (EOD) OHLCV stock data from the Tiingo REST API."""

import io
import os

import pandas as pd
import requests
from dotenv import load_dotenv

load_dotenv()

TIINGO_BASE_URL = "https://api.tiingo.com/tiingo/daily"


def fetch_ohlcv_data(ticker: str, start_date: str, end_date: str) -> pd.DataFrame:
    """Fetch daily EOD OHLCV data for a ticker between start_date and end_date (YYYY-MM-DD)."""
    api_key = os.getenv("Tiingo_EOD_Stock_Price_Data_API_Key")
    if not api_key:
        raise ValueError(
            "Missing Tiingo API key. Set 'Tiingo_EOD_Stock_Price_Data_API_Key' in your .env file."
        )

    clean_ticker = ticker.strip().upper()
    if not clean_ticker:
        raise ValueError("Ticker symbol cannot be empty.")

    url = f"{TIINGO_BASE_URL}/{clean_ticker}/prices"
    headers = {"Authorization": f"Token {api_key}"}
    params = {"startDate": str(start_date), "endDate": str(end_date), "format": "csv"}

    try:
        response = requests.get(url, headers=headers, params=params, timeout=15)
        response.raise_for_status()
    except requests.HTTPError as exc:
        status = exc.response.status_code if exc.response is not None else "unknown"
        raise RuntimeError(
            f"Tiingo API request failed for '{clean_ticker}' (HTTP {status})."
        ) from exc
    except requests.RequestException as exc:
        raise RuntimeError(
            f"Network error while fetching Tiingo data for '{clean_ticker}': {exc}"
        ) from exc

    try:
        ohlc_df = pd.read_csv(io.StringIO(response.text))
    except pd.errors.EmptyDataError as exc:
        raise ValueError(
            f"No OHLCV data returned for '{clean_ticker}' between {start_date} and {end_date}."
        ) from exc

    if ohlc_df.empty or "date" not in ohlc_df.columns:
        raise ValueError(
            f"No valid OHLCV data returned for '{clean_ticker}' between {start_date} and {end_date}."
        )

    ohlc_df["date"] = pd.to_datetime(ohlc_df["date"])
    ohlc_df = ohlc_df.sort_values("date").reset_index(drop=True)
    return ohlc_df
