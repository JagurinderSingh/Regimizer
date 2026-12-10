"""Data-quality checks for daily OHLCV frames. Flags problems; never changes or drops data.

Why it exists: range-based volatility estimators (Parkinson, Garman-Klass, Rogers-Satchell,
Corwin-Schultz) read each day's high and low. Some old rows only have a closing price copied into
open/high/low/close (high equals low). Those rows say "the stock did not move", which is wrong, so
range-based metrics must leave the affected days blank. Close-based metrics are unaffected.

Main entry points (all take a frame with a ``date`` column plus the adjusted OHLC columns):

    flag_unreliable_range(df)    -> bool Series (True = range is not trustworthy), same index as df
    range_flag_reasons(df)       -> bool DataFrame, one column per reason
    summarize_range_flags(df)    -> RangeQualitySummary (counts, date ranges, ready-made message)
    find_structure_issues(df)    -> StructureIssues (duplicate / unsorted / unreadable dates)
    validate_ohlcv(df)           -> ValidationReport bundling all of the above

This module is pure Python: it never imports streamlit.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

# The columns the metrics use for ranges (split- and dividend-adjusted).
RANGE_COLUMNS = ("adjOpen", "adjHigh", "adjLow", "adjClose")

REASON_BAD_PRICE = "missing_or_nonpositive_price"
REASON_HIGH_BELOW_LOW = "high_below_low"
REASON_OUTSIDE_RANGE = "open_or_close_outside_range"
REASON_FLAT_RANGE = "high_equals_low"
REASONS = (REASON_BAD_PRICE, REASON_HIGH_BELOW_LOW, REASON_OUTSIDE_RANGE, REASON_FLAT_RANGE)

REASON_TEXT = {
    REASON_BAD_PRICE: "missing or non-positive prices",
    REASON_HIGH_BELOW_LOW: "high below low",
    REASON_OUTSIDE_RANGE: "open or close outside the high-low range",
    REASON_FLAT_RANGE: "high equals low",
}

# Open/close may exceed the high (or undercut the low) by this relative amount before it counts as a
# violation, so floating-point noise from price adjustment is not flagged.
OUTSIDE_RANGE_RTOL = 1e-9
# High and low closer than this (relative) are treated as equal.
FLAT_RANGE_RTOL = 1e-12


# --------------------------------------------------------------------------- input checks
def _require_frame(ohlc_df: object, columns: tuple[str, ...]) -> pd.DataFrame:
    if ohlc_df is None or not isinstance(ohlc_df, pd.DataFrame):
        raise ValueError("Input OHLCV DataFrame is empty.")
    missing = set(columns) - set(ohlc_df.columns)
    if missing:
        raise ValueError(f"Missing required columns: {sorted(missing)}")
    return ohlc_df


def _as_float(series: pd.Series) -> np.ndarray:
    """Float array where anything unreadable (text, None, pd.NA) becomes NaN."""
    numeric = pd.to_numeric(series, errors="coerce")
    return numeric.to_numpy(dtype=float, na_value=np.nan)


def _fmt(date: pd.Timestamp) -> str:
    return date.strftime("%Y-%m-%d")


def _plural(n: int, word: str) -> str:
    return f"{n} {word}" if n == 1 else f"{n} {word}s"


# --------------------------------------------------------------------------- row flags
def range_flag_reasons(ohlc_df: pd.DataFrame) -> pd.DataFrame:
    """Boolean DataFrame (columns = REASONS) marking why each row's range is unreliable.

    Same index and row order as the input. A row can have several reasons.
    """
    df = _require_frame(ohlc_df, RANGE_COLUMNS)
    o, h, low, c = (_as_float(df[col]) for col in RANGE_COLUMNS)

    with np.errstate(invalid="ignore"):
        ok_o, ok_h, ok_l, ok_c = (np.isfinite(x) & (x > 0) for x in (o, h, low, c))
        hl_ok = ok_h & ok_l

        bad_price = ~(ok_o & ok_h & ok_l & ok_c)
        high_below_low = hl_ok & (h < low)
        outside = hl_ok & (
            (ok_o & ((o > h * (1 + OUTSIDE_RANGE_RTOL)) | (o < low * (1 - OUTSIDE_RANGE_RTOL))))
            | (ok_c & ((c > h * (1 + OUTSIDE_RANGE_RTOL)) | (c < low * (1 - OUTSIDE_RANGE_RTOL))))
        )
        flat = hl_ok & np.isclose(h, low, rtol=FLAT_RANGE_RTOL, atol=0.0)

    return pd.DataFrame(
        {
            REASON_BAD_PRICE: bad_price,
            REASON_HIGH_BELOW_LOW: high_below_low,
            REASON_OUTSIDE_RANGE: outside,
            REASON_FLAT_RANGE: flat,
        },
        index=ohlc_df.index,
        dtype=bool,
    )


def flag_unreliable_range(ohlc_df: pd.DataFrame) -> pd.Series:
    """True for every row where open/high/low/close cannot be trusted for range-based metrics."""
    reasons = range_flag_reasons(ohlc_df)
    return reasons.any(axis=1).rename("unreliable_range")


# --------------------------------------------------------------------------- summaries
@dataclass(frozen=True)
class FlaggedRange:
    """A run of consecutive flagged trading days (consecutive in date order)."""

    start: pd.Timestamp
    end: pd.Timestamp
    rows: int
    reasons: tuple[str, ...]


@dataclass(frozen=True)
class RangeQualitySummary:
    """What was flagged, in a form the UI can show.

    flagged_rows counts every flagged row. ``ranges`` and ``first``/``last`` cover only rows with a
    readable date; ``flagged_without_date`` counts the flagged rows whose date could not be read.
    ``reason_counts`` counts rows per reason (a row with two reasons counts under both).
    """

    total_rows: int
    flagged_rows: int
    flagged_without_date: int
    first: pd.Timestamp | None
    last: pd.Timestamp | None
    reason_counts: dict[str, int]
    ranges: tuple[FlaggedRange, ...]

    @property
    def has_issues(self) -> bool:
        return self.flagged_rows > 0

    def message(self) -> str | None:
        """One sentence for an on-page notice, or None when nothing is flagged."""
        if not self.has_issues:
            return None
        active = [REASON_TEXT[r] for r in REASONS if self.reason_counts.get(r, 0) > 0]
        if len(active) > 1:
            why = ", ".join(active[:-1]) + " and " + active[-1]
        else:
            why = active[0]
        n = self.flagged_rows
        if self.first is None:
            where = "(their dates could not be read)"
        elif self.first == self.last:
            where = f"on {_fmt(self.first)}"
        else:
            where = f"between {_fmt(self.first)} and {_fmt(self.last)}"
        if self.flagged_without_date and self.first is not None:
            where += f" (plus {_plural(self.flagged_without_date, 'row')} with unreadable dates)"
        verb = "has" if n == 1 else "have"
        return (
            f"{_plural(n, 'day')} {where} {verb} unreliable open/high/low/close data ({why}), "
            "so range-based metrics are blank there."
        )


def summarize_range_flags(ohlc_df: pd.DataFrame) -> RangeQualitySummary:
    """Group the flagged rows into runs of consecutive trading days and count them by reason."""
    df = _require_frame(ohlc_df, ("date", *RANGE_COLUMNS))
    reasons = range_flag_reasons(df)
    reason_array = reasons.to_numpy(dtype=bool)
    flagged = reason_array.any(axis=1)

    dates = pd.to_datetime(df["date"], errors="coerce")
    dated = dates.notna().to_numpy()
    flagged_without_date = int((flagged & ~dated).sum())
    reason_counts = {r: int(reasons[r].sum()) for r in REASONS}

    positions = np.flatnonzero(dated)
    order = positions[np.argsort(dates.to_numpy()[positions], kind="stable")]  # date order
    f_sorted = flagged[order]
    r_sorted = reason_array[order]
    d_sorted = dates.iloc[order].reset_index(drop=True)

    ranges: list[FlaggedRange] = []
    if f_sorted.any():
        padded = np.concatenate(([0], f_sorted.astype(np.int8), [0]))
        change = np.diff(padded)
        starts = np.flatnonzero(change == 1)
        ends = np.flatnonzero(change == -1) - 1
        for s, e in zip(starts, ends):
            present = r_sorted[s : e + 1].any(axis=0)
            ranges.append(
                FlaggedRange(
                    start=d_sorted.iloc[s],
                    end=d_sorted.iloc[e],
                    rows=int(e - s + 1),
                    reasons=tuple(r for r, p in zip(REASONS, present) if p),
                )
            )

    return RangeQualitySummary(
        total_rows=len(df),
        flagged_rows=int(flagged.sum()),
        flagged_without_date=flagged_without_date,
        first=ranges[0].start if ranges else None,
        last=ranges[-1].end if ranges else None,
        reason_counts=reason_counts,
        ranges=tuple(ranges),
    )


# --------------------------------------------------------------------------- structure
@dataclass(frozen=True)
class StructureIssues:
    """Problems with the frame's dates (reported only; the data is never altered)."""

    rows: int
    duplicate_dates: tuple[pd.Timestamp, ...]  # each repeated date once, ascending
    unsorted: bool  # readable dates are not in ascending order
    invalid_dates: int  # rows whose date could not be read

    @property
    def has_issues(self) -> bool:
        return bool(self.duplicate_dates) or self.unsorted or self.invalid_dates > 0

    def messages(self) -> list[str]:
        out: list[str] = []
        if self.duplicate_dates:
            n = len(self.duplicate_dates)
            out.append(
                f"{_plural(n, 'date')} appear more than once (first: {_fmt(self.duplicate_dates[0])}); "
                "rolling metrics treat repeated rows as separate days."
            )
        if self.unsorted:
            out.append("Rows were not in date order; they are sorted before any metric is computed.")
        if self.invalid_dates:
            out.append(f"{_plural(self.invalid_dates, 'row')} have a date that could not be read.")
        return out


