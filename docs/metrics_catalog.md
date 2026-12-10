# Regimizer metric catalog (locked)

**Status:** locked list of 54 metrics, plus the existing `rolling_return` = **55 metric files**.
45 single-stock metrics + `rolling_return` use only the stock's own OHLCV. 9 market-relative metrics also need a benchmark series (e.g. SPY).

## Inclusion rule

A metric is in only if its formula contains **no number somebody had to pick and no fitted model**.

- **Out:** fitted models, optimizers, regressions, risk-free rates, confidence levels (95/99), thresholds or targets, chosen lags, tail fractions, decay factors, embedding orders, a second window besides the user's.
- **Allowed:** the user's window; constants that fall out of the math (ln 2, π/2); pure scaling (×252, ×√252), which never changes a percentile; zero as the up/down split; ratios with no risk-free rate subtracted.
- **Percentile:** every metric is ranked against its own full past (expanding window, average rank for ties). Nothing is fitted.

## Conventions

- `W` = the user's rolling window. "Window returns" = the last `W` daily returns, so `W + 1` prices.
- `P` = adjClose, `O/H/L/C` = adjOpen/adjHigh/adjLow/adjClose, `V` = adjVolume. `DV` = raw close × raw volume (real dollars traded).
- `r_i = P_i / P_(i-1) − 1` (simple return). `L_i = ln(P_i / P_(i-1))`. `b_i` = benchmark simple return.
- `std` = sample standard deviation (n − 1). Percent metrics are already multiplied by 100.
- A metric is NaN where it is undefined (zero variance, no losing days, etc.). It is never forced to 0.
- **Min W** is the smallest window the pipeline accepts for that metric.
- **Direction:** `good` = high is favourable, `risk` = high is riskier, `neutral` = neither.

## 0. Existing (already built and tested)

| id | Name | Definition | Min W | Dir |
|---|---|---|---|---|
| `rolling_return` | Rolling return | (P_t / P_(t−W) − 1) × 100 | 1 | good |

## 1. Return distribution (11), folder `return_distribution/`

| # | id | Name | Definition | Min W | Dir |
|---|---|---|---|---|---|
| 1 | `median_return` | Median return | median(r) ×100 | 1 | good |
| 2 | `return_zscore` | Return z-score | (r_t − mean(r)) / std(r), r over the window | 2 | neutral |
| 3 | `skewness` | Skewness | sample skewness of r (adjusted Fisher-Pearson, same as pandas `.skew()`) | 3 | good |
| 4 | `excess_kurtosis` | Excess kurtosis | sample excess kurtosis of r (same as pandas `.kurt()`) | 4 | risk |
| 5 | `coefficient_of_variation` | Coefficient of variation | std(r) / abs(mean(r)); NaN if mean = 0 | 2 | risk |
| 6 | `median_abs_deviation` | Median absolute deviation | median(abs(r − median(r))) ×100 | 1 | risk |
| 7 | `interquartile_range` | Interquartile range | Q3(r) − Q1(r) ×100, linear interpolation | 2 | risk |
| 8 | `gain_loss_ratio` | Gain/loss ratio | mean(r where r>0) / abs(mean(r where r<0)); NaN if no gains or no losses | 2 | good |
| 9 | `hit_rate` | Hit rate | share of days with r > 0, in % | 1 | good |
| 10 | `max_daily_gain` | Max single-day gain | max(r) ×100 | 1 | neutral |
| 11 | `max_daily_loss` | Max single-day loss | min(r) ×100 (a negative number) | 1 | neutral |

## 2. Volatility (11), folder `volatility/`

All annualized (×√252) and in percent, matching the existing close-to-close metric.

