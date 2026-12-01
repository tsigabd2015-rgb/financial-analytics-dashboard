import sys
from pathlib import Path

import streamlit as st
import pandas as pd
import plotly.express as px

_PACKAGE_SRC = Path(__file__).resolve().parents[1] / "src"
if str(_PACKAGE_SRC) not in sys.path:
    sys.path.insert(0, str(_PACKAGE_SRC))

from financial_analytics.charts import (
    correlation_figure,
    cumulative_figure,
    drawdown_figure,
    drawdown_series,
    price_figure,
    visualization_closes,
)
from financial_analytics.config import PERFORMANCE_COLUMNS, TRADING_DAYS
from financial_analytics.data_io import prepare_market_data, read_market_file
from financial_analytics.export import (
    asset_performance_frame,
    build_excel_report,
    daily_asset_return_frame,
    frame_to_csv_bytes,
    normalized_source_frame,
    portfolio_path_frame,
    portfolio_risk_csv_frame,
    portfolio_weight_frame,
)
from financial_analytics.formatting import format_performance_value
from financial_analytics.performance import performance_table
from financial_analytics.portfolio import (
    equal_weight_percents,
    portfolio_daily_returns,
    portfolio_drawdown,
    portfolio_metrics,
    portfolio_wealth_index,
    weight_fractions,
)
from financial_analytics.sample import generate_sample_data
from financial_analytics.validation import (
    VALIDATION_CHECKS,
    issue_labels,
    validation_flags,
    validation_summary,
)

# --------------------------------------------------
# 1. Page configuration
# --------------------------------------------------

st.set_page_config(
    page_title="Financial Analytics Dashboard",
    page_icon="📊",
    layout="wide"
)

# --------------------------------------------------
# 2. Dashboard title
# --------------------------------------------------

st.title("📊 Financial Analytics Dashboard")

st.markdown(
    """
    Explore financial market data, evaluate asset performance,
    and understand investment risk using interactive analytics.
    """
)

st.divider()

# --------------------------------------------------
# 3. Sidebar
# --------------------------------------------------

st.sidebar.header("Data Settings")

uploaded_file = st.sidebar.file_uploader(
    "Upload financial data",
    type=["csv", "xlsx"]
)

# --------------------------------------------------
# 5. Load financial data
# --------------------------------------------------

if uploaded_file is not None:

    try:
        prices = read_market_file(uploaded_file.name, uploaded_file)

        st.sidebar.success("File uploaded successfully")

    except Exception as error:
        st.error(f"Could not read the uploaded file: {error}")
        st.stop()

else:
    prices = generate_sample_data()
    st.sidebar.info("Using generated sample data")


# --------------------------------------------------
# 6. Basic data preparation
# --------------------------------------------------

missing_columns = prepare_market_data(prices)

if missing_columns:
    st.error(f"Missing required columns: {missing_columns}")
    st.stop()

# --------------------------------------------------
# 7. Dashboard overview
# --------------------------------------------------

st.subheader("Market Data Overview")

col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric(
        "Total Records",
        f"{len(prices):,}"
    )

with col2:
    st.metric(
        "Number of Assets",
        prices["ticker"].nunique()
    )

with col3:
    st.metric(
        "Start Date",
        str(prices["date"].min().date())
        if prices["date"].notna().any()
        else "N/A"
    )

with col4:
    st.metric(
        "End Date",
        str(prices["date"].max().date())
        if prices["date"].notna().any()
        else "N/A"
    )

st.divider()

# --------------------------------------------------
# 8. Data preview
# --------------------------------------------------

st.subheader("Financial Data Preview")

st.dataframe(
    prices.head(20),
    width="stretch"
)

# --------------------------------------------------
# 9. Basic data quality
# --------------------------------------------------

st.subheader("Initial Data Quality")

quality_col1, quality_col2, quality_col3 = st.columns(3)

with quality_col1:
    st.metric(
        "Missing Values",
        f"{prices.isna().sum().sum():,}"
    )

