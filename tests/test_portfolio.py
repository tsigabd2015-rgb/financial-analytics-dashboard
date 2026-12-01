import numpy as np
import pandas as pd

from financial_analytics.charts import visualization_closes
from financial_analytics.formatting import format_performance_value
from financial_analytics.portfolio import (
    equal_weight_percents,
    historical_var_cvar,
    portfolio_daily_returns,
    portfolio_metrics,
    weight_fractions,
)
from financial_analytics.sample import generate_sample_data
from financial_analytics.validation import validation_flags


def _panel(columns):
    length = len(next(iter(columns.values())))
    return pd.DataFrame(columns, index=pd.bdate_range("2024-03-01", periods=length))


def test_sample_equal_weight_portfolio_total_return():
    sample = generate_sample_data()
    panel, notes = visualization_closes(sample, validation_flags(sample))
    assert notes == {}
    names = list(panel.columns)
    fractions, error = weight_fractions(equal_weight_percents(names))
    assert error is None
    daily, _excluded = portfolio_daily_returns(panel[names], fractions)
    metrics = portfolio_metrics(daily)
    assert format_performance_value("total_return", metrics["total_return"]) == "-6.75%"
    assert np.isclose(metrics["total_return"], -0.0675, atol=0.0001)
    assert int(metrics["n_returns"]) == 251


def test_sixty_forty_portfolio():
    panel = _panel({"A": [100.0, 110.0, 121.0], "B": [100.0, 90.0, 99.0]})
    daily, excluded = portfolio_daily_returns(panel, pd.Series({"A": 0.6, "B": 0.4}))
    assert list(np.round(daily.to_numpy(), 10)) == [0.02, 0.10]
    assert len(excluded) == 1
    metrics = portfolio_metrics(daily)
    assert metrics["status"] == "Analyzed"
    assert np.isclose(metrics["total_return"], 1.02 * 1.10 - 1)
    assert np.isclose(metrics["mean_ann"], 0.06 * 252)
    assert np.isclose(metrics["max_drawdown"], 0.0)


def test_valid_and_invalid_weights():
    percents = equal_weight_percents(["ALPHA", "BETA", "GAMMA"])
    fractions, error = weight_fractions(percents)
    assert error is None
    assert abs(sum(percents.values()) - 100) < 1e-9
    assert np.isclose(fractions.sum(), 1.0)

    fractions, error = weight_fractions({"A": 60.0, "B": 40.0})
    assert error is None
    assert np.isclose(fractions["A"], 0.6)
    assert np.isclose(fractions["B"], 0.4)

    fractions, error = weight_fractions({"A": 60.0, "B": 50.0})
    assert fractions is None
    assert "not 100" in error
    assert "not rescaled" in error

    fractions, error = weight_fractions({"A": 0.0, "B": 0.0})
    assert fractions is None
    assert "zero" in error

    fractions, error = weight_fractions({"A": -10.0, "B": 110.0})
    assert fractions is None
    assert "non-negative" in error


def test_missing_overlapping_observations():
    panel = _panel(
        {
            "A": [100.0, 110.0, np.nan, 121.0],
            "B": [100.0, 100.0, 110.0, 121.0],
        }
    )
    daily, excluded = portfolio_daily_returns(panel, pd.Series({"A": 0.5, "B": 0.5}))
    assert len(daily) == 1
    assert np.isclose(daily.iloc[0], 0.05)
    assert len(excluded) == 3
    metrics = portfolio_metrics(daily)
    assert metrics["status"] == "Not analyzed"
    assert "Fewer than two" in metrics["reason"]
    assert pd.isna(metrics["var_95"])
    assert pd.isna(metrics["sharpe_rf0"])


def test_one_selected_asset_uses_its_own_returns():
    panel = _panel({"A": [100.0, 110.0, 121.0]})
    percents = equal_weight_percents(["A"])
    fractions, error = weight_fractions(percents)
    assert error is None
    assert percents == {"A": 100.0}
    assert np.isclose(fractions["A"], 1.0)
    daily, excluded = portfolio_daily_returns(panel, fractions)
    assert list(np.round(daily.to_numpy(), 10)) == [0.10, 0.10]
    assert len(excluded) == 1
    metrics = portfolio_metrics(daily)
    assert np.isclose(metrics["total_return"], 0.21)
    assert np.isclose(metrics["mean_ann"], 0.10 * 252)


def test_zero_weight_still_requires_that_assets_return():
    panel = _panel(
        {
            "A": [100.0, 110.0, np.nan, 121.0],
            "B": [100.0, 100.0, 110.0, 121.0],
        }
    )
    fractions, error = weight_fractions({"A": 0.0, "B": 100.0})
    assert error is None
    daily, excluded = portfolio_daily_returns(panel, fractions)
    assert len(daily) == 1
    assert np.isclose(daily.iloc[0], 0.0)
    assert len(excluded) == 3


def test_fewer_than_two_portfolio_returns():
    panel = _panel({"A": [100.0, 110.0], "B": [100.0, 90.0]})
    daily, excluded = portfolio_daily_returns(panel, pd.Series({"A": 0.6, "B": 0.4}))
    assert len(daily) == 1
    assert np.isclose(daily.iloc[0], 0.6 * 0.10 + 0.4 * -0.10)
    assert len(excluded) == 1
    metrics = portfolio_metrics(daily)
    assert metrics["status"] == "Not analyzed"
    assert metrics["n_returns"] == 1
    assert "Fewer than two" in metrics["reason"]
    assert pd.isna(metrics["vol_ann"])
    assert pd.isna(metrics["var_95"])
    assert pd.isna(metrics["cvar_95"])
    assert pd.isna(metrics["total_return"])


def test_zero_volatility_portfolio():
    panel = _panel({"A": [100.0, 100.0, 100.0], "B": [50.0, 50.0, 50.0]})
    daily, excluded = portfolio_daily_returns(panel, pd.Series({"A": 0.6, "B": 0.4}))
    assert excluded.shape == (1,)
    assert daily.tolist() == [0.0, 0.0]
    metrics = portfolio_metrics(daily)
    assert metrics["status"] == "Analyzed"
    assert metrics["vol_ann"] == 0.0
    assert pd.isna(metrics["sharpe_rf0"])
    assert "unavailable" in metrics["reason"]
    assert np.isclose(metrics["total_return"], 0.0)
    assert np.isclose(metrics["max_drawdown"], 0.0)
    assert np.isclose(metrics["var_95"], 0.0)
    assert np.isclose(metrics["cvar_95"], 0.0)


def test_historical_var_and_cvar():
    returns = pd.Series([-0.10, -0.04, -0.02, 0.01, 0.03])
    var, cvar = historical_var_cvar(returns)
    assert np.isclose(var, 0.088)
    assert np.isclose(cvar, 0.10)
