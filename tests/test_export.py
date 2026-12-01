import csv
from datetime import date
from io import BytesIO

import numpy as np
import pandas as pd
from openpyxl import load_workbook

from financial_analytics.export import (
    asset_performance_frame,
    build_excel_report,
    daily_asset_return_frame,
    frame_to_csv_bytes,
    normalized_source_frame,
    portfolio_path_frame,
    portfolio_risk_csv_frame,
    portfolio_weight_frame,
)
from financial_analytics.performance import performance_table
from financial_analytics.portfolio import portfolio_daily_returns
from financial_analytics.validation import validation_flags, validation_summary


def _error_counts(flags):
    from financial_analytics.validation import VALIDATION_CHECKS

    errors = [name for name, severity, _ in VALIDATION_CHECKS if severity == "Error"]
    warnings = [name for name, severity, _ in VALIDATION_CHECKS if severity == "Warning"]
    rows_with_errors = flags[errors].any(axis=1)
    warning_only = flags[warnings].any(axis=1) & ~rows_with_errors
    clean = ~rows_with_errors & ~flags[warnings].any(axis=1)
    return int(rows_with_errors.sum()), int(warning_only.sum()), int(clean.sum())


def test_workbook_csv_headers_unavailable_and_selected_weights(gap_prices):
    flags = validation_flags(gap_prices)
    summary = validation_summary(flags)
    performance = performance_table(gap_prices, flags)
    errors, warnings, clean = _error_counts(flags)
    dates = pd.bdate_range("2024-03-01", periods=3)
    panel = pd.DataFrame(
        {"BETA": [100.0, 90.0, 99.0], "ALPHA": [100.0, 110.0, 121.0]},
        index=dates,
    )
    daily, _excluded = portfolio_daily_returns(panel, pd.Series({"BETA": 0.4, "ALPHA": 0.6}))
    state = {
        "assets": ["BETA", "ALPHA"],
        "entered_percents": {"BETA": 40.0, "ALPHA": 60.0},
        "fractions": pd.Series({"BETA": 0.4, "ALPHA": 0.6}),
        "weight_error": None,
        "daily": daily,
        "metrics": {
            "status": "Analyzed",
            "reason": "",
            "n_returns": 2,
            "total_return": float((1.02 * 1.10) - 1),
            "mean_ann": 0.06 * 252,
            "vol_ann": 0.2,
            "sharpe_rf0": 1.5,
            "max_drawdown": 0.0,
            "best_day": 0.10,
            "worst_day": 0.02,
            "pct_up_days": 1.0,
            "var_95": 0.088,
            "cvar_95": 0.10,
        },
    }
    workbook = load_workbook(BytesIO(build_excel_report(
        gap_prices, flags, summary, errors, warnings, clean, performance, state
    )))
    assert workbook.sheetnames == [
        "Overview",
        "Data_Quality",
        "Asset_Performance",
        "Daily_Returns",
        "Portfolio",
        "Portfolio_Risk",
    ]
    headers = [cell.value for cell in workbook["Asset_Performance"][1]]
    total_column = headers.index("Total return") + 1
    assert workbook["Asset_Performance"].cell(2, total_column).value == "Unavailable"
    assert [workbook["Portfolio"].cell(row, 1).value for row in range(4, 6)] == ["BETA", "ALPHA"]
    assert workbook["Portfolio"].cell(5, 3).value == 0.6
    assert workbook["Portfolio_Risk"]["B2"].value == "BETA, ALPHA"

    frames = {
        "normalized_source_data.csv": normalized_source_frame(gap_prices, flags),
        "asset_performance.csv": asset_performance_frame(performance, textual=True),
        "daily_asset_returns.csv": daily_asset_return_frame(gap_prices, flags)[0],
        "portfolio_daily_performance.csv": portfolio_path_frame(daily),
        "portfolio_risk.csv": portfolio_risk_csv_frame(state),
        "portfolio_weights.csv": portfolio_weight_frame(state),
    }
    for file_name, table in frames.items():
        text = frame_to_csv_bytes(table).decode("utf-8")
        assert text.splitlines()[0] == ",".join(table.columns), file_name
    assert "Unavailable" in frames["asset_performance.csv"].loc[
        frames["asset_performance.csv"]["Ticker"] == "GAP", "Total return"
    ].item()
    assert np.isclose(
        frames["portfolio_weights.csv"].loc[
            frames["portfolio_weights.csv"]["Asset"] == "ALPHA", "Weight used"
        ].item(),
        0.6,
    )


def _workbook(frame, portfolio_state):
    flags = validation_flags(frame)
    summary = validation_summary(flags)
    performance = performance_table(frame, flags)
    errors, warnings, clean = _error_counts(flags)
    payload = build_excel_report(
        frame, flags, summary, errors, warnings, clean, performance, portfolio_state
    )
    return load_workbook(BytesIO(payload)), flags, performance


