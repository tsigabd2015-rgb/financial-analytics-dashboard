"""Fictional sample prices used by the dashboard."""

import numpy as np
import pandas as pd


def generate_sample_data():

    rng = np.random.default_rng(42)

    dates = pd.bdate_range(
        start="2024-01-01",
        periods=252
    )

    assets = ["ALPHA", "BETA", "GAMMA"]

    records = []

    for ticker in assets:

        returns = rng.normal(
            loc=0.0003,
            scale=0.015,
            size=len(dates)
        )

        prices = 100 * np.cumprod(1 + returns)

        for date, close in zip(dates, prices):

            records.append({
                "date": date,
                "ticker": ticker,
                "open": close * 0.995,
                "high": close * 1.01,
                "low": close * 0.99,
                "close": close,
                "volume": int(rng.integers(100000, 1000000))
            })

    return pd.DataFrame(records)