with quality_col2:
    st.metric(
        "Duplicate Rows",
        f"{prices.duplicated().sum():,}"
    )

with quality_col3:
    st.metric(
        "Duplicate Asset-Dates",
        f"{prices.duplicated(['date', 'ticker']).sum():,}"
    )

st.caption(
    "These three counts are a quick scan. The validation module below "
    "applies the price, volume, and duplicate rules and leaves every row in place."
)

# --------------------------------------------------
# 10. Financial data validation
# --------------------------------------------------

st.subheader("Financial Data Validation")

st.markdown(
    """
    Required columns are `date`, `ticker`, `open`, `high`, `low`, `close`,
    and `volume`. A file that omits one of them stops above, before these
    row checks. Rows that fail a check stay in the data. Nothing is deleted
    or rewritten.
    """
)

with st.expander("Validation rules"):
    st.markdown(
        """
        **Errors**

        - **Date.** A blank or unparseable date is an error.
        - **OHLC.** Open, high, low, and close must all be present and greater
          than zero. High must be at least as large as the other three prices.
          Low must be no larger than the other three. A missing price is reported
          as missing, not as a high/low failure.
        - **Volume.** A missing volume and a negative volume are errors.
        - **Duplicates.** A repeated full row, or two rows with the same date
          and ticker, is an error. The count includes every copy so the first
          row in the group can be inspected. The overview above counts only
          the extra copies.

        **Warning**

        - **Zero volume.** The session traded no shares. That does not, by
          itself, make the open, high, low, or close invalid.
        """
    )

flags = validation_flags(prices)
summary = validation_summary(flags)
error_checks = [name for name, severity, _ in VALIDATION_CHECKS if severity == "Error"]
warning_checks = [name for name, severity, _ in VALIDATION_CHECKS if severity == "Warning"]
rows_with_errors = flags[error_checks].any(axis=1)
rows_with_warnings = flags[warning_checks].any(axis=1)
warning_only = rows_with_warnings & ~rows_with_errors
clean_rows = ~rows_with_errors & ~rows_with_warnings

metric_cols = st.columns(4)
metric_cols[0].metric("Rows with errors", f"{int(rows_with_errors.sum()):,}")
metric_cols[1].metric("Warning only", f"{int(warning_only.sum()):,}")
metric_cols[2].metric("Clean rows", f"{int(clean_rows.sum()):,}")
metric_cols[3].metric(
    "Failed checks",
    f"{int((summary['Result'] != 'Pass').sum()):,}",
)

st.dataframe(
    summary,
    width="stretch",
    hide_index=True,
)

st.markdown("**Problematic records**")

issue_options = ["All errors and warnings"] + [
    check for check, _, _ in VALIDATION_CHECKS
]
selected_issue = st.selectbox(
    "Inspect",
    issue_options,
    help="The table lists matching rows. The loaded data is left unchanged.",
)

if selected_issue == "All errors and warnings":
    selected_mask = rows_with_errors | rows_with_warnings
else:
    selected_mask = flags[selected_issue]

problem_rows = prices.loc[selected_mask].copy()
problem_rows.insert(0, "issues", issue_labels(flags.loc[selected_mask]))

if problem_rows.empty:
    st.success("No records match this check.")
else:
    st.dataframe(problem_rows, width="stretch")
    st.caption(
        f"{len(problem_rows):,} row(s) shown. These rows are still in the loaded data."
    )

# --------------------------------------------------
# 11. Financial performance analysis
# --------------------------------------------------

st.subheader("Financial Performance Analysis")

st.markdown(
    """
    Metrics use only eligible closes: a valid date, a positive close, and no
    validation error on that row. Zero-volume rows stay eligible. Observations
    are sorted by date. Missing closes are not forward-filled, and daily returns
    use `pct_change(fill_method=None)`. Invalid rows stay in the loaded data.
    **Unavailable** means the metric was not calculated. It is not a zero result.
    """
)

