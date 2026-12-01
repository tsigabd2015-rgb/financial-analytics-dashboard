"""CSV and Excel export copied from the dashboard."""

from datetime import date, datetime
from io import BytesIO

import numpy as np
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from financial_analytics.config import PERFORMANCE_COLUMNS
from financial_analytics.formatting import export_metric_value, format_export_metric
from financial_analytics.portfolio import portfolio_wealth_index
from financial_analytics.series import eligible_close_series
from financial_analytics.validation import issue_labels

HEADER_FILL = PatternFill("solid", fgColor="1F4E79")
HEADER_FONT = Font(bold=True, color="FFFFFF")
SECTION_FONT = Font(bold=True, size=12, color="1F4E79")

ASSET_EXPORT_COLUMNS = [
    ("Ticker", None),
    ("Status", None),
    ("Reason", None),
    ("Source rows", "#,##0"),
    ("Excluded rows", "#,##0"),
    ("Eligible closes", "#,##0"),
    ("Total return", "0.00%"),
    ("CAGR", "0.00%"),
    ("Annualized arithmetic mean", "0.00%"),
    ("Annualized volatility", "0.00%"),
    ("Sharpe ratio (rf = 0)", "0.00"),
    ("Maximum drawdown", "0.00%"),
    ("Best daily return", "0.00%"),
    ("Worst daily return", "0.00%"),
    ("Positive-return days", "0.00%"),
    ("Valid daily returns", "#,##0"),
]


def excel_cell_value(value):
    if value is None:
        return None
    if isinstance(value, (float, np.floating)):
        if np.isnan(value):
            return None
        return float(value)
    if isinstance(value, (int, np.integer)) and not isinstance(value, bool):
        return int(value)
    if isinstance(value, pd.Timestamp):
        if pd.isna(value):
            return None
        return value.date()
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    try:
        if pd.isna(value):
            return None
    except TypeError:
        return value
    return value


def frame_to_csv_bytes(frame: pd.DataFrame) -> bytes:
    exported = frame.copy()
    for column in exported.columns:
        if pd.api.types.is_datetime64_any_dtype(exported[column]):
            exported[column] = exported[column].dt.strftime("%Y-%m-%d")
        else:
            exported[column] = exported[column].map(
                lambda item: item.isoformat() if isinstance(item, date) else item
            )
    return exported.to_csv(index=False).encode("utf-8")


def normalized_source_frame(frame: pd.DataFrame, frame_flags: pd.DataFrame) -> pd.DataFrame:
    """Parsed source rows. Every record stays, including records that fail validation."""
    exported = pd.DataFrame(
        {
            "Date": frame["date"],
            "Ticker": frame["ticker"],
            "Open": frame["open"],
            "High": frame["high"],
            "Low": frame["low"],
            "Close": frame["close"],
            "Volume": frame["volume"],
            "Issues": issue_labels(frame_flags).to_numpy(),
        }
    )
    return exported


def asset_performance_frame(performance: pd.DataFrame, textual: bool = False) -> pd.DataFrame:
    columns = [name for name, _ in ASSET_EXPORT_COLUMNS]
    if performance.empty:
        return pd.DataFrame(columns=columns)
    rows = []
    metric_keys = {label: key for key, label in PERFORMANCE_COLUMNS}
    for ticker, row in performance.iterrows():
        record = {
            "Ticker": str(ticker),
            "Status": row["status"],
            "Reason": row["reason"],
            "Source rows": int(row["rows"]),
            "Excluded rows": int(row["excluded_rows"]),
            "Eligible closes": int(row["eligible_closes"]),
        }
        for label, key in metric_keys.items():
            if label == "Sharpe ratio (rf = 0)":
                stored = "Sharpe ratio (rf = 0)"
            else:
                stored = label
            value = row[key]
            record[stored] = format_export_metric(key, value) if textual else export_metric_value(key, value)
        rows.append(record)
    return pd.DataFrame(rows, columns=columns)


def daily_asset_return_frame(
    frame: pd.DataFrame,
    frame_flags: pd.DataFrame,
) -> tuple[pd.DataFrame, list[str]]:
    """Simple returns from eligible closes. Missing returns stay missing."""
    records = []
    omitted = []
    for ticker in frame["ticker"].dropna().unique():
        name = str(ticker)
        asset_index = frame.index[frame["ticker"] == ticker]
        close = eligible_close_series(frame.loc[asset_index], frame_flags.loc[asset_index])
        if close is None:
            omitted.append(name)
            continue
        returns = close.pct_change(fill_method=None)
        for timestamp, value in returns.items():
            records.append(
                {
                    "Date": pd.Timestamp(timestamp).date(),
                    "Ticker": name,
                    "Daily return": None if pd.isna(value) else float(value),
                }
            )
    return pd.DataFrame(records, columns=["Date", "Ticker", "Daily return"]), omitted


