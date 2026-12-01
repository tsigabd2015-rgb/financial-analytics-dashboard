"""Portfolio weights, returns, and historical risk copied from the dashboard."""

import numpy as np
import pandas as pd

from financial_analytics.config import TRADING_DAYS


def equal_weight_percents(names: list[str]) -> dict[str, float]:
    """Percent weights that sum to 100.00, with any remainder on the first names."""
    count = len(names)
    if count == 0:
        return {}
    base, extra = divmod(10000, count)
    return {
        name: (base + (1 if position < extra else 0)) / 100
        for position, name in enumerate(names)
    }


def weight_fractions(percents: dict[str, float]) -> tuple[pd.Series | None, str | None]:
    """Convert percent weights to fractions.

    Each entry is read to the nearest 0.01 percentage point. The fractions are
    returned only when every weight is non-negative and the percentages sum to
    100. Weights are never rescaled.
    """
    units: dict[str, int] = {}
    for name, value in percents.items():
        if pd.isna(value):
            return None, "A weight is missing. Weights were not rescaled."
        units[name] = int(round(float(value) * 100))
    if any(unit < 0 for unit in units.values()):
        return None, "Weights must be non-negative. They were not rescaled."
    total = sum(units.values())
    if total == 0:
        return None, "Weights sum to zero. They were not rescaled."
    if total != 10000:
        return None, f"Weights sum to {total / 100:.2f}%, not 100%. They were not rescaled."
    return pd.Series({name: unit / 10000 for name, unit in units.items()}, dtype="float64"), None


def portfolio_daily_returns(
    close_panel: pd.DataFrame,
    weights: pd.Series,
) -> tuple[pd.Series, pd.DatetimeIndex]:
    """Constant-weight daily portfolio returns on complete dates only.

    A date is used only when every selected asset has a simple return that day.
    Missing returns stay missing. They are not replaced with zero, and weights
    are not changed to drop the asset that is missing.
    """
    asset_returns = close_panel.loc[:, weights.index].pct_change(fill_method=None)
    complete = asset_returns.notna().all(axis=1)
    portfolio = asset_returns.loc[complete].mul(weights.to_numpy(), axis=1).sum(axis=1)
    portfolio.name = "portfolio_return"
    return portfolio, asset_returns.index[~complete]


def historical_var_cvar(returns: pd.Series, level: float = 0.05) -> tuple[float, float] | None:
    """Historical VaR and CVaR as positive loss amounts.

    VaR is the negative of the linear empirical quantile. CVaR is the negative
    of the mean of returns at or below that quantile. Both use the observed
    sample only.
    """
    clean = returns.dropna()
    if len(clean) < 2:
        return None
    quantile = float(clean.quantile(level, interpolation="linear"))
    tail = clean[clean <= quantile]
    if tail.empty:
        return None
    return -quantile, -float(tail.mean())


def portfolio_metrics(returns: pd.Series) -> dict:
    """Performance and historical risk for a complete portfolio-return series."""
    result = {
        "status": "Not analyzed",
        "reason": "",
        "n_returns": 0,
        "total_return": np.nan,
        "mean_ann": np.nan,
        "vol_ann": np.nan,
        "sharpe_rf0": np.nan,
        "max_drawdown": np.nan,
        "best_day": np.nan,
        "worst_day": np.nan,
        "pct_up_days": np.nan,
        "var_95": np.nan,
        "cvar_95": np.nan,
    }
    clean = returns.dropna()
    result["n_returns"] = int(len(clean))
    if len(clean) < 2:
        result["reason"] = (
            "Fewer than two dates have a valid return for every selected asset, "
            "so portfolio volatility, drawdown, and historical risk were not calculated."
        )
        return result

    wealth = (1.0 + clean).cumprod()
    wealth_path = pd.concat([pd.Series([1.0]), wealth])
    result["status"] = "Analyzed"
    result["total_return"] = float(wealth.iloc[-1] - 1.0)
    result["mean_ann"] = float(clean.mean() * TRADING_DAYS)
    result["best_day"] = float(clean.max())
    result["worst_day"] = float(clean.min())
    result["pct_up_days"] = float((clean > 0).sum() / len(clean))
    result["max_drawdown"] = float((wealth_path / wealth_path.cummax() - 1.0).min())

    vol_daily = float(clean.std(ddof=1))
    if vol_daily == 0.0:
        result["vol_ann"] = 0.0
        result["reason"] = (
            "Portfolio volatility is zero, so the Sharpe ratio is unavailable rather than infinite."
        )
    else:
        result["vol_ann"] = float(vol_daily * np.sqrt(TRADING_DAYS))
        result["sharpe_rf0"] = float(clean.mean() / vol_daily * np.sqrt(TRADING_DAYS))

    risk = historical_var_cvar(clean)
    if risk is not None:
        result["var_95"], result["cvar_95"] = risk
    return result


def portfolio_wealth_index(returns: pd.Series) -> pd.Series:
    """Growth of 100 from compounding the portfolio returns, after each return."""
    wealth = 100.0 * (1.0 + returns.dropna()).cumprod()
    wealth.name = "Index"
    return wealth


def portfolio_drawdown(returns: pd.Series) -> pd.Series:
    """Drawdown of wealth that starts at 1 before the first portfolio return."""
    clean = returns.dropna()
    wealth = (1.0 + clean).cumprod()
    start = pd.Series([1.0], index=[clean.index[0]])
    path = pd.concat([start, wealth])
    path.index.name = clean.index.name or "date"
    drawdown = path / path.cummax() - 1.0
    return drawdown.iloc[1:]
