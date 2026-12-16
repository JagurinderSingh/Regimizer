"""Pack the dataframes behind the selected Regimizer metrics into one in-memory ZIP of CSV files.

The archive holds the raw price data plus one CSV per metric that is selected in the chart, and nothing else:

    GLD_30d_2004-11-18_to_2026-12-03.zip
    |-- GLD_30d_ohlcv_raw.csv               raw Tiingo EOD data           (always, ohlc_df)
    |-- GLD_30d_return_percentile.csv       rolling return + percentile   (only if selected, ret_df)
    |-- GLD_30d_volatility_percentile.csv   rolling volatility + pctile   (only if selected, vol_df)
    `-- GLD_30d_volume_percentile.csv       rolling volume + percentile   (only if selected, volm_df)

Metrics beyond those three get one more CSV each (``GLD_30d_sharpe.csv``). A market-relative metric names its
benchmark (``GLD_30d_beta_vs_SPY.csv``) and, when one is selected, the benchmark's own prices are added
(``GLD_30d_benchmark_SPY_ohlcv_raw.csv``). A metric that is blank for the chosen window still gets its file,
with every value empty.

The CSVs hold exactly what the charts are drawn from, including the empty (NaN) percentile
cells of the rolling-window warm-up. The only presentation change is that the ``date`` column is
written as ``YYYY-MM-DD`` (the data is daily, so no information is lost); frames are never mutated.

This module is pure (no Streamlit, no disk, no network), so it can be unit tested on its own.
"""

from __future__ import annotations

import io
import re
import zipfile
from datetime import date, datetime
from typing import Any, Collection, Mapping

import pandas as pd

ZIP_MIME = "application/zip"

# Order here is the order of the files inside the archive.
FRAME_KEYS: tuple[str, ...] = ("ohlcv", "returns", "volatility", "volume")
_CSV_SUFFIXES: dict[str, str] = {
    "ohlcv": "ohlcv_raw",
    "returns": "return_percentile",
    "volatility": "volatility_percentile",
    "volume": "volume_percentile",
}

_UNSAFE_CHARS = re.compile(r"[^A-Za-z0-9._-]+")
_DATE_FMT = "%Y-%m-%d"
_DATETIME_FMT = "%Y-%m-%d %H:%M:%S"
_ZIP_MIN_YEAR = 1980  # the ZIP format cannot store earlier timestamps


# ----------------------------------------------------------------------------------------
# Names
# ----------------------------------------------------------------------------------------
def sanitize_filename_part(value: Any, fallback: str = "ticker") -> str:
    """Upper-case `value` and make it safe for any OS file system (letters, digits, . _ -)."""
    cleaned = _UNSAFE_CHARS.sub("_", str(value if value is not None else "").strip().upper())
    cleaned = cleaned.strip("._-")
    return cleaned or fallback


def _check_window(window: Any) -> int:
    if isinstance(window, bool) or not isinstance(window, int) or window < 1:
        raise ValueError(f"window must be a positive integer, got {window!r}.")
    return window


def _iso_date(value: Any, label: str) -> str:
    """'YYYY-MM-DD' for a date / datetime / Timestamp / ISO string; ValueError otherwise."""
    if isinstance(value, (datetime, date, pd.Timestamp)):
        stamp = pd.Timestamp(value)
    elif isinstance(value, str) and value.strip():
        stamp = pd.to_datetime(value.strip(), errors="coerce")
    else:
        stamp = pd.NaT
    if pd.isna(stamp):
        raise ValueError(f"{label} is not a valid date: {value!r}.")
    return stamp.strftime(_DATE_FMT)


def zip_filename(ticker: str, window: int, start_date: Any, end_date: Any) -> str:
    """'GLD_30d_2004-11-18_to_2026-12-03.zip' (ticker, window length, start to end date)."""
    window = _check_window(window)
    start, end = _iso_date(start_date, "start_date"), _iso_date(end_date, "end_date")
    if start > end:
        raise ValueError(f"start_date ({start}) is after end_date ({end}).")
    return f"{sanitize_filename_part(ticker)}_{window}d_{start}_to_{end}.zip"


def csv_filenames(ticker: str, window: int) -> dict[str, str]:
    """Names of the CSVs inside the archive, keyed by FRAME_KEYS."""
    prefix = f"{sanitize_filename_part(ticker)}_{_check_window(window)}d"
    return {key: f"{prefix}_{_CSV_SUFFIXES[key]}.csv" for key in FRAME_KEYS}


def extra_csv_filename(ticker: str, window: int, metric_id: str, benchmark: str | None = None) -> str:
    """Name of the CSV for one additional metric, e.g. 'GLD_30d_sharpe.csv'.

    A metric measured against a benchmark names it: 'GLD_30d_beta_vs_SPY.csv'.
    """
    prefix = f"{sanitize_filename_part(ticker)}_{_check_window(window)}d"
    name = sanitize_filename_part(metric_id, "metric").lower()
    if benchmark:
        name += f"_vs_{sanitize_filename_part(benchmark, 'benchmark')}"
    return f"{prefix}_{name}.csv"