def portfolio_weight_frame(state: dict) -> pd.DataFrame:
    rows = []
    fractions = state["fractions"]
    usable = fractions is not None and not state["weight_error"]
    for name in state["assets"]:
        entered = state["entered_percents"].get(name)
        used = None
        if usable and name in fractions.index:
            used = float(fractions[name])
        rows.append(
            {
                "Asset": name,
                "Entered weight": None if entered is None else float(entered) / 100,
                "Weight used": used if used is not None else "Not used",
            }
        )
    return pd.DataFrame(rows, columns=["Asset", "Entered weight", "Weight used"])


def portfolio_path_frame(daily: pd.Series | None) -> pd.DataFrame:
    columns = ["Date", "Daily portfolio return", "Cumulative index"]
    if daily is None or len(daily) == 0:
        return pd.DataFrame(columns=columns)
    wealth = portfolio_wealth_index(daily)
    return pd.DataFrame(
        {
            "Date": [pd.Timestamp(timestamp).date() for timestamp in daily.index],
            "Daily portfolio return": [float(value) for value in daily.to_numpy()],
            "Cumulative index": [float(value) for value in wealth.to_numpy()],
        }
    )


def portfolio_risk_frame(state: dict) -> pd.DataFrame:
    fields = [
        ("total_return", "Total portfolio return"),
        ("mean_ann", "Annualized arithmetic mean"),
        ("vol_ann", "Annualized volatility"),
        ("sharpe_rf0", "Sharpe ratio (rf = 0)"),
        ("max_drawdown", "Maximum drawdown"),
        ("best_day", "Best daily return"),
        ("worst_day", "Worst daily return"),
        ("pct_up_days", "Positive-return days"),
        ("var_95", "Historical VaR 95%"),
        ("cvar_95", "Historical CVaR 95%"),
        ("n_returns", "Overlapping returns"),
    ]
    assets = ", ".join(state["assets"]) if state["assets"] else "None"
    rows = [{"Metric": "Selected assets", "Value": assets}]
    metrics = state["metrics"]
    if metrics is None:
        rows.append({"Metric": "Status", "Value": "Not calculated"})
        rows.append(
            {
                "Metric": "Explanation",
                "Value": state["weight_error"] or "Portfolio returns were not calculated.",
            }
        )
        for _, label in fields:
            rows.append({"Metric": label, "Value": "Unavailable"})
        return pd.DataFrame(rows)
    rows.append({"Metric": "Status", "Value": metrics["status"]})
    rows.append(
        {
            "Metric": "Explanation",
            "Value": metrics["reason"] or "Calculated from overlapping daily portfolio returns.",
        }
    )
    for key, label in fields:
        rows.append({"Metric": label, "Value": export_metric_value(key, metrics[key])})
    return pd.DataFrame(rows)


def portfolio_risk_csv_frame(state: dict) -> pd.DataFrame:
    excel_frame = portfolio_risk_frame(state)
    key_by_label = {
        "Total portfolio return": "total_return",
        "Annualized arithmetic mean": "mean_ann",
        "Annualized volatility": "vol_ann",
        "Sharpe ratio (rf = 0)": "sharpe_rf0",
        "Maximum drawdown": "max_drawdown",
        "Best daily return": "best_day",
        "Worst daily return": "worst_day",
        "Positive-return days": "pct_up_days",
        "Historical VaR 95%": "var_95",
        "Historical CVaR 95%": "cvar_95",
        "Overlapping returns": "n_returns",
    }
    exported = excel_frame.copy()
    metrics = state["metrics"]

    def _text(row):
        key = key_by_label.get(row["Metric"])
        if key is None or metrics is None:
            return row["Value"]
        return format_export_metric(key, metrics[key])

    exported["Value"] = exported.apply(_text, axis=1)
    return exported


def problematic_frame(frame: pd.DataFrame, frame_flags: pd.DataFrame) -> pd.DataFrame:
    labels = issue_labels(frame_flags)
    mask = labels.ne("")
    columns = ["Date", "Ticker", "Open", "High", "Low", "Close", "Volume", "Issues"]
    if not bool(mask.any()):
        return pd.DataFrame(columns=columns)
    selected = frame.loc[mask]
    return pd.DataFrame(
        {
            "Date": selected["date"],
            "Ticker": selected["ticker"],
            "Open": selected["open"],
            "High": selected["high"],
            "Low": selected["low"],
            "Close": selected["close"],
            "Volume": selected["volume"],
            "Issues": labels.loc[mask].to_numpy(),
        },
        columns=columns,
    )