| # | id | Name | Definition | Min W | Dir |
|---|---|---|---|---|---|
| 12 | `close_to_close_vol` | Close-to-close (existing) | std(r) × √252 × 100 | 2 | risk |
| 13 | `parkinson_vol` | Parkinson | sqrt( mean(ln(H/L)²) / (4 ln 2) ) over W bars | 1 | risk |
| 14 | `garman_klass_vol` | Garman-Klass | sqrt( mean( 0.5·ln(H/L)² − (2 ln 2 − 1)·ln(C/O)² ) ); NaN if the mean is negative | 1 | risk |
| 15 | `rogers_satchell_vol` | Rogers-Satchell | sqrt( mean( ln(H/C)·ln(H/O) + ln(L/C)·ln(L/O) ) ); NaN if the mean is negative | 1 | risk |
| 16 | `downside_deviation` | Downside deviation | sqrt( mean( min(r, 0)² ) ), target zero | 1 | risk |
| 17 | `upside_deviation` | Upside deviation | sqrt( mean( max(r, 0)² ) ) | 1 | neutral |
| 18 | `vol_of_vol` | Vol-of-vol | std / mean of the rolling-W close-to-close vol over the last W readings (scale-free). Needs about 2W of history. | 2 | risk |
| 19 | `bipower_variation` | Bipower volatility | sqrt( (π/2) · mean( abs(r_i)·abs(r_(i−1)) ) ) over adjacent pairs; jump-robust | 2 | risk |
| 20 | `jump_share` | Jump share | max(0, 1 − BV / RV) in %, RV = mean(r²), BV = (π/2)·mean(abs(r_i)·abs(r_(i−1))). **Coarse: many exact zeros.** | 2 | risk |
| 21 | `overnight_gap_vol` | Overnight gap volatility | std( ln(O_t / C_(t−1)) ) over the window | 2 | risk |
| 22 | `open_to_close_vol` | Intraday (open-to-close) volatility | std( ln(C_t / O_t) ) over the window | 2 | risk |

## 3. Tail risk and drawdown (5), folder `tail_risk/`

Drawdown path: prices P_(t−W) … P_t, running peak inside the window, `dd_i = 1 − P_i / peak_i` (≥ 0), reported in % as a **positive depth**.

| # | id | Name | Definition | Min W | Dir |
|---|---|---|---|---|---|
| 23 | `max_drawdown` | Max drawdown | max(dd) ×100 | 1 | risk |
| 24 | `current_drawdown` | Current drawdown | dd_t ×100 | 1 | risk |
| 25 | `drawdown_duration` | Drawdown duration | rows since the latest in-window peak (0 at a new high) | 1 | risk |
| 26 | `ulcer_index` | Ulcer index | sqrt( mean(dd²) ) ×100 | 1 | risk |
| 27 | `pain_index` | Pain index | mean(dd) ×100 | 1 | risk |

## 4. Risk-adjusted (5), folder `risk_adjusted/`

No risk-free rate is subtracted, and none are annualized with a nonlinear exponent.

| # | id | Name | Definition | Min W | Dir |
|---|---|---|---|---|---|
| 28 | `sharpe` | Sharpe (no risk-free) | mean(r) / std(r) × √252 | 2 | good |
| 29 | `sortino` | Sortino (no risk-free) | mean(r) / sqrt(mean(min(r,0)²)) × √252; NaN if no losing days | 2 | good |
| 30 | `calmar` | Calmar | window return R = P_t/P_(t−W) − 1, divided by max drawdown depth; NaN if depth = 0 | 1 | good |
| 31 | `martin_ratio` | Martin ratio | R divided by ulcer index; NaN if 0 | 1 | good |
| 32 | `gain_to_pain` | Gain-to-pain | sum(r) / abs(sum(r where r<0)); NaN if no losses | 1 | good |

## 5. Serial dependence (4), folder `serial_dependence/`

| # | id | Name | Definition | Min W | Dir |
|---|---|---|---|---|---|
| 33 | `autocorr_lag1` | Lag-1 autocorrelation | correlation of (r_i, r_(i−1)) over the window | 3 | neutral |
| 34 | `volatility_clustering` | Volatility clustering | lag-1 autocorrelation of r² | 3 | risk |
| 35 | `runs_test_z` | Runs test Z | Wald-Wolfowitz Z of the up/down sequence; NaN unless both up and down days exist | 2 | neutral |
| 36 | `trend_efficiency` | Trend efficiency | abs(ln(P_t/P_(t−W))) / sum(abs(L)); 1 = straight line, 0 = pure noise | 1 | neutral |

## 6. Volume and liquidity (9), folder `volume_liquidity/`

