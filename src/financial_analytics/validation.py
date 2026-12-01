"""Row-level validation copied from the dashboard."""

import pandas as pd

from financial_analytics.config import OHLC_COLUMNS

VALIDATION_CHECKS = [
    (
        "missing_or_invalid_date",
        "Error",
        "The date is missing or could not be parsed.",
    ),
    (
        "missing_ohlc",
        "Error",
        "Open, high, low, or close is missing.",
    ),
    (
        "non_positive_price",
        "Error",
        "Open, high, low, and close must each be greater than zero.",
    ),
    (
        "high_below_ohlc",
        "Error",
        "High must be greater than or equal to open, high, low, and close.",
    ),
    (
        "low_above_ohlc",
        "Error",
        "Low must be less than or equal to open, high, low, and close.",
    ),
    (
        "missing_volume",
        "Error",
        "Volume is missing.",
    ),
    (
        "negative_volume",
        "Error",
        "Volume is negative.",
    ),
    (
        "zero_volume",
        "Warning",
        "Volume is zero. The price bar can still be valid.",
    ),
    (
        "duplicate_row",
        "Error",
        "The full row is repeated. Every copy is listed, including the first.",
    ),
    (
        "duplicate_date_ticker",
        "Error",
        "More than one row shares the same date and ticker. Every copy is listed.",
    ),
]


def validation_flags(frame: pd.DataFrame) -> pd.DataFrame:
    """Flag each row. The caller's frame is not changed."""
    ohlc = frame[OHLC_COLUMNS]
    prices_present = ohlc.notna().all(axis=1)
    high_is_top = frame["high"].ge(ohlc.max(axis=1, skipna=False))
    low_is_bottom = frame["low"].le(ohlc.min(axis=1, skipna=False))

    return pd.DataFrame(
        {
            "missing_or_invalid_date": frame["date"].isna(),
            "missing_ohlc": ohlc.isna().any(axis=1),
            "non_positive_price": ohlc.le(0).any(axis=1),
            "high_below_ohlc": prices_present & ~high_is_top,
            "low_above_ohlc": prices_present & ~low_is_bottom,
            "missing_volume": frame["volume"].isna(),
            "negative_volume": frame["volume"].notna() & frame["volume"].lt(0),
            "zero_volume": frame["volume"].eq(0),
            "duplicate_row": frame.duplicated(keep=False),
            "duplicate_date_ticker": frame.duplicated(["date", "ticker"], keep=False),
        },
        index=frame.index,
    )


def validation_summary(flags: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for check, severity, rule in VALIDATION_CHECKS:
        affected = int(flags[check].sum())
        if affected == 0:
            result = "Pass"
        elif severity == "Warning":
            result = "Warning"
        else:
            result = "Error"
        rows.append(
            {
                "Check": check,
                "Severity": severity,
                "Rule": rule,
                "Affected rows": affected,
                "Result": result,
            }
        )
    return pd.DataFrame(rows)


def issue_labels(flags: pd.DataFrame) -> pd.Series:
    names = flags.columns.to_list()

    def _join(row: pd.Series) -> str:
        found = [name for name in names if bool(row[name])]
        return ", ".join(found)

    return flags.apply(_join, axis=1)
