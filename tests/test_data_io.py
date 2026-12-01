from io import BytesIO, StringIO

import pandas as pd

from financial_analytics.config import REQUIRED_COLUMNS
from financial_analytics.data_io import prepare_market_data, read_market_file


def test_missing_required_columns_stop_before_coercion():
    frame = pd.DataFrame({"Date": ["not-a-date"], "Ticker": [" AAA "], "Close": ["100"]})
    missing = prepare_market_data(frame)
    assert missing == ["open", "high", "low", "volume"]
    assert frame.loc[0, "date"] == "not-a-date"
    assert list(frame.columns) == ["date", "ticker", "close"]


def test_prepare_strips_names_and_keeps_every_row():
    frame = pd.DataFrame(
        {
            " Date ": ["2024-01-02", "not-a-date"],
            " Ticker ": [" AAA ", "BBB"],
            "Open": ["100", "bad"],
            "High": ["101", "102"],
            "Low": ["99", "98"],
            "Close": ["100", "100"],
            "Volume": ["5", "6"],
        }
    )
    assert prepare_market_data(frame) == []
    assert list(frame.columns) == REQUIRED_COLUMNS
    assert frame["ticker"].tolist() == ["AAA", "BBB"]
    assert len(frame) == 2
    assert pd.isna(frame.loc[1, "date"])
    assert pd.isna(frame.loc[1, "open"])
    assert frame.loc[0, "close"] == 100


def test_read_csv_and_excel_without_dropping_rows():
    csv_text = (
        "date,ticker,open,high,low,close,volume\n"
        "2024-01-02,AAA,100,101,99,100,5\n"
        "2024-01-03,AAA,100,101,99,110,6\n"
    )
    from_csv = read_market_file("prices.csv", StringIO(csv_text))
    assert list(from_csv.columns) == REQUIRED_COLUMNS
    assert len(from_csv) == 2
    assert from_csv.loc[1, "close"] == 110

    buffer = BytesIO()
    from_csv.to_excel(buffer, index=False)
    buffer.seek(0)
    from_excel = read_market_file("prices.xlsx", buffer)
    assert len(from_excel) == 2
    assert from_excel.loc[0, "ticker"] == "AAA"
    assert from_excel.loc[1, "close"] == 110
