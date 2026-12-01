"""Plotly figures copied from the dashboard."""

import numpy as np
import pandas as pd
import plotly.express as px

from financial_analytics.series import eligible_close_series


def cumulative_index(close: pd.Series) -> pd.Series | None:
    """Index starting at 100. Missing closes stay missing and are not filled."""
    if int(close.notna().sum()) < 2:
        return None

    returns = close.pct_change(fill_method=None)
    first = close.first_valid_index()
    index = pd.Series(np.nan, index=close.index, dtype="float64")
    index.loc[first] = 100.0
    for timestamp in close.index:
        if timestamp == first:
            continue
        if pd.isna(close.loc[timestamp]) or pd.isna(returns.loc[timestamp]):
            continue
        previous = close.index[close.index.get_loc(timestamp) - 1]
        if pd.isna(index.loc[previous]) and pd.notna(close.loc[previous]):
            index.loc[previous] = 100.0 * float(close.loc[previous]) / float(close.loc[first])
        if pd.notna(index.loc[previous]):
            index.loc[timestamp] = float(index.loc[previous]) * (1.0 + float(returns.loc[timestamp]))
    return index


def drawdown_series(close: pd.Series) -> pd.Series | None:
    """Close-to-close drawdown. An interior gap makes the path unavailable."""
    if int(close.notna().sum()) < 2:
        return None
    valid = close.dropna()
    first, last = valid.index[0], valid.index[-1]
    if not bool(close.loc[first:last].notna().all()):
        return None
    return close / close.cummax() - 1


def visualization_closes(
    frame: pd.DataFrame,
    frame_flags: pd.DataFrame,
) -> tuple[pd.DataFrame, dict[str, str]]:
    """Eligible close panel and the reason each excluded asset is omitted."""
    notes: dict[str, str] = {}
    columns: dict[str, pd.Series] = {}
    for ticker in frame["ticker"].dropna().unique():
        name = str(ticker)
        asset_index = frame.index[frame["ticker"] == ticker]
        close = eligible_close_series(frame.loc[asset_index], frame_flags.loc[asset_index])
        if close is None:
            notes[name] = (
                "Duplicate date-ticker rows. No copy was selected, so this asset is not charted."
            )
            continue
        if int(close.notna().sum()) < 2:
            notes[name] = "Fewer than two eligible closes, so this asset is not charted."
            continue
        columns[name] = close

    if not columns:
        return pd.DataFrame(), notes
    panel = pd.DataFrame(columns)
    panel.index.name = "date"
    return panel, notes


def _long_frame(panel: pd.DataFrame, value_name: str) -> pd.DataFrame:
    """Long chart data. Missing values stay missing so lines can break at gaps."""
    return panel.reset_index().melt(id_vars="date", var_name="Asset", value_name=value_name)


def price_figure(panel: pd.DataFrame) -> "px.line":
    fig = px.line(
        _long_frame(panel, "Close"),
        x="date",
        y="Close",
        color="Asset",
        title="Closing prices",
    )
    fig.update_traces(
        connectgaps=False,
        hovertemplate="Date: %{x|%Y-%m-%d}<br>Close: %{y:.2f}<extra>%{fullData.name}</extra>",
    )
    fig.update_layout(
        xaxis_title="Date",
        yaxis_title="Closing price",
        legend_title="Asset",
        hovermode="x unified",
    )
    return fig


def cumulative_figure(panel: pd.DataFrame) -> "px.line":
    indexed = pd.DataFrame(
        {name: cumulative_index(panel[name]) for name in panel.columns},
        index=panel.index,
    )
    indexed.index.name = "date"
    fig = px.line(
        _long_frame(indexed, "Index"),
        x="date",
        y="Index",
        color="Asset",
        title="Cumulative growth of daily simple returns",
    )
    fig.update_traces(
        connectgaps=False,
        hovertemplate="Date: %{x|%Y-%m-%d}<br>Index: %{y:.2f}<extra>%{fullData.name}</extra>",
    )
    fig.update_layout(
        xaxis_title="Date",
        yaxis_title="Index (first eligible close = 100)",
        legend_title="Asset",
        hovermode="x unified",
    )
    return fig


def drawdown_figure(panel: pd.DataFrame) -> "px.line | None":
    columns = {}
    for name in panel.columns:
        path = drawdown_series(panel[name])
        if path is not None:
            columns[name] = path * 100
    if not columns:
        return None
    paths = pd.DataFrame(columns)
    paths.index.name = "date"
    fig = px.line(
        _long_frame(paths, "Drawdown"),
        x="date",
        y="Drawdown",
        color="Asset",
        title="Close-to-close drawdown from the running peak",
    )
    fig.update_traces(
        connectgaps=False,
        hovertemplate="Date: %{x|%Y-%m-%d}<br>Drawdown: %{y:.2f}%<extra>%{fullData.name}</extra>",
    )
    fig.update_layout(
        xaxis_title="Date",
        yaxis_title="Drawdown from peak (%)",
        legend_title="Asset",
        hovermode="x unified",
    )
    return fig


def correlation_figure(panel: pd.DataFrame):
    returns = panel.pct_change(fill_method=None)
    corr = returns.corr(method="pearson", min_periods=2)
    if corr.isna().all().all():
        return None
    fig = px.imshow(
        corr,
        text_auto=".2f",
        color_continuous_scale="RdBu_r",
        zmin=-1,
        zmax=1,
        aspect="auto",
        title="Pearson correlation of daily simple returns",
        labels={"x": "Asset", "y": "Asset", "color": "Correlation"},
    )
    fig.update_layout(xaxis_title="Asset", yaxis_title="Asset")
    return fig