| # | id | Name | Definition | Min W | Dir |
|---|---|---|---|---|---|
| 37 | `volume` | Volume, annualized (existing) | mean(V) × 252 | 1 | neutral |
| 38 | `dollar_volume` | Dollar volume, annualized | mean(DV) × 252, raw close × raw volume | 1 | neutral |
| 39 | `relative_volume_zscore` | Relative volume z-score | (V_t − mean(V)) / std(V), over the window | 2 | neutral |
| 40 | `volume_volatility` | Volume volatility | std(V) / mean(V) over the window | 2 | neutral |
| 41 | `amihud_illiquidity` | Amihud illiquidity | mean( abs(r_i) / DV_i ) ×10⁶; rows with zero volume skipped | 1 | risk |
| 42 | `roll_spread` | Roll spread | 2·sqrt(−cov(r_i, r_(i−1))) in %; **blank when the covariance is ≥ 0** | 3 | risk |
| 43 | `corwin_schultz_spread` | Corwin-Schultz spread | mean of the daily two-bar high-low estimates over the window; **blank when the mean is negative** | 2 | risk |
| 44 | `volume_return_correlation` | Volume-move correlation | correlation(V_i, abs(r_i)) | 3 | neutral |
| 45 | `up_down_volume_ratio` | Up/down volume ratio | sum(V on r>0 days) / sum(V on r<0 days); NaN if no down days | 2 | neutral |

## 7. Market-relative (9), folder `market_relative/` (needs benchmark returns `b`)

| # | id | Name | Definition | Min W | Dir |
|---|---|---|---|---|---|
| 46 | `beta` | Beta | cov(r, b) / var(b) | 3 | neutral |
| 47 | `downside_beta` | Downside beta | cov(r, b) / var(b), using only days with b < 0 (needs ≥ 2 such days) | 3 | risk |
| 48 | `correlation` | Correlation | corr(r, b) | 3 | neutral |
| 49 | `r_squared` | R² | corr(r, b)² | 3 | neutral |
| 50 | `idiosyncratic_vol` | Idiosyncratic volatility | std( r − beta·b ) × √252, beta from row 47 (closed form, no regression fit) | 3 | risk |
| 51 | `tracking_error` | Tracking error | std( r − b ) × √252 | 2 | risk |
| 52 | `information_ratio` | Information ratio | mean(r − b) / std(r − b) × √252 | 2 | good |
| 53 | `up_capture` | Up capture | mean of r on days when b>0, divided by mean of b on those days, ×100 | 2 | good |
| 54 | `down_capture` | Down capture | mean of r on days when b<0, divided by mean of b on those days, ×100 (lower is better) | 2 | risk |

## Notes

**A. Dropped: `mean_log_return`.** It ranked every date in the same order as `rolling_return` (rank correlation 1.0 on AAPL at W = 5, 30 and 252), so it added a duplicate line and no information.

**B. Near-duplicates (kept, but expect overlapping lines).** `coefficient_of_variation` is close to the inverse of `sharpe`. `r_squared` is close to `correlation` when correlation is positive. `ulcer_index` and `pain_index`, and `idiosyncratic_vol` and `tracking_error`, move together.

**C. Coarse metrics (many ties or blanks, so their percentiles look steppy).** `jump_share`, `hit_rate`, `drawdown_duration`, `runs_test_z`, `roll_spread`, `corwin_schultz_spread`.

**D. Judgment calls accepted:** zero is the up/down split (hit rate, gain/loss ratio, downside deviation, Sortino, up/down volume, capture ratios, downside beta); no risk-free rate in Sharpe and Sortino.

**E. Data columns needed:** adjClose (nearly all), adjOpen/adjHigh/adjLow (Parkinson, Garman-Klass, Rogers-Satchell, overnight gap, open-to-close, Corwin-Schultz), adjVolume, raw close and raw volume (dollar volume, Amihud), benchmark returns (market-relative group).

**F. Known data caveat:** 27 days in 1984-85 have high = low, so range-based metrics (13, 14, 15, 43) are unreliable there. `core/data/validation.py` will flag those rows so the metrics return blank for them.