with st.expander("Metric definitions"):
    st.markdown(
        f"""
        Daily return is `close / previous close - 1`. Only a return between two
        consecutive eligible closes is kept.

        - **Total return** = final close / initial close − 1.
        - **CAGR** = (final close / initial close) ** ({TRADING_DAYS} / N) − 1.
        - **Annualized arithmetic mean** = average daily return × {TRADING_DAYS}.
        - **Annualized volatility** = sample standard deviation of daily returns × √{TRADING_DAYS}.
        - **Sharpe ratio** = daily mean / daily sample standard deviation × √{TRADING_DAYS},
          with a cash rate of zero. It is unavailable when volatility is zero or
          there are fewer than two daily returns.
        - **Maximum drawdown** = the lowest close / running maximum close − 1.
        - **Best and worst day** are the largest and smallest daily returns.
        - **Positive-return days** is the share of valid daily returns that are above zero.
        - **N** is the number of valid daily returns.

        Total return, CAGR, and maximum drawdown are unavailable when a missing
        or ineligible close sits between the first and last eligible close.
        An asset with duplicate date-ticker rows is not analyzed.
        """
    )

performance = performance_table(prices, flags)

if performance.empty:
    st.info("No assets are available to analyze.")
else:
    display_columns = ["status"] + [key for key, _ in PERFORMANCE_COLUMNS]
    display = pd.DataFrame(index=performance.index)
    display["status"] = performance["status"]
    for key, _ in PERFORMANCE_COLUMNS:
        display[key] = [
            format_performance_value(key, performance.loc[ticker, key])
            for ticker in performance.index
        ]
    display = display.reset_index()
    st.markdown("**Asset comparison**")
    st.dataframe(display, width="stretch", hide_index=True)

    asset_names = performance.index.astype(str).tolist()
    selected_asset = st.selectbox("Asset", asset_names)
    selected = performance.loc[selected_asset]

    st.markdown(f"**{selected_asset}**")
    if selected["status"] != "Analyzed":
        st.warning(selected["reason"] or "This asset cannot be analyzed.")
    else:
        st.caption(
            f"{int(selected['eligible_closes'])} eligible closes and "
            f"{format_performance_value('n_returns', selected['n_returns'])} valid daily returns."
        )
        if selected["reason"]:
            st.info(selected["reason"])

    detail_labels = PERFORMANCE_COLUMNS
    detail_row_one = detail_labels[:5]
    detail_row_two = detail_labels[5:]
    for detail_row in (detail_row_one, detail_row_two):
        detail_cols = st.columns(len(detail_row))
        for column, (key, label) in zip(detail_cols, detail_row):
            column.metric(label, format_performance_value(key, selected[key]))


st.subheader("Financial Visualizations")

st.markdown(
    """
    Charts use the same eligible closes as the performance section. A missing
    close stays missing and is not forward-filled. An asset with duplicate
    date-ticker rows, or with fewer than two eligible closes, is left off the
    charts. The loaded rows are not changed.
    """
)

chart_closes, chart_notes = visualization_closes(prices, flags)
if chart_notes:
    for asset_name, note in chart_notes.items():
        st.warning(f"{asset_name}: {note}")

if chart_closes.empty:
    st.info("No asset has enough eligible closes to chart.")
