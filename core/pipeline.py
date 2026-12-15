"""The only entry point the UI uses: OHLCV + metric id + window -> a MetricResult.

    date | <raw column> | <percentile column>          (MetricResult.frame)

Column names come from each metric's MetricSpec (the three original metrics keep the names the app
and the ZIP export already use). Flow: validate -> compute -> blank unreliable ranges -> percentile.

A window the metric cannot use is not an error. The result then has an all-blank frame and a
``reason`` the UI shows in the metric's KPI card ("Needs a window of at least 4 days.").
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

import numpy as np
import pandas as pd

from core.config import PERCENTILE_MIN_HISTORY
from core.data.validation import RangeQualitySummary, flag_unreliable_range, summarize_range_flags
from core.metrics.base import BENCHMARK_PREFIX, MetricSpec
from core.metrics.helpers import finite_or_nan, prepare_inputs, validate_window, window_problem
from core.metrics.registry import get_metric
from core.percentiles import point_in_time_percentile

# Largest number of window cells (rows x window) one metric call may build at once. Bigger jobs are
# split into row chunks, so even a window of thousands of days stays within a few hundred MB.
CHUNK_CELLS = 3_000_000

BENCHMARK_COLUMNS = ("adjOpen", "adjHigh", "adjLow", "adjClose", "adjVolume", "open", "high", "low", "close", "volume")


@dataclass(frozen=True)
class MetricResult:
    """One metric's output plus what the UI needs to explain it."""

    frame: pd.DataFrame  # date | raw | percentile, one row per date of the stock's data
    reason: str | None = None  # why every value is blank (None when there are values)
    first_valid: pd.Timestamp | None = None
    delayed_start: pd.Timestamp | None = None  # data or benchmark history pushed the start later
    delay_reason: str | None = None
    gap_start: pd.Timestamp | None = None  # first and last blanked date of a hole inside the line
    gap_end: pd.Timestamp | None = None
    gap_reason: str | None = None
    benchmark: str | None = None

    @property
    def is_blank(self) -> bool:
        return self.first_valid is None


def _fmt(ts: pd.Timestamp) -> str:
    return pd.Timestamp(ts).strftime("%Y-%m-%d")


def _blank_frame(spec: MetricSpec, window: int, dates: pd.Series) -> pd.DataFrame:
    nan = pd.Series(np.nan, index=dates.index, dtype="float64")
    return pd.DataFrame({"date": dates, spec.raw_name(window): nan, spec.percentile_name(window): nan.copy()})


def _blank_result(spec: MetricSpec, window: int, dates: pd.Series, reason: str, benchmark: str | None) -> MetricResult:
    return MetricResult(frame=_blank_frame(spec, window, dates), reason=reason, benchmark=benchmark)


def _join_benchmark(stock: pd.DataFrame, benchmark_df: pd.DataFrame, required: Iterable[str]) -> pd.DataFrame:
    """Stock columns plus the benchmark's bm_* columns, on the dates both traded."""
    bench_cols = [c[len(BENCHMARK_PREFIX):] for c in required if c.startswith(BENCHMARK_PREFIX)]
    missing = {"date", *bench_cols} - set(benchmark_df.columns)
    if missing:
        raise ValueError(f"Benchmark data is missing required columns: {sorted(missing)}")
    bench = benchmark_df[["date", *bench_cols]].copy()
    bench["date"] = pd.to_datetime(bench["date"])
    bench = bench.drop_duplicates("date", keep="last").rename(columns={c: BENCHMARK_PREFIX + c for c in bench_cols})
    return stock.merge(bench, on="date", how="inner").sort_values("date", kind="stable").reset_index(drop=True)


