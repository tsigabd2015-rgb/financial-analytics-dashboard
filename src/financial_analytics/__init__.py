"""Reusable calculations for the financial analytics dashboard.

Importing this package does not start Streamlit.
"""

from financial_analytics.charts import (
    correlation_figure,
    cumulative_figure,
    cumulative_index,
    drawdown_figure,
    drawdown_series,
    price_figure,
    visualization_closes,
)
from financial_analytics.config import (
    OHLC_COLUMNS,
    PERCENT_METRICS,
    PERFORMANCE_COLUMNS,
    REQUIRED_COLUMNS,
    TRADING_DAYS,
)
from financial_analytics.data_io import prepare_market_data, read_market_file
from financial_analytics.export import (
    asset_performance_frame,
    build_excel_report,
    daily_asset_return_frame,
    frame_to_csv_bytes,
    normalized_source_frame,
    portfolio_path_frame,
    portfolio_risk_csv_frame,
    portfolio_risk_frame,
    portfolio_weight_frame,
)
from financial_analytics.formatting import format_export_metric, format_performance_value
from financial_analytics.performance import asset_performance, performance_table
from financial_analytics.portfolio import (
    equal_weight_percents,
    historical_var_cvar,
    portfolio_daily_returns,
    portfolio_metrics,
    weight_fractions,
)
from financial_analytics.sample import generate_sample_data
from financial_analytics.series import eligible_close_series
from financial_analytics.validation import issue_labels, validation_flags, validation_summary

__all__ = [
    "OHLC_COLUMNS",
    "PERCENT_METRICS",
    "PERFORMANCE_COLUMNS",
    "REQUIRED_COLUMNS",
    "TRADING_DAYS",
    "asset_performance",
    "asset_performance_frame",
    "build_excel_report",
    "correlation_figure",
    "cumulative_figure",
    "cumulative_index",
    "daily_asset_return_frame",
    "drawdown_figure",
    "drawdown_series",
    "eligible_close_series",
    "equal_weight_percents",
    "format_export_metric",
    "format_performance_value",
    "frame_to_csv_bytes",
    "generate_sample_data",
    "historical_var_cvar",
    "issue_labels",
    "normalized_source_frame",
    "performance_table",
    "portfolio_daily_returns",
    "portfolio_metrics",
    "portfolio_path_frame",
    "portfolio_risk_csv_frame",
    "portfolio_risk_frame",
    "portfolio_weight_frame",
    "prepare_market_data",
    "price_figure",
    "read_market_file",
    "validation_flags",
    "validation_summary",
    "visualization_closes",
    "weight_fractions",
]
