"""Shared rows for the calculation tests."""

import numpy as np
import pandas as pd
import pytest


def bar(day, ticker, close, **overrides):
    row = {
        "date": pd.Timestamp(day),
        "ticker": ticker,
        "open": close,
        "high": close + 1 if pd.notna(close) else 1,
        "low": close - 1 if pd.notna(close) else 1,
        "close": close,
        "volume": 100,
    }
    row.update(overrides)
    return row


@pytest.fixture
def price_frame():
    def _build(rows):
        return pd.DataFrame(rows)

    return _build


@pytest.fixture
def make_bar():
    return bar


@pytest.fixture
def gap_prices():
    dates = pd.bdate_range("2024-01-02", periods=5)
    return pd.DataFrame(
        {
            "date": dates,
            "ticker": "GAP",
            "open": [100, 110, 110, 121, 133.1],
            "high": [101, 111, 111, 122, 134],
            "low": [99, 109, 109, 120, 132],
            "close": [100.0, 110.0, np.nan, 121.0, 133.10],
            "volume": [5, 5, 5, 5, 5],
        }
    )
