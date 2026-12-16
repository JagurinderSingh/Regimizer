"""Cached data access for the screen. Streamlit-aware, formula-free.

Everything is cached on plain, hashable arguments (ticker, dates, window, metric id, benchmark), so
switching a metric on or off never refetches data and never re-hashes a DataFrame.
"""

from __future__ import annotations

import pandas as pd
import streamlit as st

from core.config import BENCHMARK_SYMBOLS
from core.data.tickers_registry import get_tiingo_tickers
from core.data.tiingo_client import fetch_ohlcv_data
from core.metrics.registry import get_metric
from core.pipeline import MetricResult, compute_metric_result


@st.cache_data(ttl=86400, max_entries=1, show_spinner=False)
def load_tickers_registry() -> pd.DataFrame:
    """Cache Tiingo supported tickers registry for 24h."""
    return get_tiingo_tickers()


@st.cache_data(ttl=3600, max_entries=50, show_spinner=False)
def load_ohlcv_data(ticker: str, start_date: str, end_date: str) -> pd.DataFrame:
    """Cache Tiingo EOD OHLCV responses to preserve free-tier rate limits (also used for benchmarks)."""
    return fetch_ohlcv_data(ticker=ticker, start_date=start_date, end_date=end_date)


@st.cache_data(ttl=3600, max_entries=400, show_spinner=False)
def load_metric_result(
    ticker: str,
    start_date: str,
    end_date: str,
    window: int,
    metric_id: str,
    benchmark: str = "",
) -> MetricResult:
    """One metric's frame plus its explanation (blank reason, start date, gaps), cached.

    `benchmark` is the benchmark ticker for market-relative metrics ("" for none); its prices are
    fetched (and cached) the same way as the stock's. A failed fetch raises, so it is not cached.
    """
    spec = get_metric(metric_id)
    # Only a market-relative metric looks at the benchmark; every other metric is computed without one.
    benchmark = (benchmark or "").strip().upper() if spec.needs_benchmark else ""
    if benchmark and benchmark not in BENCHMARK_SYMBOLS:
        raise ValueError(f"{benchmark} is not a supported benchmark (use one of {', '.join(BENCHMARK_SYMBOLS)}).")
    benchmark_df = load_ohlcv_data(benchmark, start_date, end_date) if benchmark else None
    return compute_metric_result(
        load_ohlcv_data(ticker, start_date, end_date),
        metric_id,
        window,
        benchmark_df=benchmark_df,
        benchmark=benchmark or None,
    )


def load_metric_frame(
    ticker: str, start_date: str, end_date: str, window: int, metric_id: str, benchmark: str = ""
) -> pd.DataFrame:
    """date | raw | percentile for one metric (the pipeline's output, cached)."""
    return load_metric_result(ticker, start_date, end_date, window, metric_id, benchmark).frame


def raw_and_percentile_columns(metric_id: str, window: int) -> tuple[str, str]:
    """Column names of a metric's frame, taken from its spec."""
    spec = get_metric(metric_id)
    return spec.raw_name(window), spec.percentile_name(window)
