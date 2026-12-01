import numpy as np
import pandas as pd

from financial_analytics.charts import (
    cumulative_index,
    drawdown_figure,
    drawdown_series,
    price_figure,
    visualization_closes,
)
from financial_analytics.validation import validation_flags


def test_valid_price_figure():
    dates = pd.bdate_range("2024-05-01", periods=3)
    panel = pd.DataFrame({"ALPHA": [100.0, 101.0, 102.0]}, index=dates)
    panel.index.name = "date"
    figure = price_figure(panel)
    assert figure is not None
    assert len(figure.data) == 1
    assert list(figure.data[0].y) == [100.0, 101.0, 102.0]


def test_cumulative_index_keeps_the_gap_and_restarts_from_price():
    dates = pd.bdate_range("2024-01-02", periods=5)
    close = pd.Series([100.0, 110.0, np.nan, 121.0, 133.10], index=dates)
    index = cumulative_index(close)
    assert index.isna().tolist() == [False, False, True, False, False]
    assert np.isclose(index.iloc[0], 100.0)
    assert np.isclose(index.iloc[1], 110.0)
    assert np.isclose(index.iloc[3], 121.0)
    assert np.isclose(index.iloc[4], 133.10)


def test_drawdown_values_on_a_complete_path():
    dates = pd.bdate_range("2024-05-01", periods=3)
    close = pd.Series([100.0, 110.0, 99.0], index=dates)
    drawdown = drawdown_series(close)
    assert np.allclose(drawdown.to_numpy(), [0.0, 0.0, 99.0 / 110.0 - 1.0])


def test_gapped_asset_is_omitted_from_drawdown(price_frame, make_bar):
    dates = pd.bdate_range("2024-05-01", periods=4)
    gap = pd.Series([100.0, 110.0, np.nan, 121.0], index=dates)
    complete = pd.Series([50.0, 51.0, 52.0, 53.0], index=dates)
    assert drawdown_series(gap) is None
    assert drawdown_series(complete) is not None

    panel = pd.DataFrame({"GAP": gap, "FULL": complete})
    panel.index.name = "date"
    figure = drawdown_figure(panel)
    assert figure is not None
    assert [trace.name for trace in figure.data] == ["FULL"]

    rows = []
    closes = [100.0, 110.0, np.nan, 121.0]
    for day, close in zip(dates, closes):
        rows.append(make_bar(day, "GAP", close))
    frame = price_frame(rows)
    chart_panel, notes = visualization_closes(frame, validation_flags(frame))
    assert "GAP" in chart_panel.columns
    assert notes == {}
    assert drawdown_figure(chart_panel) is None
