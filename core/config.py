"""Project-wide constants shared by the metric engine. Pure Python: never imports streamlit."""

# Trading days per year, used to annualize volatility and volume.
TRADING_DAYS_PER_YEAR = 252

# Minimum number of valid raw observations (including the current one) a percentile
# needs before it is shown. 1 reproduces the current app exactly (the first reading
# is always 100.0, the second 50.0 or 100.0, and so on). Raise it (e.g. to 252) to
# hide those meaningless early values; this is the only place to change it.
PERCENTILE_MIN_HISTORY = 1

# The only benchmarks a market-relative metric may be measured against (S&P index family, in the
# order the picker shows them). The UI offers exactly these, and the data layer refuses anything else.
BENCHMARK_SYMBOLS = ("XLG", "OEF", "SPY", "IJH", "IJR")
