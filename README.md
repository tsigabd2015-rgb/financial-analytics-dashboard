# Financial Analytics Dashboard

A Python and Streamlit application for reviewing daily market-style data: validation, performance, portfolio risk, interactive charts, and downloadable reports.

The calculations live in the `financial_analytics` package. The Streamlit page in `app/app.py` displays those results. The built-in sample is fictional. The application describes the loaded sample. It does not provide investment advice.

## Live Demo

Explore the dashboard using the built-in fictional sample data.

**[Open the live dashboard](https://financial-analytics-dashboard-kjgbxkxrf44q459dk8bukq.streamlit.app)**

## Project overview

Load a daily price file, or use the built-in sample, and the page reports:

- whether each row meets the price, volume, and duplicate rules
- performance for each asset
- charts of prices, cumulative growth, drawdown, and return correlation
- a constant-weight portfolio, including historical VaR and CVaR
- six CSV files and one Excel workbook of the same results

Every source row stays in the loaded data. A failed check is labeled. Missing values stay missing. A metric that cannot be calculated is labeled **Unavailable**.

## Business problem and intended users

Price files often mix missing observations, invalid OHLC bars, and repeated dates. Treating those rows as zero, or silently dropping them, changes the reported return and risk.

The dashboard is for analysts, students, and reviewers who want to inspect a daily OHLC panel, see which rows failed a rule, and read performance and portfolio figures that follow the stated formulas. It is an analytical and educational tool.

## Main features

- **CSV and Excel upload.** The sidebar accepts `.csv` and Excel files. With no file selected, the page uses a fictional three-asset sample.
- **Data validation and quality reporting.** Each row is checked for the date, OHLC, volume, and duplicate rules. The row remains in the data.
- **Financial performance analysis.** Total return, CAGR, annualized mean and volatility, Sharpe ratio, maximum drawdown, and related daily-return statistics.
- **Interactive Plotly visualizations.** Prices, cumulative growth, drawdown, and Pearson correlation of daily simple returns.
- **Portfolio allocation and risk analysis.** Editable percentage weights, constant-weight daily returns, and portfolio performance.
- **Historical VaR and CVaR.** Empirical 95% loss figures from the portfolio returns in the loaded sample.
- **CSV and Excel downloads.** Six CSV extracts and one workbook with six worksheets.

## Technology stack

| Component | Role |
| --- | --- |
| Python 3.11 or newer | Language requirement in `pyproject.toml` |
| Streamlit 1.67.0 | Dashboard interface |
| pandas 3.1.2 | Tables, dates, and returns |
| NumPy 2.5.5 | Sample generation and annualization |
| Plotly 7.2.0 | Interactive charts |
| openpyxl 3.1.5 | Excel workbook |
| pytest 8 or newer | Automated tests, development dependency |

Versions are pinned in `pyproject.toml`.

## Application screenshots

These views are the built-in fictional sample.

1. **Data upload and market overview**

   ![Market data overview and financial data preview](screenshots_to_add/Screenshot%202026-12-04%20183918.png)

2. **Validation results and problem rows**

   ![Financial data validation results](screenshots_to_add/Screenshot%202026-12-04%20184240.png)

3. **Asset performance table**

   ![Asset performance comparison](screenshots_to_add/Screenshot%202026-12-04%20184401.png)

4. **Price, cumulative, drawdown, and correlation charts**

   ![Closing price chart](screenshots_to_add/Screenshot%202026-12-04%20184437.png)

5. **Portfolio weights, performance, and risk charts**

   ![Portfolio weights and performance](screenshots_to_add/Screenshot%202026-12-04%20184517.png)

6. **CSV and Excel download section**

   ![Export and report downloads](screenshots_to_add/Screenshot%202026-12-04%20184644.png)

## Project architecture

`app/app.py` is the Streamlit page. `src/financial_analytics/` is the calculation and export package. Tests import the package directly and do not start Streamlit. The exploration notebook is a separate artifact with its own fictional panel.

```
financial-analytics/
├── app/
│   └── app.py
├── data/
├── docs/
│   └── ARCHITECTURE.md
├── screenshots_to_add/
├── src/
│   └── financial_analytics/
│       ├── __init__.py
│       ├── charts.py
│       ├── config.py
│       ├── data_io.py
│       ├── export.py
│       ├── formatting.py
│       ├── performance.py
│       ├── portfolio.py
│       ├── sample.py
│       ├── series.py
│       └── validation.py
├── tests/
│   ├── conftest.py
│   ├── test_charts.py
│   ├── test_data_io.py
│   ├── test_export.py
│   ├── test_performance.py
│   ├── test_portfolio.py
│   ├── test_series.py
│   └── test_validation.py
├── 01_financial_data_exploration.ipynb
├── 01_financial_data_exploration.backup.ipynb
├── pyproject.toml
└── README.md
```

`data/` is present and empty. The notebook and its backup are exploratory files. They are not imported by the dashboard. Details of the package boundaries are in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Installation on Windows

From PowerShell, in the project directory:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
```

`pyproject.toml` requires Python 3.11 or newer. The editable install uses the `src` layout. The `dev` extra installs pytest. Runtime dependencies are NumPy, pandas, Plotly, openpyxl, and Streamlit.

If activation is blocked by the execution policy, call the virtual environment explicitly:

```powershell
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
```

## Launch the dashboard

From the project directory, with the virtual environment activated:

```powershell
streamlit run app/app.py
```

Or, without activating:

```powershell
.\.venv\Scripts\streamlit.exe run app/app.py
```

The page opens in a browser. Leave the sidebar file empty to use the fictional sample. `app/app.py` also adds the local `src` directory to the import path so the page can import `financial_analytics`.

## Run the tests

```powershell
pytest -v
```

Or:

```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

Tests are collected from `tests/`. `pyproject.toml` adds `src` to `pythonpath`, so the suite does not need a running Streamlit server. The tests use fixed tables and the seed-42 sample. They do not call an external API.

## Sample data

`generate_sample_data` builds a fictional panel:

- seed 42
- business days from 2024-01-01, 252 sessions
- tickers ALPHA, BETA, and GAMMA
- daily simple returns drawn from a normal distribution with mean 0.0003 and standard deviation 0.015
- closes equal to 100 times the cumulative product of `1 + return`
- open, high, and low set from the close, and volume a random integer from 100000 to 999999

On this sample, ALPHA's total return is −12.79% and the default equal-weight portfolio total return is −6.75%. Both figures come from the fictional series. They are not market results.

`01_financial_data_exploration.ipynb` is a separate exploration. It simulates four fictional names, ALPHA, BETA, GAMMA, and DELTA, with geometric Brownian motion from 2023-01-02. Its prices are not the dashboard sample. `01_financial_data_exploration.backup.ipynb` is a backup of that notebook.

## Input data schema

A file needs these columns. Names are stripped and lowercased, so `Date` and ` date ` are accepted. Extra columns are ignored by the calculations.

| Column | Type after preparation | Description |
| --- | --- | --- |
| `date` | datetime | Session date. Values that cannot be parsed become missing. |
| `ticker` | string | Asset identifier, with surrounding spaces removed. |
| `open` | float | Opening price. |
| `high` | float | Highest price of the session. |
| `low` | float | Lowest price of the session. |
| `close` | float | Closing price used for returns. |
| `volume` | float | Share or contract volume. |

CSV is read when the file name ends with `.csv`. Any other uploaded name is read as Excel. Preparation does not delete rows. If a required column is missing, the page stops before numeric coercion.

## Financial metric definitions

`TRADING_DAYS` is 252. Annualization uses that constant. It is not a count of calendar days in the file.

**Simple daily return.** For an eligible close series,

`r_t = P_t / P_{t-1} - 1`

implemented with `pct_change(fill_method=None)`. If either close is missing, the return is missing. The first session has no previous close, so its return is missing.

**Total return.** When the path from the first eligible close to the last eligible close has no missing close,

`P_last / P_first - 1`

**CAGR.** On that same complete path, with `N` equal to the number of valid daily returns,

`(P_last / P_first) ** (252 / N) - 1`

**Annualized arithmetic mean.**

`mean(r) * 252`

The mean uses the valid daily returns only.

**Annualized volatility.** The sample standard deviation uses `ddof=1` and needs at least two daily returns.

`stdev(r) * sqrt(252)`

**Sharpe ratio.** The cash rate is zero.

`mean(r) / stdev(r) * sqrt(252)`

The ratio is unavailable when fewer than two daily returns exist or when volatility is zero. It is not reported as infinity.

**Maximum drawdown.** On a complete eligible path,

`min(P_t / running_peak(P) - 1)`

The running peak is the cumulative maximum of the eligible closes. An interior missing close makes total return, CAGR, and maximum drawdown unavailable.

**Best day, worst day, and positive-return days.** The maximum valid daily return, the minimum valid daily return, and the share of valid daily returns that are greater than zero.

**Historical VaR 95%.** For a portfolio return sample of at least two observations, VaR is the negative of the empirical 5% quantile. pandas computes that quantile with `interpolation="linear"`. The result is a positive loss amount.

**Historical CVaR 95%.** The negative of the mean of portfolio returns at or below that 5% quantile. It is also a positive loss amount. Both figures describe the loaded sample. They are not a limit on a future loss.

Portfolio daily return, on a date where every selected asset has a simple return,

`r_p,t = sum(w_i * r_i,t)`

The portfolio total return compounds those daily portfolio returns. Portfolio volatility and the Sharpe ratio use the same annualization definitions on that portfolio series.

The plotted portfolio wealth series and the drawdown series start from different baselines. `portfolio_wealth_index` is `100 * cumprod(1 + r_p)` on the included dates. The first plotted wealth observation is `100 * (1 + first portfolio return)`, so it already includes that return. `portfolio_drawdown` builds a separate wealth path that inserts a starting value of 1 before the first portfolio return, then measures drawdown from that path. The inserted 1 is the drawdown baseline. It is not the first point on the wealth chart.

## Data handling and validation rules

A row is flagged, and kept, when:

| Check | Severity | Rule |
| --- | --- | --- |
| `missing_or_invalid_date` | Error | The date is missing or could not be parsed. |
| `missing_ohlc` | Error | Open, high, low, or close is missing. |
| `non_positive_price` | Error | Any of open, high, low, or close is zero or negative. |
| `high_below_ohlc` | Error | High is below open, high, low, or close. Checked only when all four prices are present. |
| `low_above_ohlc` | Error | Low is above open, high, low, or close. Checked only when all four prices are present. |
| `missing_volume` | Error | Volume is missing. |
| `negative_volume` | Error | Volume is negative. |
| `zero_volume` | Warning | Volume is zero. The price bar can still be used. |
| `duplicate_row` | Error | The full row is repeated. Every copy is flagged, including the first. |
| `duplicate_date_ticker` | Error | More than one row shares the same date and ticker. Every copy is flagged. |

The overview counts of duplicate rows and duplicate asset-dates use pandas' default duplicate count, which counts extra copies. The validation flags use `keep=False`, so every copy can be inspected. Both views are shown. Neither one deletes rows.

An eligible close has a valid date, a close greater than zero, and no validation error. A zero-volume warning does not remove the close. Eligible closes are sorted by date. They are not forward-filled.

Duplicate date-ticker rows block the whole asset. No copy is selected, and returns are not calculated. An asset with fewer than two eligible closes is not analyzed and is left off the charts.

## Missing-data limitations

A missing close stays in the date sequence. The return on that date is missing, and the next return is missing as well, because it has no previous close. Neighboring prices are not joined into one return, and the gap is not filled with zero.

Statistics such as the mean and volatility use the valid returns after that gap-preserving series exists. Total return, CAGR, and maximum drawdown require an unbroken path between the first and last eligible close. A gap inside that span leaves those three metrics unavailable. The annualized mean can still be reported from the valid returns.

Correlation uses pairwise dates where both assets have a return, with a minimum of two paired returns. The portfolio uses a stricter rule: a date is included only when every selected asset has a return. A pairwise correlation and a portfolio path can therefore use different dates. Missing returns are not replaced with zero in either calculation.

In CSV output, a missing daily return is a blank field. **Unavailable** marks a metric that was not calculated. A calculated zero remains zero.

## Portfolio weighting assumptions

Weights are entered as percentages. Each entry is read to the nearest 0.01 percentage point. The weights are used only when every weight is zero or positive and the percentages sum to exactly 100.00. They are never rescaled.

The default for a new selection is an equal split of 100.00, with any remainder of 0.01 points placed on the first names. Three assets start at 33.34, 33.33, and 33.33. An asset added after that starts at 0, so the existing weights stay as entered.

The page analyzes a portfolio only when at least two eligible assets are selected and the weights pass the check. The portfolio is rebalanced to those weights every included day. A selected asset with weight zero still has to have a return on a date for that date to be included. Dates that fail that rule are omitted. They are not treated as zero-return days.

If the weights are invalid, portfolio returns are not calculated. The export records the entered weights as not used.

## Analytical limitations

- The sample prices are simulated. They are not a market history.
- The notebook uses a different simulation and must not be read as the dashboard's sample.
- Annualization assumes 252 trading sessions and does not use the calendar span of the file.
- The Sharpe ratio uses a zero cash rate and the arithmetic mean of simple returns.
- CAGR is a compounded growth rate over the count of valid daily returns. It is a different number from the annualized arithmetic mean.
- Historical VaR and CVaR are descriptions of the observed portfolio returns. They are not a forecast and they are not a guarantee of a future loss.
- Pearson correlation measures linear association in the paired returns. It does not identify a cause, and a low correlation in this sample does not establish future diversification.
- The page has no user accounts, saved portfolios, or live market connection. This repository does not describe a deployed service.

## Disclaimer

This application is for analytical and educational purposes. It does not provide investment advice, a recommendation to buy or sell, or a statement of future performance.