else:
    chart_choices = chart_closes.columns.astype(str).tolist()
    chosen_assets = st.multiselect(
        "Assets to chart",
        chart_choices,
        default=chart_choices,
    )
    if not chosen_assets:
        st.info("Select at least one asset.")
    else:
        chosen = chart_closes[chosen_assets]
        price_tab, cumulative_tab, drawdown_tab, correlation_tab = st.tabs(
            ["Prices", "Cumulative returns", "Drawdown", "Correlation"]
        )

        with price_tab:
            st.plotly_chart(price_figure(chosen), width="stretch")
            st.caption("Each point is an eligible closing price. The line stops where a close is missing.")

        with cumulative_tab:
            st.plotly_chart(cumulative_figure(chosen), width="stretch")
            st.caption(
                "The index starts at 100 on the first eligible close and compounds "
                "daily simple returns from `pct_change(fill_method=None)`. A missing "
                "close stays missing, so the line breaks instead of connecting the "
                "prices on either side. The missing return is not replaced with zero. "
                "A later point is the observed close relative to the first eligible close."
            )

        with drawdown_tab:
            gapped = [
                name
                for name in chosen.columns
                if drawdown_series(chosen[name]) is None
            ]
            figure = drawdown_figure(chosen)
            if figure is None:
                st.info(
                    "Drawdown needs an unbroken sequence of at least two eligible closes. "
                    "None of the selected assets has that path."
                )
            else:
                st.plotly_chart(figure, width="stretch")
            if gapped:
                st.warning(
                    "Drawdown is not plotted for "
                    + ", ".join(gapped)
                    + " because a missing close sits inside the price path. "
                    "The running peak is not carried across that gap."
                )
            st.caption(
                "Drawdown is the close divided by the running peak, minus one, shown as a percentage. "
                "Only close-to-close values on a complete path are used."
            )

        with correlation_tab:
            if len(chosen.columns) < 2:
                st.info("Select at least two assets to calculate a correlation.")
            else:
                figure = correlation_figure(chosen)
                if figure is None:
                    st.info(
                        "These assets do not have at least two aligned daily returns. "
                        "Missing returns were not filled with zero."
                    )
                else:
                    st.plotly_chart(figure, width="stretch", key="asset_correlation")
            st.caption(
                "Pearson correlation measures linear association between daily simple returns "
                "on dates where both assets have a return. It does not measure causation. "
                "Missing returns are left missing and are not replaced with zero."
            )


# --------------------------------------------------
# 12. Portfolio risk analysis
# --------------------------------------------------

portfolio_export = {
    "assets": [],
    "entered_percents": {},
    "fractions": None,
    "weight_error": "Select at least two eligible assets.",
    "daily": None,
    "metrics": None,
}

st.divider()
st.subheader("Portfolio Risk Analysis")

st.markdown(
    """
    The portfolio is rebalanced to the same weights every day. Its return on a
    date is the weighted sum of the selected assets' daily simple returns.
    A date is included only when every selected asset has a return that day.
    Missing returns are not replaced with zero, and weights are not rescaled
    when a date is dropped. The loaded rows are not changed.
    """
)

if chart_closes.empty or len(chart_closes.columns) < 2:
    st.info("Portfolio analysis needs at least two assets with two or more eligible closes.")
