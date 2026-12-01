"""Read and prepare a price file the same way the dashboard does."""

import pandas as pd

from financial_analytics.config import REQUIRED_COLUMNS


def read_market_file(file_name: str, source) -> pd.DataFrame:
    """Read a CSV or Excel upload. The caller reports a read failure."""
    if str(file_name).endswith(".csv"):
        return pd.read_csv(source)
    return pd.read_excel(source)


def prepare_market_data(prices: pd.DataFrame) -> list[str]:
    """Normalize columns in place.

    Returns the missing required columns. When that list is empty, dates and
    numbers have been coerced and ticker text has been stripped. Rows are not
    removed.
    """
    prices.columns = prices.columns.str.strip().str.lower()

    missing_columns = [
        col for col in REQUIRED_COLUMNS
        if col not in prices.columns
    ]
    if missing_columns:
        return missing_columns

    prices["date"] = pd.to_datetime(
        prices["date"],
        errors="coerce"
    )

    for col in ["open", "high", "low", "close", "volume"]:
        prices[col] = pd.to_numeric(
            prices[col],
            errors="coerce"
        )

    prices["ticker"] = prices["ticker"].astype("string").str.strip()
    return []
