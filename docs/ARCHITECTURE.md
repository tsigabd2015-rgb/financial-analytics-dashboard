# Architecture

This document describes how the Financial Analytics Dashboard is split, how a file becomes a report, and how a new calculation module should be added. The behavior below is the behavior of the current source.

## Package and page

`app/app.py` is the Streamlit interface. It builds the sidebar, tables, charts that are specific to the page, download buttons, and the portfolio widget state.

`src/financial_analytics/` is the calculation and export package. Importing it loads pandas, NumPy, Plotly, and openpyxl. It does not import Streamlit and it does not start a server.

`app/app.py` inserts the project `src` directory on `sys.path` before importing the package. An editable install (`pip install -e .`) also makes `financial_analytics` importable. Tests add `src` through the pytest `pythonpath` setting in `pyproject.toml`.

The exploration notebook, `01_financial_data_exploration.ipynb`, is not part of this flow. It has its own fictional geometric-Brownian-motion panel and its own plots. The backup notebook is not used by the application.

## Module responsibilities

| Module | Responsibility |
| --- | --- |
| `config.py` | Required columns, OHLC column names, `TRADING_DAYS = 252`, and the performance metric names. |
| `sample.py` | Fictional ALPHA, BETA, and GAMMA panel. Seed 42. Used when the sidebar has no file. |
| `data_io.py` | Read a CSV or Excel file and prepare column names, dates, numbers, and tickers in place. |
| `validation.py` | Row flags, the validation summary, and issue labels. The caller's frame is not changed. |
| `series.py` | Eligible close series for one asset. Duplicate date-ticker rows return no series. |
| `performance.py` | Per-asset metrics and the performance table. |
| `portfolio.py` | Equal weights, weight checks, complete-date portfolio returns, VaR, CVaR, portfolio metrics, wealth index, and drawdown. |
| `charts.py` | Cumulative index, drawdown series, the eligible close panel for charts, and the Plotly price, cumulative, drawdown, and correlation figures. |
| `formatting.py` | Display text and export values. Missing metrics become `Unavailable`. |
| `export.py` | CSV frames and the six-sheet Excel workbook. |
| `__init__.py` | Re-exports the public functions and constants. |

Page-only chart code remains in `app/app.py`: the portfolio wealth, drawdown, histogram, allocation pie, and risk bar charts. Those charts call `portfolio_wealth_index` and `portfolio_drawdown` for the series, then build the Plotly figure next to the widgets.

## Data flow

1. The sidebar file uploader returns a CSV or Excel file, or nothing. A name ending in `.csv` is read with `read_csv`. Any other name is read with `read_excel`. No file means `generate_sample_data()`.
2. `prepare_market_data` strips and lowercases column names. If a required column is absent, it returns that list and the page stops. Otherwise it parses dates with `errors="coerce"`, parses open, high, low, close, and volume as numbers, and strips ticker text. Rows are not removed.
3. `validation_flags` adds one boolean column per rule. `validation_summary` counts affected rows. The overview duplicate counts on the page use a separate pandas duplicate count and are not the validation flags.
4. `performance_table` groups the frame by ticker and calls `asset_performance`. That function asks `eligible_close_series` for the closes, builds simple returns with `pct_change(fill_method=None)`, and fills the metric record. An unavailable metric stays missing and is later labeled `Unavailable`.
5. `visualization_closes` builds the chart panel from the same eligibility rules. Assets with no series, or with fewer than two eligible closes, are named in a note and left out. Price, cumulative, drawdown, and correlation figures read that panel. Gaps stay missing, and the chart traces use `connectgaps=False`.
6. The portfolio section stores the current selection in a page dictionary, `portfolio_export`: asset names, entered percentages, accepted fractions, any weight error, the daily portfolio series, and the portfolio metrics. Weights are checked with `weight_fractions`. A valid selection calls `portfolio_daily_returns` on the chart panel and `portfolio_metrics` on that series. The dictionary is passed into the export functions so the files use the same selection as the page.
7. Export builds six CSV frames and `build_excel_report`. The workbook sheets are `Overview`, `Data_Quality`, `Asset_Performance`, `Daily_Returns`, `Portfolio`, and `Portfolio_Risk`. When the weight check failed, the portfolio path is empty and the risk sheet says the metrics are unavailable.

The page does not write a database and does not call a market-data service.

## Calculation boundaries

These rules are shared by the package and the page:

- Eligible closes are sorted by date and are not forward-filled.
- A validation error, a non-positive close, or an invalid date removes that close from the eligible series. A zero-volume warning does not.
- Duplicate date-ticker rows block the asset. No row is chosen.
- Mean and volatility use the valid simple returns. Total return, CAGR, and maximum drawdown also require an unbroken close path.
- Portfolio dates are the dates on which every selected asset has a simple return. A zero weight does not waive that requirement.
- Weights must be non-negative and sum to exactly 100.00 percent after rounding each entry to 0.01. They are not rescaled.
- Historical VaR and CVaR use the linear empirical 5% quantile of the portfolio returns and are reported as positive losses. Fewer than two portfolio returns leaves them uncalculated.

`portfolio_daily_returns` itself accepts the columns it is given. The Streamlit page refuses the calculation when fewer than two assets are selected. That requirement lives in the page, ahead of the package call.

## Testing approach

Tests live in `tests/` and import `financial_analytics` directly. `tests/conftest.py` provides a small OHLC row builder and a five-session gap fixture. The suite covers validation, file preparation, return gaps, performance formulas, portfolio weights and risk, chart series, CSV columns, and the Excel workbook.

The tests are deterministic. The sample generator is called with its fixed seed. The other cases use hand-written prices, including the two-asset 60/40 path and the five-return VaR example. Nothing in the suite starts Streamlit or opens a network connection.

Run the suite from the project root:

```powershell
pytest -v
```

A new test should assert a known number, a flag, a column name, or a workbook property. A test that only checks that a function returns without raising an exception does not lock the calculation.

## Adding an analysis module

1. Put the calculation in a new module under `src/financial_analytics/`. Keep Streamlit out of that module. Accept dataframes, series, or plain values as arguments and return an explicit result.
2. Reuse `TRADING_DAYS`, the eligibility rules, and the existing return construction when the new figure depends on them. Do not give the same metric a second formula.
3. Export the public function from `src/financial_analytics/__init__.py` when other code should import it from the package root.
4. Call it from `app/app.py` with the frame, flags, or portfolio state already computed. Keep widget keys, layout, and download buttons in the page.
5. Add a test file under `tests/` with a fixed input and an exact expected value. Include the missing-data case when the new figure uses returns.
6. Leave the notebook and its backup unchanged unless the notebook task itself asks for an edit.

If the new figure cannot be defined without changing an existing formula, stop and record the conflict. The current formulas are the reference.
