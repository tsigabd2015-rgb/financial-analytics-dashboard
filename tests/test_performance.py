import numpy as np
import pandas as pd

from financial_analytics.formatting import format_performance_value
from financial_analytics.performance import performance_table
from financial_analytics.sample import generate_sample_data
from financial_analytics.series import eligible_close_series
from financial_analytics.validation import validation_flags


def test_sample_alpha_total_return():
    sample = generate_sample_data()
    performance = performance_table(sample, validation_flags(sample))
    total = performance.loc["ALPHA", "total_return"]
    assert format_performance_value("total_return", total) == "-12.79%"
    assert np.isclose(total, -0.1279, atol=0.0001)
    assert int(performance.loc["ALPHA", "n_returns"]) == 251


def test_flat_series_has_unavailable_sharpe(price_frame, make_bar):
    rows = [make_bar(day, "FLAT", 100.0) for day in pd.bdate_range("2024-04-01", periods=4)]
    frame = price_frame(rows)
    metrics = performance_table(frame, validation_flags(frame)).loc["FLAT"]
    assert metrics["status"] == "Analyzed"
    assert metrics["vol_ann"] == 0.0
    assert pd.isna(metrics["sharpe_rf0"])
    assert "unavailable" in metrics["reason"]


def test_one_observation_has_no_return(price_frame, make_bar):
    frame = price_frame([make_bar("2024-02-01", "ONE", 100.0)])
    metrics = performance_table(frame, validation_flags(frame)).loc["ONE"]
    assert metrics["status"] == "Not analyzed"
    assert metrics["eligible_closes"] == 1
    assert "Fewer than two eligible closing prices" in metrics["reason"]
    assert pd.isna(metrics["total_return"])
    assert pd.isna(metrics["n_returns"])


def test_two_observations_have_one_exact_return(price_frame, make_bar):
    frame = price_frame(
        [
            make_bar("2024-02-01", "TWO", 100.0),
            make_bar("2024-02-02", "TWO", 110.0),
        ]
    )
    metrics = performance_table(frame, validation_flags(frame)).loc["TWO"]
    assert metrics["status"] == "Analyzed"
    assert int(metrics["n_returns"]) == 1
    assert np.isclose(metrics["total_return"], 0.10)
    assert np.isclose(metrics["cagr"], (110.0 / 100.0) ** (252 / 1) - 1)
    assert np.isclose(metrics["mean_ann"], 0.10 * 252)
    assert np.isclose(metrics["best_day"], 0.10)
    assert np.isclose(metrics["worst_day"], 0.10)
    assert np.isclose(metrics["pct_up_days"], 1.0)
    assert np.isclose(metrics["max_drawdown"], 0.0)
    assert pd.isna(metrics["vol_ann"])
    assert pd.isna(metrics["sharpe_rf0"])
    assert "at least two daily returns" in metrics["reason"]


def test_positive_and_negative_returns_and_annualization(price_frame, make_bar):
    frame = price_frame(
        [
            make_bar("2024-02-01", "MIX", 100.0),
            make_bar("2024-02-02", "MIX", 110.0),
            make_bar("2024-02-05", "MIX", 99.0),
        ]
    )
    metrics = performance_table(frame, validation_flags(frame)).loc["MIX"]
    daily = np.array([0.10, 99.0 / 110.0 - 1.0])
    assert np.isclose(daily[1], -0.10)
    assert int(metrics["n_returns"]) == 2
    assert np.isclose(metrics["total_return"], 99.0 / 100.0 - 1.0)
    assert np.isclose(metrics["cagr"], (99.0 / 100.0) ** (252 / 2) - 1)
    assert np.isclose(metrics["mean_ann"], daily.mean() * 252)
    assert np.isclose(metrics["vol_ann"], daily.std(ddof=1) * np.sqrt(252))
    assert np.isclose(metrics["sharpe_rf0"], daily.mean() / daily.std(ddof=1) * np.sqrt(252))
    assert np.isclose(metrics["sharpe_rf0"], 0.0)
    assert np.isclose(metrics["best_day"], 0.10)
    assert np.isclose(metrics["worst_day"], -0.10)
    assert np.isclose(metrics["pct_up_days"], 0.5)
    assert np.isclose(metrics["max_drawdown"], 99.0 / 110.0 - 1.0)


def test_missing_close_does_not_bridge_neighbors(price_frame, make_bar):
    frame = price_frame(
        [
            make_bar("2024-02-01", "GAP", 100.0),
            make_bar("2024-02-02", "GAP", 110.0),
            make_bar("2024-02-05", "GAP", np.nan),
            make_bar("2024-02-06", "GAP", 121.0),
        ]
    )
    flags = validation_flags(frame)
    assert bool(flags.loc[2, "missing_ohlc"])
    close = eligible_close_series(frame, flags)
    returns = close.pct_change(fill_method=None)
    finite = returns.dropna()
    assert returns.isna().tolist() == [True, False, True, True]
    assert len(finite) == 1
    assert np.isclose(finite.iloc[0], 0.10)
    metrics = performance_table(frame, flags).loc["GAP"]
    assert pd.isna(metrics["total_return"])
    assert pd.isna(metrics["cagr"])
    assert pd.isna(metrics["max_drawdown"])


def test_duplicate_date_ticker_is_not_analyzed(price_frame, make_bar):
    frame = price_frame(
        [
            make_bar("2024-02-01", "DUP", 100.0, volume=1),
            make_bar("2024-02-01", "DUP", 110.0, volume=2),
            make_bar("2024-02-02", "DUP", 121.0),
        ]
    )
    metrics = performance_table(frame, validation_flags(frame)).loc["DUP"]
    assert metrics["status"] == "Not analyzed"
    assert metrics["eligible_closes"] == 0
    assert metrics["reason"] == (
        "Duplicate date-ticker rows. No copy was selected, so returns were not calculated."
    )
    assert pd.isna(metrics["total_return"])
    assert pd.isna(metrics["sharpe_rf0"])


def test_sample_generator_is_deterministic():
    first = generate_sample_data()
    second = generate_sample_data()
    pd.testing.assert_frame_equal(first, second)
    assert len(first) == 756
    assert first["ticker"].nunique() == 3
    assert set(first["ticker"]) == {"ALPHA", "BETA", "GAMMA"}
    assert first["date"].min() == pd.Timestamp("2024-01-01")
    assert int((first["ticker"] == "ALPHA").sum()) == 252


def test_interior_gap_withholds_path_metrics(gap_prices):
    metrics = performance_table(gap_prices, validation_flags(gap_prices)).loc["GAP"]
    assert metrics["status"] == "Analyzed"
    assert pd.isna(metrics["total_return"])
    assert pd.isna(metrics["cagr"])
    assert pd.isna(metrics["max_drawdown"])
    assert "unavailable" in metrics["reason"]