def test_csv_columns_row_counts_and_blank_missing_values(gap_prices):
    flags = validation_flags(gap_prices)
    source = normalized_source_frame(gap_prices, flags)
    assert list(source.columns) == [
        "Date", "Ticker", "Open", "High", "Low", "Close", "Volume", "Issues",
    ]
    assert len(source) == 5
    assert source["Issues"].tolist() == ["", "", "missing_ohlc", "", ""]

    returns, omitted = daily_asset_return_frame(gap_prices, flags)
    assert omitted == []
    assert list(returns.columns) == ["Date", "Ticker", "Daily return"]
    assert len(returns) == 5
    parsed = list(csv.reader(frame_to_csv_bytes(returns).decode("utf-8").splitlines()))
    assert parsed[0] == ["Date", "Ticker", "Daily return"]
    assert [row[0] for row in parsed[1:]] == [
        "2024-01-02", "2024-01-03", "2024-01-04", "2024-01-05", "2024-01-08",
    ]
    exported_returns = [row[2] for row in parsed[1:]]
    assert exported_returns[0] == ""
    assert exported_returns[2] == ""
    assert exported_returns[3] == ""
    assert np.isclose(float(exported_returns[1]), 0.10)
    assert np.isclose(float(exported_returns[4]), 0.10)

    performance = asset_performance_frame(performance_table(gap_prices, flags), textual=True)
    assert list(performance.columns)[:4] == ["Ticker", "Status", "Reason", "Source rows"]
    assert len(performance) == 1
    assert performance.loc[0, "Total return"] == "Unavailable"
    assert performance.loc[0, "CAGR"] == "Unavailable"
    assert performance.loc[0, "Maximum drawdown"] == "Unavailable"
    assert performance.loc[0, "Valid daily returns"] == "2"

    dates = pd.bdate_range("2024-03-01", periods=3)
    panel = pd.DataFrame({"A": [100.0, 110.0, 121.0], "B": [100.0, 90.0, 99.0]}, index=dates)
    daily, _excluded = portfolio_daily_returns(panel, pd.Series({"A": 0.6, "B": 0.4}))
    path = portfolio_path_frame(daily)
    assert list(path.columns) == ["Date", "Daily portfolio return", "Cumulative index"]
    assert len(path) == 2
    assert np.isclose(path["Daily portfolio return"].tolist(), [0.02, 0.10]).all()
    assert np.isclose(path["Cumulative index"].tolist(), [102.0, 102.0 * 1.10]).all()