else:
    portfolio_choices = chart_closes.columns.astype(str).tolist()
    portfolio_names = st.multiselect(
        "Portfolio assets",
        portfolio_choices,
        default=portfolio_choices,
    )

    portfolio_export["assets"] = list(portfolio_names)
    if len(portfolio_names) < 2:
        portfolio_export["weight_error"] = (
            "Select at least two eligible assets. A one-asset portfolio is not analyzed here."
        )
        st.info("Select at least two eligible assets. A one-asset portfolio is not analyzed here.")
    else:
        if st.button("Use equal weights"):
            st.session_state["_portfolio_equal_weights"] = True
        if st.session_state.pop("_portfolio_equal_weights", False):
            for name, percent in equal_weight_percents(portfolio_names).items():
                st.session_state[f"port_w_{name}"] = percent

        unset_names = [name for name in portfolio_names if f"port_w_{name}" not in st.session_state]
        if len(unset_names) == len(portfolio_names):
            for name, percent in equal_weight_percents(portfolio_names).items():
                st.session_state[f"port_w_{name}"] = percent
        else:
            for name in unset_names:
                st.session_state[f"port_w_{name}"] = 0.0

        st.caption(
            "Enter each weight as a percentage. Weights must be zero or positive and "
            "must sum to 100.00. They are not rescaled to force that total."
        )
        weight_columns = st.columns(min(len(portfolio_names), 4))
        entered_percents: dict[str, float] = {}
        for position, name in enumerate(portfolio_names):
            entered_percents[name] = weight_columns[position % len(weight_columns)].number_input(
                f"{name} weight (%)",
                min_value=0.0,
                max_value=100.0,
                step=0.01,
                format="%.2f",
                key=f"port_w_{name}",
            )
        portfolio_export["entered_percents"] = dict(entered_percents)

        allocation = pd.DataFrame(
            {
                "Asset": list(entered_percents),
                "Weight": [f"{value:.2f}%" for value in entered_percents.values()],
            }
        )
        st.markdown("**Selected allocation**")
        st.dataframe(allocation, width="stretch", hide_index=True)

        fractions, weight_error = weight_fractions(entered_percents)
        portfolio_export["fractions"] = fractions
        portfolio_export["weight_error"] = weight_error
        if weight_error:
            st.error(weight_error)
        else:
            daily, excluded_dates = portfolio_daily_returns(
                chart_closes[portfolio_names],
                fractions,
            )
            excluded_word = "date" if len(excluded_dates) == 1 else "dates"
            st.markdown(
                f"**{len(daily)}** overlapping portfolio dates are used. "
                f"**{len(excluded_dates)}** {excluded_word} "
                f"{'is' if len(excluded_dates) == 1 else 'are'} excluded because at least one "
                "selected asset has no valid simple return. A selected asset is still "
                "required on each date when its weight is zero. Excluded dates are omitted. "
                "They are not treated as zero-return days."
            )
            if len(excluded_dates):
                with st.expander("Dates excluded because a selected asset return is missing"):
                    preview = excluded_dates[:30]
                    st.write(", ".join(timestamp.strftime("%Y-%m-%d") for timestamp in preview))
                    if len(excluded_dates) > len(preview):
                        st.caption(f"Showing 30 of {len(excluded_dates)} excluded dates.")

            metrics = portfolio_metrics(daily)
            portfolio_export["daily"] = daily
            portfolio_export["metrics"] = metrics
            if metrics["status"] != "Analyzed":
                st.warning(metrics["reason"])
            else:
                if metrics["reason"]:
                    st.info(metrics["reason"])

                st.markdown("**Portfolio performance**")
                performance_labels = [
                    ("total_return", "Total portfolio return"),
                    ("mean_ann", "Annualized arithmetic mean"),
                    ("vol_ann", "Annualized volatility"),
                    ("sharpe_rf0", "Sharpe ratio (rf = 0)"),
                    ("max_drawdown", "Maximum drawdown"),
                    ("best_day", "Best daily return"),
                    ("worst_day", "Worst daily return"),
                    ("pct_up_days", "Positive-return days"),
                ]
                for start in (0, 4):
                    row = st.columns(4)
                    for column, (key, label) in zip(row, performance_labels[start:start + 4]):
                        column.metric(label, format_performance_value(key, metrics[key]))
                st.caption(
                    f"{metrics['n_returns']} portfolio returns. "
                    "Total return compounds those returns. "
                    "The annualized mean is the average daily portfolio return × 252. "
                    "Volatility is the sample standard deviation × √252. "
                    "The Sharpe ratio uses a cash rate of zero and is unavailable when volatility is zero."
                )

                st.markdown("**Portfolio risk**")
                risk_left, risk_right = st.columns(2)
                risk_left.metric("Historical VaR (95%)", format_performance_value("vol_ann", metrics["var_95"]))
                risk_right.metric("Historical CVaR (95%)", format_performance_value("vol_ann", metrics["cvar_95"]))
                st.markdown(
                    """
                    Historical VaR at 95% confidence is the loss equal to the negative of the
                    5th percentile of the observed portfolio returns. The percentile uses the
                    linear empirical quantile. Historical CVaR is the loss equal to the negative
                    of the mean of the observed returns at or below that 5th percentile.
                    Both are reported as positive loss amounts when the tail returns are negative.
                    They describe this sample only. They are not guaranteed loss limits, and a
                    future loss can be larger.
                    """
                )

                st.markdown("**Diversification**")
                st.dataframe(
                    pd.DataFrame(
                        {
                            "Asset": fractions.index.astype(str),
                            "Weight": [f"{value:.2%}" for value in fractions],
                        }
                    ),
                    width="stretch",
                    hide_index=True,
                )
                corr_fig = correlation_figure(chart_closes[portfolio_names])
                if corr_fig is None:
                    st.info(
                        "The selected assets do not have two aligned daily returns. "
                        "Missing returns were not filled with zero."
                    )
                else:
                    st.plotly_chart(corr_fig, width="stretch", key="portfolio_correlation")
                st.markdown(
                    """
                    Portfolio variance depends on each asset's variance and on the correlations
                    among their returns. When returns do not move perfectly together, part of
                    each asset's variation can offset variation in the others, so the portfolio
                    can be less volatile than the weighted assets would be on their own.
                    A low historical correlation does not guarantee that the assets will keep
                    diversifying the portfolio. Correlation is linear association in this sample,
                    not a description of what the assets will do next.
                    """
                )

                (
                    wealth_tab,
                    drawdown_tab,
                    distribution_tab,
                    allocation_tab,
                    risk_tab,
                ) = st.tabs(
                    [
                        "Cumulative performance",
                        "Drawdown",
                        "Return distribution",
                        "Allocation",
                        "Risk summary",
                    ]
                )

                with wealth_tab:
                    wealth = portfolio_wealth_index(daily).rename("Index").reset_index()
                    wealth_fig = px.line(
                        wealth,
                        x="date",
                        y="Index",
                        title="Portfolio cumulative performance",
                    )
                    wealth_fig.update_traces(
                        hovertemplate="Date: %{x|%Y-%m-%d}<br>Index: %{y:.2f}<extra></extra>"
                    )
                    wealth_fig.update_layout(
                        xaxis_title="Date",
                        yaxis_title="Index (100 before the first portfolio return)",
                    )
                    st.plotly_chart(wealth_fig, width="stretch", key="portfolio_wealth")
                    st.caption(
                        "The index compounds the constant-weight portfolio returns. "
                        "Dates missing any selected asset return are left out of the path."
                    )

                with drawdown_tab:
                    drawdown = (portfolio_drawdown(daily) * 100).rename("Drawdown").reset_index()
                    drawdown_fig = px.line(
                        drawdown,
                        x="date",
                        y="Drawdown",
                        title="Portfolio drawdown from the running peak",
                    )
                    drawdown_fig.update_traces(
                        hovertemplate="Date: %{x|%Y-%m-%d}<br>Drawdown: %{y:.2f}%<extra></extra>"
                    )
                    drawdown_fig.update_layout(
                        xaxis_title="Date",
                        yaxis_title="Drawdown from peak (%)",
                    )
                    st.plotly_chart(drawdown_fig, width="stretch", key="portfolio_drawdown")
                    st.caption(
                        "Wealth starts at 1 before the first overlapping return. "
                        "Drawdown is wealth divided by its running peak, minus one."
                    )

                with distribution_tab:
                    distribution = pd.DataFrame({"Daily return (%)": daily.to_numpy() * 100})
                    dist_fig = px.histogram(
                        distribution,
                        x="Daily return (%)",
                        nbins=30,
                        title="Portfolio daily return distribution",
                    )
                    dist_fig.update_layout(
                        xaxis_title="Daily portfolio return (%)",
                        yaxis_title="Number of days",
                    )
                    st.plotly_chart(dist_fig, width="stretch", key="portfolio_distribution")

                with allocation_tab:
                    alloc_fig = px.pie(
                        pd.DataFrame(
                            {"Asset": fractions.index.astype(str), "Weight": fractions.to_numpy()}
                        ),
                        names="Asset",
                        values="Weight",
                        title="Portfolio allocation",
                    )
                    alloc_fig.update_traces(
                        hovertemplate="%{label}: %{percent:.2%}<extra></extra>"
                    )
                    st.plotly_chart(alloc_fig, width="stretch", key="portfolio_allocation")

                with risk_tab:
                    risk_summary = pd.DataFrame(
                        {
                            "Measure": [
                                "Annualized volatility",
                                "Historical VaR 95%",
                                "Historical CVaR 95%",
                            ],
                            "Percent": [
                                metrics["vol_ann"] * 100,
                                metrics["var_95"] * 100,
                                metrics["cvar_95"] * 100,
                            ],
                        }
                    )
                    risk_fig = px.bar(
                        risk_summary,
                        x="Measure",
                        y="Percent",
                        title="Portfolio risk summary",
                    )
                    risk_fig.update_traces(
                        hovertemplate="%{x}: %{y:.2f}%<extra></extra>"
                    )
                    risk_fig.update_layout(xaxis_title="", yaxis_title="Percent")
                    st.plotly_chart(risk_fig, width="stretch", key="portfolio_risk")
                    st.caption(
                        "VaR and CVaR are positive loss amounts from this return sample. "
                        "They are not limits on future losses."
                    )