def _style_header(cell):
    cell.fill = HEADER_FILL
    cell.font = HEADER_FONT
    cell.alignment = Alignment(wrap_text=True, vertical="center")


def _apply_format(cell, number_format: str | None):
    if not number_format or cell.value is None or isinstance(cell.value, str):
        return
    if number_format == "YYYY-MM-DD" and isinstance(cell.value, date):
        cell.number_format = number_format
    elif isinstance(cell.value, (int, float)) and not isinstance(cell.value, bool):
        cell.number_format = number_format


def write_table(
    ws,
    start_row: int,
    frame: pd.DataFrame,
    formats: dict[str, str] | None = None,
    apply_filter: bool = False,
    freeze: bool = False,
) -> int:
    """Write a table and return the last row used."""
    formats = formats or {}
    headers = list(frame.columns)
    for column, header in enumerate(headers, start=1):
        cell = ws.cell(start_row, column, header)
        _style_header(cell)
    for row_offset, record in enumerate(frame.itertuples(index=False), start=1):
        for column, raw in enumerate(record, start=1):
            header = headers[column - 1]
            cell = ws.cell(start_row + row_offset, column, excel_cell_value(raw))
            _apply_format(cell, formats.get(header))
    last_row = start_row + len(frame)
    last_column = max(len(headers), 1)
    if apply_filter and len(frame) > 0 and headers:
        ws.auto_filter.ref = (
            f"A{start_row}:{get_column_letter(last_column)}{last_row}"
        )
    if freeze:
        ws.freeze_panes = f"A{start_row + 1}"
    for column, header in enumerate(headers, start=1):
        width = len(str(header))
        for row in range(start_row + 1, min(last_row, start_row + 40) + 1):
            value = ws.cell(row, column).value
            if value is not None:
                width = max(width, min(len(str(value)), 80))
        ws.column_dimensions[get_column_letter(column)].width = min(max(width + 2, 14), 72)
    ws.row_dimensions[start_row].height = 22
    return last_row


def write_metric_sheet(ws, rows: list[tuple], percent_labels: set[str], decimal_labels: set[str], integer_labels: set[str], date_labels: set[str]):
    frame = pd.DataFrame(rows, columns=["Item", "Value"])
    write_table(ws, 1, frame, apply_filter=True, freeze=True)
    for row in range(2, 2 + len(rows)):
        label = ws.cell(row, 1).value
        cell = ws.cell(row, 2)
        if label in date_labels:
            _apply_format(cell, "YYYY-MM-DD")
        elif label in percent_labels:
            _apply_format(cell, "0.00%")
        elif label in decimal_labels:
            _apply_format(cell, "0.00")
        elif label in integer_labels:
            _apply_format(cell, "#,##0")
    ws.column_dimensions["A"].width = 36
    ws.column_dimensions["B"].width = 88


def overview_rows(frame: pd.DataFrame, quality_summary: pd.DataFrame, error_count: int, warning_count: int, clean_count: int) -> list[tuple]:
    start = frame["date"].min()
    end = frame["date"].max()
    return [
        ("Report date", date.today()),
        ("Assets", int(frame["ticker"].nunique(dropna=True))),
        ("Start date", None if pd.isna(start) else pd.Timestamp(start).date()),
        ("End date", None if pd.isna(end) else pd.Timestamp(end).date()),
        ("Source records", int(len(frame))),
        ("Rows with errors", int(error_count)),
        ("Warning-only rows", int(warning_count)),
        ("Clean rows", int(clean_count)),
        ("Failed checks", int((quality_summary["Result"] != "Pass").sum())),
    ]