def test_excel_date_percent_formats_freeze_and_filter(price_frame, make_bar):
    rows = []
    for day, close_a, close_b in zip(
        pd.bdate_range("2024-06-03", periods=2),
        [100.0, 110.0],
        [200.0, 180.0],
    ):
        rows.append(make_bar(day, "AAA", close_a))
        rows.append(make_bar(day, "BBB", close_b))
    frame = price_frame(rows)
    panel = pd.DataFrame(
        {"AAA": [100.0, 110.0], "BBB": [200.0, 180.0]},
        index=pd.bdate_range("2024-06-03", periods=2),
    )
    fractions = pd.Series({"AAA": 0.6, "BBB": 0.4})
    daily, _excluded = portfolio_daily_returns(panel, fractions)
    state = {
        "assets": ["AAA", "BBB"],
        "entered_percents": {"AAA": 60.0, "BBB": 40.0},
        "fractions": fractions,
        "weight_error": None,
        "daily": daily,
        "metrics": {
            "status": "Not analyzed",
            "reason": "Fewer than two dates have a valid return for every selected asset.",
            "n_returns": 1,
            "total_return": np.nan,
            "mean_ann": np.nan,
            "vol_ann": np.nan,
            "sharpe_rf0": np.nan,
            "max_drawdown": np.nan,
            "best_day": 0.02,
            "worst_day": 0.02,
            "pct_up_days": 1.0,
            "var_95": np.nan,
            "cvar_95": np.nan,
        },
    }
    workbook, _flags, performance = _workbook(frame, state)
    assert workbook.sheetnames == [
        "Overview",
        "Data_Quality",
        "Asset_Performance",
        "Daily_Returns",
        "Portfolio",
        "Portfolio_Risk",
    ]

    overview = workbook["Overview"]
    assert overview.freeze_panes == "A2"
    assert overview.auto_filter.ref == "A1:B10"
    assert isinstance(overview["B2"].value, date)
    assert overview["B2"].number_format == "YYYY-MM-DD"
    assert overview["B4"].number_format == "YYYY-MM-DD"
    assert overview["B5"].number_format == "YYYY-MM-DD"

    quality = workbook["Data_Quality"]
    assert quality.freeze_panes == "A2"
    assert quality.auto_filter.ref == "A1:E11"
    assert quality["A17"].value == "No problematic records."

    asset = workbook["Asset_Performance"]
    assert asset.freeze_panes == "A2"
    assert asset.auto_filter.ref is not None
    headers = [cell.value for cell in asset[1]]
    total_column = headers.index("Total return") + 1
    assert np.isclose(asset.cell(2, total_column).value, 0.10)
    assert asset.cell(2, total_column).number_format == "0.00%"
    assert np.isclose(asset.cell(3, total_column).value, -0.10)
    assert asset.cell(3, total_column).number_format == "0.00%"
    assert np.isclose(performance.loc["AAA", "total_return"], 0.10)

    returns = workbook["Daily_Returns"]
    assert returns.freeze_panes == "A2"
    assert returns.auto_filter.ref == "A1:C5"
    assert pd.Timestamp(returns["A2"].value).date() == date(2024, 6, 3)
    assert returns["A2"].number_format == "YYYY-MM-DD"
    assert returns["C2"].value is None
    assert np.isclose(returns["C3"].value, 0.10)
    assert returns["C3"].number_format == "0.00%"

    portfolio = workbook["Portfolio"]
    assert portfolio["C4"].value == 0.6
    assert portfolio["C4"].number_format == "0.00%"
    assert pd.Timestamp(portfolio["A9"].value).date() == date(2024, 6, 4)
    assert portfolio["A9"].number_format == "YYYY-MM-DD"
    assert np.isclose(portfolio["B9"].value, 0.02)
    assert portfolio["B9"].number_format == "0.00%"
    assert portfolio.freeze_panes == "A9"
    assert portfolio.auto_filter.ref == "A8:C9"

    risk = workbook["Portfolio_Risk"]
    assert risk.freeze_panes == "A2"
    assert risk.auto_filter.ref == "A1:B15"
    labels = {risk.cell(row, 1).value: risk.cell(row, 2).value for row in range(2, 16)}
    assert labels["Total portfolio return"] == "Unavailable"
    assert labels["Historical VaR 95%"] == "Unavailable"
    assert labels["Overlapping returns"] == 1
    assert risk.cell(10, 2).number_format == "0.00%"
    assert risk.cell(15, 2).number_format == "#,##0"


def test_invalid_weights_do_not_fabricate_portfolio_results(price_frame, make_bar):
    frame = price_frame(
        [
            make_bar("2024-06-03", "AAA", 100.0),
            make_bar("2024-06-04", "AAA", 110.0),
            make_bar("2024-06-03", "BBB", 200.0),
            make_bar("2024-06-04", "BBB", 180.0),
        ]
    )
    error = "Weights sum to 110.00%, not 100%. They were not rescaled."
    state = {
        "assets": ["AAA", "BBB"],
        "entered_percents": {"AAA": 60.0, "BBB": 50.0},
        "fractions": None,
        "weight_error": error,
        "daily": None,
        "metrics": None,
    }
    workbook, _flags, _performance = _workbook(frame, state)
    portfolio = workbook["Portfolio"]
    assert error in portfolio["A1"].value
    assert "Portfolio returns were not calculated" in portfolio["A1"].value
    assert "Entered weights were left unchanged" in portfolio["A1"].value
    assert portfolio["C4"].value == "Not used"
    assert portfolio["C5"].value == "Not used"
    assert [portfolio.cell(8, column).value for column in range(1, 4)] == [
        "Date",
        "Daily portfolio return",
        "Cumulative index",
    ]
    assert [portfolio.cell(9, column).value for column in range(1, 4)] == [None, None, None]

    risk = workbook["Portfolio_Risk"]
    values = {risk.cell(row, 1).value: risk.cell(row, 2).value for row in range(2, 16)}
    assert values["Status"] == "Not calculated"
    assert values["Explanation"] == error
    assert values["Total portfolio return"] == "Unavailable"
    assert values["Historical VaR 95%"] == "Unavailable"
    assert values["Historical CVaR 95%"] == "Unavailable"
    assert values["Overlapping returns"] == "Unavailable"

    path_csv = frame_to_csv_bytes(portfolio_path_frame(state["daily"])).decode("utf-8")
    assert path_csv.strip() == "Date,Daily portfolio return,Cumulative index"
    risk_csv = portfolio_risk_csv_frame(state)
    assert risk_csv.loc[risk_csv["Metric"] == "Total portfolio return", "Value"].item() == "Unavailable"
    assert "0.02" not in path_csv
    assert 0.02 not in set(risk_csv["Value"])