def benchmark_csv_filename(ticker: str, window: int, benchmark: str) -> str:
    """Name of the CSV holding the benchmark's own OHLCV, e.g. 'GLD_30d_benchmark_SPY_ohlcv_raw.csv'."""
    prefix = f"{sanitize_filename_part(ticker)}_{_check_window(window)}d"
    return f"{prefix}_benchmark_{sanitize_filename_part(benchmark, 'benchmark')}_ohlcv_raw.csv"


# ----------------------------------------------------------------------------------------
# CSV
# ----------------------------------------------------------------------------------------
def _format_dates(series: pd.Series) -> pd.Series:
    """Date column -> 'YYYY-MM-DD' text; unchanged if it cannot be parsed losslessly."""
    parsed = pd.to_datetime(series, errors="coerce")
    if not pd.api.types.is_datetime64_any_dtype(parsed):
        return series
    if parsed.isna().sum() > series.isna().sum():  # some values are not dates: do not damage them
        return series
    valid = parsed.dropna()
    daily = bool((valid == valid.dt.normalize()).all())  # every stamp is exactly midnight
    return parsed.dt.strftime(_DATE_FMT if daily else _DATETIME_FMT)


def dataframe_to_csv_bytes(df: pd.DataFrame) -> bytes:
    """UTF-8 CSV (no index column, NaN as empty cells, full float precision). Never mutates df."""
    out = df.copy()
    if "date" in out.columns:
        out["date"] = _format_dates(out["date"])
    return out.to_csv(index=False, lineterminator="\n").encode("utf-8")


# ----------------------------------------------------------------------------------------
# ZIP
# ----------------------------------------------------------------------------------------
def _require_frame(name: str, df: Any) -> pd.DataFrame:
    if not isinstance(df, pd.DataFrame):
        raise ValueError(f"Cannot build the ZIP: the {name} dataframe is missing.")
    if df.empty:
        raise ValueError(f"Cannot build the ZIP: the {name} dataframe has no rows.")
    return df


def build_analysis_zip(
    *,
    ticker: str,
    window: int,
    ohlcv: pd.DataFrame,
    returns: pd.DataFrame | None = None,
    volatility: pd.DataFrame | None = None,
    volume: pd.DataFrame | None = None,
    extra_metrics: Mapping[str, pd.DataFrame] | None = None,
    benchmark: str | None = None,
    benchmark_metrics: Collection[str] = (),
    benchmark_ohlcv: pd.DataFrame | None = None,
    generated_at: datetime | None = None,
) -> bytes:
    """Return the bytes of a ZIP holding the raw prices and one CSV per selected metric.

    `ohlcv` is always written first. `returns`, `volatility` and `volume` are written (in that order, with
    their usual names) only when a frame is given; ``None`` leaves the file out, so the archive never carries
    a metric that is not selected. `extra_metrics` ({metric_id: frame}) adds one more CSV per metric, named
    ``<TICKER>_<window>d_<metric_id>.csv``, after them.

    `benchmark_metrics` lists the ids in `extra_metrics` that are measured against `benchmark`; their files
    name it. `benchmark_ohlcv`, when given, is written as one more CSV after the metric files.

    `generated_at` stamps the archive entries (defaults to now); pass a fixed value for
    byte-for-byte reproducible output.
    """
    frames = {"ohlcv": _require_frame("OHLCV", ohlcv)}
    for key, label, frame in (
        ("returns", "return percentile", returns),
        ("volatility", "volatility percentile", volatility),
        ("volume", "volume percentile", volume),
    ):
        if frame is not None:  # not selected -> not in the archive
            frames[key] = _require_frame(label, frame)
    names = csv_filenames(ticker, window)
    extras = extra_metrics or {}
    against = set(benchmark_metrics)
    if against and not benchmark:
        raise ValueError("benchmark_metrics were given without a benchmark name.")
    if against - set(extras):
        raise ValueError(f"benchmark_metrics not found in extra_metrics: {sorted(against - set(extras))}.")
    if benchmark_ohlcv is not None and not benchmark:
        raise ValueError("benchmark_ohlcv was given without a benchmark name.")
    extra_files = {
        name: _require_frame(f"{metric_id} metric", frame)
        for metric_id, frame in extras.items()
        for name in [extra_csv_filename(ticker, window, metric_id, benchmark if metric_id in against else None)]
    }
    if len(extra_files) != len(extras):
        raise ValueError("Two extra metrics would be written to the same file name.")
    if benchmark_ohlcv is not None:
        extra_files[benchmark_csv_filename(ticker, window, benchmark)] = _require_frame(
            "benchmark OHLCV", benchmark_ohlcv
        )
    clashes = set(extra_files) & set(names.values())
    if clashes:
        raise ValueError(f"Extra metric file name(s) clash with the standard files: {sorted(clashes)}.")

    stamp = (generated_at or datetime.now()).timetuple()[:6]
    if stamp[0] < _ZIP_MIN_YEAR:
        stamp = (_ZIP_MIN_YEAR, 1, 1, 0, 0, 0)

    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        for key in FRAME_KEYS:
            if key not in frames:
                continue
            info = zipfile.ZipInfo(names[key], date_time=stamp)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16  # regular file, rw-r--r-- when unzipped on Unix/macOS
            archive.writestr(info, dataframe_to_csv_bytes(frames[key]))
        for name, frame in extra_files.items():
            info = zipfile.ZipInfo(name, date_time=stamp)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            archive.writestr(info, dataframe_to_csv_bytes(frame))
    return buffer.getvalue()