def build_excel_report(
    frame: pd.DataFrame,
    frame_flags: pd.DataFrame,
    quality_summary: pd.DataFrame,
    error_count: int,
    warning_count: int,
    clean_count: int,
    performance: pd.DataFrame,
    portfolio_state: dict,
) -> bytes:
    workbook = Workbook()
    workbook.properties.title = "Financial analytics report"
    workbook.properties.creator = "Financial Analytics Dashboard"

    overview = workbook.active
    overview.title = "Overview"
    write_metric_sheet(
        overview,
        overview_rows(frame, quality_summary, error_count, warning_count, clean_count),
        percent_labels=set(),
        decimal_labels=set(),
        integer_labels={"Assets", "Source records", "Rows with errors", "Warning-only rows", "Clean rows", "Failed checks"},
        date_labels={"Report date", "Start date", "End date"},
    )

    quality = workbook.create_sheet("Data_Quality")
    quality_last = write_table(
        quality,
        1,
        quality_summary,
        formats={"Affected rows": "#,##0"},
        apply_filter=False,
        freeze=False,
    )
    quality.cell(quality_last + 2, 1, "Error: the record fails a validation rule and remains in the source data.").font = SECTION_FONT
    quality.cell(
        quality_last + 3,
        1,
        "Warning: zero volume does not, by itself, make the open, high, low, or close invalid.",
    ).font = SECTION_FONT
    problems = problematic_frame(frame, frame_flags)
    problem_label = quality_last + 5
    quality.cell(problem_label, 1, "Problematic records").font = SECTION_FONT
    if problems.empty:
        quality.cell(problem_label + 1, 1, "No problematic records.")
        quality.auto_filter.ref = f"A1:{get_column_letter(len(quality_summary.columns))}{quality_last}"
        quality.freeze_panes = "A2"
    else:
        write_table(
            quality,
            problem_label + 1,
            problems,
            formats={
                "Date": "YYYY-MM-DD",
                "Open": "#,##0.00",
                "High": "#,##0.00",
                "Low": "#,##0.00",
                "Close": "#,##0.00",
                "Volume": "#,##0",
            },
            apply_filter=True,
            freeze=True,
        )
    quality.column_dimensions["A"].width = 42
    quality.column_dimensions["C"].width = 72

    asset_sheet = workbook.create_sheet("Asset_Performance")
    write_table(
        asset_sheet,
        1,
        asset_performance_frame(performance),
        formats={name: number_format for name, number_format in ASSET_EXPORT_COLUMNS if number_format},
        apply_filter=not performance.empty,
        freeze=True,
    )

    returns, omitted = daily_asset_return_frame(frame, frame_flags)
    returns_sheet = workbook.create_sheet("Daily_Returns")
    returns_start = 1
    if omitted:
        returns_sheet.cell(
            1,
            1,
            "Assets omitted because duplicate date-ticker rows blocked the return series: " + ", ".join(omitted),
        ).font = SECTION_FONT
        returns_start = 3
    write_table(
        returns_sheet,
        returns_start,
        returns,
        formats={"Date": "YYYY-MM-DD", "Daily return": "0.00%"},
        apply_filter=len(returns) > 0,
        freeze=True,
    )

    portfolio_sheet = workbook.create_sheet("Portfolio")
    if portfolio_state["weight_error"]:
        portfolio_note = (
            "Portfolio returns were not calculated. "
            + portfolio_state["weight_error"]
            + " Entered weights were left unchanged."
        )
    else:
        portfolio_note = (
            "Constant-weight daily rebalanced portfolio. "
            "A date is included only when every selected asset has a return. "
            "Missing returns were left missing, and weights were not rescaled."
        )
    portfolio_sheet.cell(1, 1, portfolio_note).font = SECTION_FONT
    portfolio_sheet.row_dimensions[1].height = 32
    weights = portfolio_weight_frame(portfolio_state)
    weights_last = write_table(
        portfolio_sheet,
        3,
        weights,
        formats={"Entered weight": "0.00%", "Weight used": "0.00%"},
        apply_filter=False,
        freeze=False,
    )
    path_label = weights_last + 2
    portfolio_sheet.cell(path_label, 1, "Daily portfolio returns and cumulative performance").font = SECTION_FONT
    path = portfolio_path_frame(portfolio_state["daily"])
    write_table(
        portfolio_sheet,
        path_label + 1,
        path,
        formats={
            "Date": "YYYY-MM-DD",
            "Daily portfolio return": "0.00%",
            "Cumulative index": "#,##0.00",
        },
        apply_filter=len(path) > 0,
        freeze=True,
    )
    portfolio_sheet.column_dimensions["A"].width = 46

    risk_sheet = workbook.create_sheet("Portfolio_Risk")
    risk = portfolio_risk_frame(portfolio_state)
    write_table(risk_sheet, 1, risk, apply_filter=True, freeze=True)
    percent_labels = {
        "Total portfolio return",
        "Annualized arithmetic mean",
        "Annualized volatility",
        "Maximum drawdown",
        "Best daily return",
        "Worst daily return",
        "Positive-return days",
        "Historical VaR 95%",
        "Historical CVaR 95%",
    }
    for row in range(2, 2 + len(risk)):
        label = risk_sheet.cell(row, 1).value
        cell = risk_sheet.cell(row, 2)
        if label in percent_labels:
            _apply_format(cell, "0.00%")
        elif label == "Sharpe ratio (rf = 0)":
            _apply_format(cell, "0.00")
        elif label == "Overlapping returns":
            _apply_format(cell, "#,##0")
    risk_sheet.column_dimensions["A"].width = 36
    risk_sheet.column_dimensions["B"].width = 88

    buffer = BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()
