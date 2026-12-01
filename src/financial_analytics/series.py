"""Eligible close series copied from the dashboard."""

import pandas as pd

from financial_analytics.validation import VALIDATION_CHECKS


def eligible_close_series(
    asset: pd.DataFrame,
    asset_flags: pd.DataFrame,
) -> pd.Series | None:
    """Chronological closes for one asset.

    Missing and ineligible closes stay missing at their dates. Nothing is
    forward-filled. Duplicate date-ticker rows block the asset, and None is
    returned. The inputs are not changed.
    """
    if asset.empty or bool(asset_flags["duplicate_date_ticker"].any()):
        return None

    ordered = asset.sort_values("date", kind="mergesort")
    ordered_flags = asset_flags.loc[ordered.index]
    error_names = [name for name, severity, _ in VALIDATION_CHECKS if severity == "Error"]
    row_error = ordered_flags[error_names].any(axis=1)
    dated = ordered.loc[ordered["date"].notna()]
    if dated.empty:
        return pd.Series(dtype="float64")

    dated_error = row_error.loc[dated.index]
    close = pd.Series(
        dated["close"].where(dated["close"].gt(0) & ~dated_error).to_numpy(),
        index=pd.DatetimeIndex(dated["date"]),
        dtype="float64",
    )
    if not close.index.is_unique:
        return None
    return close
