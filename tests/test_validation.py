import sys

import numpy as np
import pandas as pd

from financial_analytics.data_io import prepare_market_data
from financial_analytics.series import eligible_close_series
from financial_analytics.validation import VALIDATION_CHECKS, validation_flags, validation_summary


def test_package_imports_without_streamlit():
    assert "streamlit" not in sys.modules
    import financial_analytics

    assert financial_analytics.validation_flags is validation_flags
    assert "streamlit" not in sys.modules
    assert "streamlit.runtime" not in sys.modules
    assert "streamlit.web" not in sys.modules


def test_missing_close(price_frame, make_bar):
    frame = price_frame([make_bar("2024-01-02", "AAA", np.nan)])
    flags = validation_flags(frame)
    assert bool(flags.loc[0, "missing_ohlc"])
    assert not bool(flags.loc[0, "high_below_ohlc"])
    assert not bool(flags.loc[0, "low_above_ohlc"])
    summary = validation_summary(flags)
    assert summary.loc[summary["Check"] == "missing_ohlc", "Result"].item() == "Error"


def test_invalid_high_and_low(price_frame, make_bar):
    frame = price_frame(
        [
            make_bar("2024-01-02", "HIGH", 100.0, low=90.0, high=95.0),
            make_bar("2024-01-03", "LOW", 100.0, high=110.0, low=105.0),
        ]
    )
    flags = validation_flags(frame)
    assert bool(flags.loc[0, "high_below_ohlc"])
    assert not bool(flags.loc[0, "low_above_ohlc"])
    assert bool(flags.loc[1, "low_above_ohlc"])
    assert not bool(flags.loc[1, "high_below_ohlc"])


def test_zero_volume_is_a_warning(price_frame, make_bar):
    frame = price_frame([make_bar("2024-01-02", "ZERO", 100.0, volume=0)])
    flags = validation_flags(frame)
    assert bool(flags.loc[0, "zero_volume"])
    error_names = [name for name, severity, _ in VALIDATION_CHECKS if severity == "Error"]
    assert not bool(flags.loc[0, error_names].any())
    summary = validation_summary(flags)
    assert summary.loc[summary["Check"] == "zero_volume", "Result"].item() == "Warning"
    assert summary.loc[summary["Check"] == "zero_volume", "Severity"].item() == "Warning"


def test_duplicate_rows(price_frame, make_bar):
    row = make_bar("2024-01-02", "DUP", 100.0)
    frame = price_frame([row, dict(row)])
    flags = validation_flags(frame)
    assert flags["duplicate_row"].tolist() == [True, True]
    assert flags["duplicate_date_ticker"].tolist() == [True, True]


def test_empty_dataset_passes_every_check():
    frame = pd.DataFrame(columns=["date", "ticker", "open", "high", "low", "close", "volume"])
    flags = validation_flags(frame)
    assert flags.empty
    assert list(flags.columns) == [name for name, _, _ in VALIDATION_CHECKS]
    summary = validation_summary(flags)
    assert summary["Affected rows"].tolist() == [0] * len(VALIDATION_CHECKS)
    assert summary["Result"].tolist() == ["Pass"] * len(VALIDATION_CHECKS)


def test_invalid_date_is_an_error(make_bar):
    frame = pd.DataFrame([make_bar("2024-01-02", "AAA", 100.0)])
    frame["date"] = ["not-a-date"]
    missing = prepare_market_data(frame)
    assert missing == []
    flags = validation_flags(frame)
    assert bool(flags.loc[0, "missing_or_invalid_date"])
    assert pd.isna(frame.loc[0, "date"])


def test_negative_and_zero_prices(price_frame, make_bar):
    frame = price_frame(
        [
            make_bar("2024-01-02", "NEG", -5.0),
            make_bar("2024-01-03", "ZERO", 0.0),
        ]
    )
    flags = validation_flags(frame)
    assert bool(flags.loc[0, "non_positive_price"])
    assert bool(flags.loc[1, "non_positive_price"])
    assert not bool(flags.loc[0, "high_below_ohlc"])
    assert not bool(flags.loc[0, "low_above_ohlc"])


def test_equal_ohlc_is_valid(price_frame, make_bar):
    frame = price_frame([make_bar("2024-01-02", "FLAT", 100.0, open=100.0, high=100.0, low=100.0)])
    flags = validation_flags(frame)
    assert not bool(flags.loc[0, "high_below_ohlc"])
    assert not bool(flags.loc[0, "low_above_ohlc"])
    assert not bool(flags.loc[0, "non_positive_price"])


def test_missing_and_negative_volume(price_frame, make_bar):
    frame = price_frame(
        [
            make_bar("2024-01-02", "MISS", 100.0, volume=np.nan),
            make_bar("2024-01-03", "NEG", 100.0, volume=-1),
        ]
    )
    flags = validation_flags(frame)
    assert bool(flags.loc[0, "missing_volume"])
    assert not bool(flags.loc[0, "negative_volume"])
    assert not bool(flags.loc[0, "zero_volume"])
    assert bool(flags.loc[1, "negative_volume"])
    assert not bool(flags.loc[1, "missing_volume"])
    assert not bool(flags.loc[1, "zero_volume"])
    summary = validation_summary(flags)
    assert summary.loc[summary["Check"] == "missing_volume", "Result"].item() == "Error"
    assert summary.loc[summary["Check"] == "negative_volume", "Result"].item() == "Error"


def test_duplicate_date_ticker_blocks_the_series(price_frame, make_bar):
    frame = price_frame(
        [
            make_bar("2024-01-02", "DUP", 100.0, volume=1),
            make_bar("2024-01-02", "DUP", 110.0, volume=2),
        ]
    )
    flags = validation_flags(frame)
    assert flags["duplicate_date_ticker"].tolist() == [True, True]
    assert flags["duplicate_row"].tolist() == [False, False]
    assert eligible_close_series(frame, flags) is None