def _compute_raw(spec: MetricSpec, df: pd.DataFrame, window: int) -> pd.Series:
    """spec.compute, in row chunks when a single call would build too many window cells."""
    n = len(df)
    if not spec.window_local or n * (window + 1) <= CHUNK_CELLS:
        return spec.compute(df, window)
    context = spec.lookback_windows * window + 1  # earlier rows one value needs
    extra_windows = (spec.lookback_windows - 1) * window  # windows built only for the context rows
    rows = max(1, CHUNK_CELLS // (window + 1) - extra_windows)
    out = np.full(n, np.nan)
    start = 0
    while start < n:
        stop = min(n, start + rows)
        first = max(0, start - context)
        part = spec.compute(df.iloc[first:stop].reset_index(drop=True), window)
        out[start:stop] = np.asarray(part, dtype="float64")[start - first:]
        start = stop
    return pd.Series(out, index=df.index)


def _generic_reason(spec: MetricSpec, benchmark: str | None, masked_all: bool) -> str:
    if masked_all:
        return "High and low prices in this range are unreliable for this window."
    if spec.needs_benchmark:
        return f"Not enough overlapping days with {benchmark or 'the benchmark'} for this window."
    return "Not enough valid data in this date range for this window."


def compute_metric_result(
    ohlc_df: pd.DataFrame,
    metric_id: str,
    window: int,
    *,
    benchmark_df: pd.DataFrame | None = None,
    benchmark: str | None = None,
    min_history: int | None = None,
) -> MetricResult:
    """Raw metric and its point-in-time percentile for every date, plus an explanation.

    min_history overrides config.PERCENTILE_MIN_HISTORY for this call. Raises ValueError only for
    input that is wrong (empty frame, missing columns, window not a whole number >= 1, unknown
    metric); every unusable-but-valid window gives a blank result with a reason instead.
    """
    spec = get_metric(metric_id)
    window = validate_window(window, 1)
    stock_cols = [c for c in spec.required_columns if not c.startswith(BENCHMARK_PREFIX)]
    stock = prepare_inputs(ohlc_df, stock_cols or ["adjClose"])
    dates = stock["date"]

    if spec.needs_benchmark:
        if benchmark_df is None or not isinstance(benchmark_df, pd.DataFrame) or benchmark_df.empty:
            return _blank_result(spec, window, dates, "Choose a benchmark first.", benchmark)
        work = _join_benchmark(stock, benchmark_df, spec.required_columns)
        if work.empty:
            return _blank_result(spec, window, dates, f"{benchmark or 'The benchmark'} has no days in common with this data.", benchmark)
    else:
        work = stock

    problem = window_problem(window, spec.min_window, len(work), spec.fixed_label)
    if problem is not None:
        return _blank_result(spec, window, dates, problem, benchmark)

    raw_work = _compute_raw(spec, work, window)
    if not isinstance(raw_work, pd.Series) or len(raw_work) != len(work) or not raw_work.index.equals(work.index):
        raise RuntimeError(f"Metric {spec.id!r} must return a Series with one value per input row.")
    raw_work = finite_or_nan(raw_work)

    pre_mask = raw_work
    quality_mask = None  # rows blanked because a flagged high/low row sits in their window
    if spec.uses_ohlc_range:
        # Blank before ranking, so unreliable windows never enter the percentile history.
        flagged = flag_unreliable_range(work).astype("float64")
        span = window * spec.range_mask_windows
        quality_mask = (flagged.rolling(span, min_periods=1).max() > 0).to_numpy()
        raw_work = raw_work.mask(quality_mask)

    if spec.needs_benchmark:
        # Back onto every date of the stock's data (blank where the benchmark did not trade).
        raw = pd.Series(raw_work.to_numpy(), index=work["date"]).reindex(dates).set_axis(dates.index)
        pre = pd.Series(pre_mask.to_numpy(), index=work["date"]).reindex(dates).set_axis(dates.index)
    else:
        raw, pre = raw_work, pre_mask

    history = PERCENTILE_MIN_HISTORY if min_history is None else min_history
    percentile = point_in_time_percentile(raw, spec.rank, history)
    frame = pd.DataFrame({"date": dates, spec.raw_name(window): raw, spec.percentile_name(window): percentile})

    valid = raw.notna().to_numpy()
    if not valid.any():
        reason = _generic_reason(spec, benchmark, masked_all=bool(pre.notna().any()))
        return MetricResult(frame=frame, reason=reason, benchmark=benchmark)

    first_pos = int(np.argmax(valid))
    first_valid = pd.Timestamp(dates.iloc[first_pos])

    delayed = delay_reason = gap_start = gap_end = gap_reason = None
    if quality_mask is not None:
        blanked = (pre.notna() & raw.isna()).to_numpy()  # values the data-quality mask removed
        if blanked[:first_pos].any():
            delayed = first_valid
            delay_reason = f"Earlier high and low prices are unreliable, so this metric starts on {_fmt(first_valid)}."
        inside = quality_mask.copy()
        inside[: first_pos + 1] = False  # blank rows after the line has started: a hole inside it
        if inside.any():
            idx = np.flatnonzero(inside)
            gap_start, gap_end = pd.Timestamp(dates.iloc[idx[0]]), pd.Timestamp(dates.iloc[idx[-1]])
            gap_reason = (
                f"High and low prices between {_fmt(gap_start)} and {_fmt(gap_end)} are unreliable, "
                "so those dates are blank."
            )
    if spec.needs_benchmark and delayed is None:
        overlap_start = pd.Timestamp(work["date"].iloc[0])
        if overlap_start > pd.Timestamp(dates.iloc[0]):
            delayed = first_valid
            delay_reason = f"{benchmark or 'The benchmark'} history begins on {_fmt(overlap_start)}, so this metric starts on {_fmt(first_valid)}."

    return MetricResult(
        frame=frame,
        reason=None,
        first_valid=first_valid,
        delayed_start=delayed,
        delay_reason=delay_reason,
        gap_start=gap_start,
        gap_end=gap_end,
        gap_reason=gap_reason,
        benchmark=benchmark,
    )


def blank_result(
    ohlc_df: pd.DataFrame,
    metric_id: str,
    window: int,
    reason: str,
    benchmark: str | None = None,
) -> MetricResult:
    """An all-blank result with the given reason (for example when a benchmark could not be loaded)."""
    spec = get_metric(metric_id)
    window = validate_window(window, 1)
    dates = prepare_inputs(ohlc_df, ["adjClose"])["date"]
    return _blank_result(spec, window, dates, reason, benchmark)


def compute_metric_frame(
    ohlc_df: pd.DataFrame,
    metric_id: str,
    window: int,
    *,
    benchmark_df: pd.DataFrame | None = None,
    benchmark: str | None = None,
    min_history: int | None = None,
) -> pd.DataFrame:
    """Just the date | raw | percentile frame of ``compute_metric_result``."""
    return compute_metric_result(
        ohlc_df, metric_id, window, benchmark_df=benchmark_df, benchmark=benchmark, min_history=min_history
    ).frame


def compute_metric_frames(
    ohlc_df: pd.DataFrame,
    metric_ids: Iterable[str],
    window: int,
    *,
    benchmark_df: pd.DataFrame | None = None,
    benchmark: str | None = None,
    min_history: int | None = None,
) -> dict[str, pd.DataFrame]:
    """compute_metric_frame for several metrics: {metric_id: frame}."""
    return {
        metric_id: compute_metric_frame(
            ohlc_df, metric_id, window, benchmark_df=benchmark_df, benchmark=benchmark, min_history=min_history
        )
        for metric_id in metric_ids
    }


def range_quality_summary(ohlc_df: pd.DataFrame) -> RangeQualitySummary:
    """What was flagged as unreliable (kept for the ZIP / tests; the screen no longer shows a notice)."""
    return summarize_range_flags(ohlc_df)
