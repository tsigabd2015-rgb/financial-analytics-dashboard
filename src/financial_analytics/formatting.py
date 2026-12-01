"""Display formatting copied from the dashboard."""

import pandas as pd

from financial_analytics.config import PERCENT_METRICS

EXPORT_PERCENT_KEYS = PERCENT_METRICS | {"var_95", "cvar_95"}


def format_performance_value(column: str, value) -> str:
    if pd.isna(value):
        return "Unavailable"
    if column == "n_returns":
        return f"{int(value)}"
    if column == "sharpe_rf0":
        return f"{value:.2f}"
    if column in PERCENT_METRICS:
        return f"{value:.2%}"
    return f"{value}"


def export_metric_value(column: str, value):
    """Numeric metric, or the label Unavailable when it was not calculated."""
    if pd.isna(value):
        return "Unavailable"
    if column == "n_returns":
        return int(value)
    return float(value)


def format_export_metric(column: str, value) -> str:
    """Text form used in CSV files."""
    if pd.isna(value):
        return "Unavailable"
    if column == "n_returns":
        return f"{int(value)}"
    if column == "sharpe_rf0":
        return f"{float(value):.2f}"
    if column in EXPORT_PERCENT_KEYS:
        return f"{float(value):.2%}"
    return f"{value}"
