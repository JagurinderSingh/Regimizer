"""Compute the price-range summary and growth rate (CAGR or total return) for the price chart."""

import math
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

import pandas as pd

# CAGR convention: elapsed CALENDAR days / 365.25 (never trading days).
DAYS_PER_YEAR = 365.25
# Spans shorter than this many years show a simple net return instead of an annualized rate.
MIN_CAGR_YEARS = 1.0

LABEL_CAGR = "CAGR"
LABEL_RETURN = "Total Return"
NOT_APPLICABLE = "Not Applicable"

TONE_UP = "up"
TONE_DOWN = "down"
TONE_FLAT = "flat"


@dataclass(frozen=True)
class PriceGrowth:
    """Result of price_growth().

    label:       "CAGR" when the span is >= 1 year, otherwise "Total Return" (simple net change).
    growth_pct:  growth in percent, already rounded half-up to 2 decimals; None when it cannot
                 be computed (the chip then reads "<label>: Not Applicable").
    start_price: first valid adjClose; end_price: last valid adjClose (None if no valid price).
    years:       elapsed calendar days / 365.25 between the first and last valid observation
                 (None with fewer than two valid observations).
    """

    label: str = LABEL_CAGR
    growth_pct: float | None = None
    start_price: float | None = None
    end_price: float | None = None
    years: float | None = None

    @property
    def tone(self) -> str:
        """'up' (> 0), 'down' (< 0) or 'flat' (exactly 0.00 or not applicable)."""
        if self.growth_pct is None or self.growth_pct == 0:
            return TONE_FLAT
        return TONE_UP if self.growth_pct > 0 else TONE_DOWN


def round_half_up(value: float, places: int = 2) -> float:
    """Round to `places` decimals, ties away from zero (12.345 -> 12.35), never to -0.0."""
    quantum = Decimal(1).scaleb(-places)
    rounded = float(Decimal(repr(float(value))).quantize(quantum, rounding=ROUND_HALF_UP))
    return rounded + 0.0  # -0.0 + 0.0 == 0.0


def _empty() -> PriceGrowth:
    return PriceGrowth()


def price_growth(ohlc_df: pd.DataFrame | None) -> PriceGrowth:
    """First/last valid adjClose and the growth between them, without mutating ohlc_df.

    * Span >= 1 year (calendar days / 365.25): CAGR = (end / start) ** (1 / years) - 1.
    * Span  < 1 year: simple return = end / start - 1.
    * Mathematically impossible (fewer than two valid prices, non-positive start price,
      negative end price): growth_pct is None.

    Never raises on bad data; an unusable frame yields an empty PriceGrowth.
    """
    if ohlc_df is None or not isinstance(ohlc_df, pd.DataFrame) or ohlc_df.empty:
        return _empty()
    if "date" not in ohlc_df.columns or "adjClose" not in ohlc_df.columns:
        return _empty()

    frame = pd.DataFrame(
        {
            "date": pd.to_datetime(ohlc_df["date"], utc=True, errors="coerce"),
            "price": pd.to_numeric(ohlc_df["adjClose"], errors="coerce"),
        }
    )
    frame = frame[frame["price"].map(math.isfinite) & frame["date"].notna()]
    if frame.empty:
        return _empty()
    frame = frame.sort_values("date", kind="stable")

    start_price = float(frame["price"].iloc[0])
    end_price = float(frame["price"].iloc[-1])
    if len(frame) < 2:
        return PriceGrowth(start_price=start_price, end_price=end_price)

    days = (frame["date"].iloc[-1].normalize() - frame["date"].iloc[0].normalize()).days
    years = days / DAYS_PER_YEAR
    label = LABEL_CAGR if years >= MIN_CAGR_YEARS else LABEL_RETURN

    growth_pct: float | None = None
    if start_price > 0 and end_price >= 0:
        ratio = end_price / start_price
        growth = ratio ** (1.0 / years) - 1.0 if label == LABEL_CAGR else ratio - 1.0
        if math.isfinite(growth):
            growth_pct = round_half_up(growth * 100.0)

    return PriceGrowth(
        label=label,
        growth_pct=growth_pct,
        start_price=start_price,
        end_price=end_price,
        years=years,
    )


def format_price(price: float) -> str:
    """'$1,234.56'; prices below one cent keep four decimals so they do not read as '$0.00'."""
    if 0 < abs(price) < 0.01:
        return f"${price:,.4f}"
    return f"${price:,.2f}"


def format_price_range(growth: PriceGrowth) -> str | None:
    """'$0.10 - $346.85' (first valid -> last valid adjClose); None if there is no valid price."""
    if growth.start_price is None or growth.end_price is None:
        return None
    return f"{format_price(growth.start_price)} - {format_price(growth.end_price)}"


def format_growth(growth: PriceGrowth) -> str:
    """'CAGR: 19.63%', 'CAGR: -4.20%', 'Total Return: 3.10%' or '<label>: Not Applicable'."""
    if growth.growth_pct is None:
        return f"{growth.label}: {NOT_APPLICABLE}"
    return f"{growth.label}: {growth.growth_pct:,.2f}%"
