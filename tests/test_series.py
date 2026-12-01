import numpy as np
import pandas as pd

from financial_analytics.export import daily_asset_return_frame
from financial_analytics.series import eligible_close_series
from financial_analytics.validation import validation_flags


def test_gap_returns_stay_blank(gap_prices):
    flags = validation_flags(gap_prices)
    close = eligible_close_series(gap_prices, flags)
    returns = close.pct_change(fill_method=None)
    assert returns.isna().tolist() == [True, False, True, True, False]
    assert np.isclose(returns.iloc[1], 0.10)
    assert np.isclose(returns.iloc[4], 0.10)

    exported, omitted = daily_asset_return_frame(gap_prices, flags)
    assert omitted == []
    values = exported["Daily return"].tolist()
    assert pd.isna(values[0])
    assert np.isclose(values[1], 0.10)
    assert pd.isna(values[2])
    assert pd.isna(values[3])
    assert np.isclose(values[4], 0.10)
    assert all(np.isclose(value, 0.10) for value in values if pd.notna(value))
