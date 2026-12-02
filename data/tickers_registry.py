"""Download and load Tiingo's supported tickers registry into an in-memory DataFrame."""

import io
import os
import zipfile

import pandas as pd
import requests
from dotenv import load_dotenv

load_dotenv()


def get_tiingo_tickers() -> pd.DataFrame:
    """Download Tiingo's supported_tickers.zip in memory and return a cleaned DataFrame."""
    url = os.getenv("URL_supported_tickers")
    if not url:
        raise ValueError(
            "Missing supported tickers URL. Set 'URL_supported_tickers' in your .env file."
        )

    ram_buffer = io.BytesIO()

    try:
        with requests.get(url, stream=True, timeout=30) as response:
            response.raise_for_status()
            for chunk in response.iter_content(chunk_size=8192):
                if chunk:
                    ram_buffer.write(chunk)
    except requests.RequestException as exc:
        raise RuntimeError(f"Failed to download Tiingo supported tickers: {exc}") from exc

    ram_buffer.seek(0)

    try:
        with zipfile.ZipFile(ram_buffer) as zf:
            if "supported_tickers.csv" not in zf.namelist():
                raise ValueError(
                    "Archive does not contain 'supported_tickers.csv'."
                )
            with zf.open("supported_tickers.csv") as supported_tickers:
                df = pd.read_csv(supported_tickers)
    except zipfile.BadZipFile as exc:
        raise RuntimeError("Downloaded supported tickers file is not a valid ZIP archive.") from exc

    if "ticker" not in df.columns:
        raise ValueError("Expected 'ticker' column missing from supported_tickers.csv.")

    df = df.dropna(subset=["ticker"]).copy()
    df["ticker"] = df["ticker"].astype(str).str.strip().str.upper()
    df = df[df["ticker"] != ""].reset_index(drop=True)

    # Coverage dates drive the date pickers: normalise to ISO "YYYY-MM-DD" strings
    # (unparseable / missing values become NaN) so every consumer parses them identically.
    for col in ("startDate", "endDate"):
        if col in df.columns:
            parsed = pd.to_datetime(df[col], errors="coerce")
            df[col] = parsed.dt.strftime("%Y-%m-%d")
    return df
