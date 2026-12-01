"""Shared constants copied from the dashboard."""

REQUIRED_COLUMNS = [
    "date",
    "ticker",
    "open",
    "high",
    "low",
    "close",
    "volume",
]

OHLC_COLUMNS = ["open", "high", "low", "close"]

TRADING_DAYS = 252

PERFORMANCE_COLUMNS = [
    ("total_return", "Total return"),
    ("cagr", "CAGR"),
    ("mean_ann", "Annualized arithmetic mean"),
    ("vol_ann", "Annualized volatility"),
    ("sharpe_rf0", "Sharpe ratio (rf = 0)"),
    ("max_drawdown", "Maximum drawdown"),
    ("best_day", "Best daily return"),
    ("worst_day", "Worst daily return"),
    ("pct_up_days", "Positive-return days"),
    ("n_returns", "Valid daily returns"),
]

PERCENT_METRICS = {
    "total_return",
    "cagr",
    "mean_ann",
    "vol_ann",
    "max_drawdown",
    "best_day",
    "worst_day",
    "pct_up_days",
}