def find_structure_issues(ohlc_df: pd.DataFrame) -> StructureIssues:
    """Duplicate dates, out-of-order dates and unreadable dates."""
    df = _require_frame(ohlc_df, ("date",))
    dates = pd.to_datetime(df["date"], errors="coerce")
    valid = dates.dropna()
    repeated = valid[valid.duplicated(keep=False)].drop_duplicates().sort_values()
    return StructureIssues(
        rows=len(df),
        duplicate_dates=tuple(repeated),
        unsorted=not valid.is_monotonic_increasing,
        invalid_dates=int(dates.isna().sum()),
    )


# --------------------------------------------------------------------------- bundle
@dataclass(frozen=True)
class ValidationReport:
    unreliable_range: pd.Series  # bool, aligned to the input frame's index
    range_summary: RangeQualitySummary
    structure: StructureIssues

    @property
    def has_issues(self) -> bool:
        return self.range_summary.has_issues or self.structure.has_issues

    def notices(self) -> list[str]:
        """Every on-page notice, in a stable order (range first, then structure)."""
        out: list[str] = []
        message = self.range_summary.message()
        if message:
            out.append(message)
        out.extend(self.structure.messages())
        return out


def validate_ohlcv(ohlc_df: pd.DataFrame) -> ValidationReport:
    """Run every check on a frame that has ``date`` and the adjusted OHLC columns."""
    df = _require_frame(ohlc_df, ("date", *RANGE_COLUMNS))
    return ValidationReport(
        unreliable_range=flag_unreliable_range(df),
        range_summary=summarize_range_flags(df),
        structure=find_structure_issues(df),
    )