# --------------------------------------------------
# 13. Professional data export
# --------------------------------------------------

st.divider()
st.subheader("Export & Reports")

st.markdown(
    """
    The files use the records loaded above. Dates and numbers are parsed, and
    every source row is kept. A failed validation check is labeled. It is not
    removed or corrected. Portfolio files use the assets and weights currently
    selected in Portfolio Risk Analysis. A metric that was not calculated is
    labeled **Unavailable**.
    """
)

source_csv = normalized_source_frame(prices, flags)
performance_csv = asset_performance_frame(performance, textual=True)
returns_csv, _omitted_assets = daily_asset_return_frame(prices, flags)
weight_csv = portfolio_weight_frame(portfolio_export)
path_csv = portfolio_path_frame(portfolio_export["daily"])
risk_csv = portfolio_risk_csv_frame(portfolio_export)
workbook_bytes = build_excel_report(
    prices,
    flags,
    summary,
    int(rows_with_errors.sum()),
    int(warning_only.sum()),
    int(clean_rows.sum()),
    performance,
    portfolio_export,
)

st.download_button(
    "Download Excel report",
    data=workbook_bytes,
    file_name="financial_analytics_report.xlsx",
    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    key="download_excel_report",
)

st.markdown("**CSV downloads**")
csv_downloads = [
    ("Normalized source data", source_csv, "normalized_source_data.csv", "download_source_csv"),
    ("Asset performance", performance_csv, "asset_performance.csv", "download_performance_csv"),
    ("Daily asset returns", returns_csv, "daily_asset_returns.csv", "download_returns_csv"),
    ("Portfolio daily performance", path_csv, "portfolio_daily_performance.csv", "download_portfolio_path_csv"),
    ("Portfolio risk", risk_csv, "portfolio_risk.csv", "download_portfolio_risk_csv"),
    ("Portfolio weights", weight_csv, "portfolio_weights.csv", "download_portfolio_weights_csv"),
]
csv_columns = st.columns(2)
for position, (label, frame, file_name, key) in enumerate(csv_downloads):
    csv_columns[position % 2].download_button(
        label,
        data=frame_to_csv_bytes(frame),
        file_name=file_name,
        mime="text/csv",
        key=key,
    )

st.caption(
    "Missing daily returns are blank. They are not stored as zero. "
    "An asset with duplicate date-ticker rows is left out of the return file "
    "because no return series was calculated."
)
if portfolio_export["weight_error"]:
    st.info(portfolio_export["weight_error"] + " The portfolio files record that result and do not fill in returns.")
