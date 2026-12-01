"""Asset performance metrics copied from the dashboard."""

import numpy as np
import pandas as pd

from financial_analytics.config import PERFORMANCE_COLUMNS, TRADING_DAYS
from financial_analytics.series import eligible_close_series
from financial_analytics.validation import VALIDATION_CHECKS


def _empty_metrics() -> dict:
    return {key: np.nan for key, _ in PERFORMANCE_COLUMNS}


def asset_performance(asset: pd.DataFrame, asset_flags: pd.DataFrame) -> dict:
    """Metrics for one asset. The source rows are not changed."""
    result = _empty_metrics()
    result.update(
        {
            "status": "Not analyzed",
            "reason": "",
            "rows": int(len(asset)),
            "excluded_rows": 0,
            "eligible_closes": 0,
        }
    )

    if asset_flags["duplicate_date_ticker"].any():
        result["reason"] = (
            "Duplicate date-ticker rows. No copy was selected, so returns "
            "were not calculated."
        )
        return result

    ordered = asset.sort_values("date", kind="mergesort")
    ordered_flags = asset_flags.loc[ordered.index]
    error_names = [name for name, severity, _ in VALIDATION_CHECKS if severity == "Error"]
    row_error = ordered_flags[error_names].any(axis=1)
    result["excluded_rows"] = int(row_error.sum())

    close = eligible_close_series(asset, asset_flags)
    if close is None:
        result["reason"] = (
            "Dates are not unique after sorting. Returns were not calculated."
        )
        return result

    result["eligible_closes"] = int(close.notna().sum())
    if result["excluded_rows"]:
        result["reason"] = (
            f"{result['excluded_rows']} row(s) failed validation and remain in the data. "
            "Their closing prices were not used, and missing closes were not forward-filled."
        )

    if result["eligible_closes"] < 2:
        result["reason"] = (
            f"{result['reason']} ".strip()
            + " Fewer than two eligible closing prices, so a return cannot be calculated."
        ).strip()
        return result

    daily = close.pct_change(fill_method=None).dropna()
    n_returns = int(daily.shape[0])
    if n_returns < 1:
        result["reason"] = (
            f"{result['reason']} ".strip()
            + " Eligible closes are not consecutive, so no daily return was formed."
        ).strip()
        return result

    result["status"] = "Analyzed"
    result["n_returns"] = n_returns
    result["mean_ann"] = float(daily.mean() * TRADING_DAYS)
    result["best_day"] = float(daily.max())
    result["worst_day"] = float(daily.min())
    result["pct_up_days"] = float((daily > 0).sum() / n_returns)

    vol_daily = float(daily.std(ddof=1)) if n_returns >= 2 else np.nan
    if n_returns < 2 or np.isnan(vol_daily):
        result["reason"] = (
            f"{result['reason']} ".strip()
            + " Volatility and the Sharpe ratio need at least two daily returns."
        ).strip()
    elif vol_daily == 0:
        result["vol_ann"] = 0.0
        result["reason"] = (
            f"{result['reason']} ".strip()
            + " Volatility is zero, so the Sharpe ratio is unavailable rather than infinite."
        ).strip()
    else:
        result["vol_ann"] = float(vol_daily * np.sqrt(TRADING_DAYS))
        result["sharpe_rf0"] = float(daily.mean() / vol_daily * np.sqrt(TRADING_DAYS))

    valid_closes = close.dropna()
    first, last = valid_closes.index[0], valid_closes.index[-1]
    path_complete = bool(close.loc[first:last].notna().all())
    if not path_complete:
        result["reason"] = (
            f"{result['reason']} ".strip()
            + " Missing or ineligible closes sit inside the price path, so total return, "
            "CAGR, and maximum drawdown are unavailable."
        ).strip()
        return result

    initial = float(valid_closes.iloc[0])
    final = float(valid_closes.iloc[-1])
    result["total_return"] = final / initial - 1
    result["cagr"] = (final / initial) ** (TRADING_DAYS / n_returns) - 1
    drawdown = close / close.cummax() - 1
    result["max_drawdown"] = float(drawdown.min())
    return result


def performance_table(frame: pd.DataFrame, frame_flags: pd.DataFrame) -> pd.DataFrame:
    """One row per asset. The loaded frame is not filtered or edited."""
    records = []
    for ticker in frame["ticker"].dropna().unique():
        asset_index = frame.index[frame["ticker"] == ticker]
        metrics = asset_performance(frame.loc[asset_index], frame_flags.loc[asset_index])
        metrics["ticker"] = ticker
        records.append(metrics)
    if not records:
        return pd.DataFrame()
    table = pd.DataFrame(records).set_index("ticker")
    table.index.name = "ticker"
    return table
