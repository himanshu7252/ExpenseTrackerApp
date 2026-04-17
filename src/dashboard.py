from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.analysis import (  # noqa: E402
    build_kpis,
    category_analysis,
    detect_overspending,
    monthly_analysis,
    payment_method_analysis,
)
from src.data_generator import generate_synthetic_expenses  # noqa: E402
from src.data_processor import clean_expense_data  # noqa: E402


@st.cache_data
def load_data(data_path: Path) -> pd.DataFrame:
    if data_path.exists():
        df = pd.read_csv(data_path)
    else:
        synthetic_df = generate_synthetic_expenses(num_records=900, months=12, seed=42)
        df, _ = clean_expense_data(synthetic_df)
        data_path.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(data_path, index=False)

    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    return df.dropna(subset=["date"]).reset_index(drop=True)


def main() -> None:
    st.set_page_config(page_title="Expense Tracker Dashboard", page_icon="💸", layout="wide")
    st.title("Expense Tracker Dashboard")
    st.caption("Interactive analytics for synthetic or user-provided expense data")

    cleaned_data_path = PROJECT_ROOT / "data" / "expenses_cleaned.csv"
    df = load_data(cleaned_data_path)

    if df.empty:
        st.warning("No data found. Run main.py first to generate cleaned data.")
        return

    st.sidebar.header("Filters")
    min_date = df["date"].min().date()
    max_date = df["date"].max().date()

    selected_dates = st.sidebar.date_input(
        "Date Range",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date,
    )

    if isinstance(selected_dates, tuple) and len(selected_dates) == 2:
        start_date, end_date = selected_dates
    else:
        start_date, end_date = min_date, max_date

    all_categories = sorted(df["category"].dropna().unique().tolist())
    selected_categories = st.sidebar.multiselect(
        "Categories",
        options=all_categories,
        default=all_categories,
    )

    all_payments = sorted(df["payment_method"].dropna().unique().tolist())
    selected_payments = st.sidebar.multiselect(
        "Payment Methods",
        options=all_payments,
        default=all_payments,
    )

    filtered_df = df.loc[
        (df["date"].dt.date >= start_date)
        & (df["date"].dt.date <= end_date)
        & (df["category"].isin(selected_categories))
        & (df["payment_method"].isin(selected_payments))
    ].copy()

    if filtered_df.empty:
        st.error("No records match the selected filters.")
        return

    if "month_year" not in filtered_df.columns:
        filtered_df["month_year"] = filtered_df["date"].dt.to_period("M").astype(str)

    kpis = build_kpis(filtered_df)
    category_df = category_analysis(filtered_df)
    monthly_df = monthly_analysis(filtered_df)
    payment_df = payment_method_analysis(filtered_df)
    overspending_df = detect_overspending(monthly_df)

    metric_columns = st.columns(4)
    metric_columns[0].metric("Total Spend", f"{kpis['total_spend']:.2f}")
    metric_columns[1].metric("Transactions", f"{kpis['transactions']}")
    metric_columns[2].metric("Avg Transaction", f"{kpis['avg_transaction']:.2f}")
    metric_columns[3].metric("Top Category", kpis["top_category"])

    left, right = st.columns(2)

    with left:
        st.subheader("Category-wise Spending")
        fig_category = px.bar(
            category_df,
            x="category",
            y="total_spend",
            color="category",
            text="share_pct",
            labels={"share_pct": "Share %"},
        )
        fig_category.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
        fig_category.update_layout(showlegend=False)
        st.plotly_chart(fig_category, use_container_width=True)

    with right:
        st.subheader("Payment Method Mix")
        fig_payment = px.pie(
            payment_df,
            values="total_spend",
            names="payment_method",
            hole=0.45,
        )
        st.plotly_chart(fig_payment, use_container_width=True)

    st.subheader("Monthly Trend")
    fig_trend = px.line(
        monthly_df,
        x="month_year",
        y="total_spend",
        markers=True,
    )
    st.plotly_chart(fig_trend, use_container_width=True)

    flagged = overspending_df.loc[overspending_df["overspending"]]
    st.subheader("Overspending Alerts")
    if flagged.empty:
        st.success("No overspending month detected with the default threshold.")
    else:
        st.dataframe(
            flagged[["month_year", "total_spend", "rolling_3m_avg", "overspend_pct"]].round(2),
            use_container_width=True,
        )

    st.subheader("Filtered Data Preview")
    st.dataframe(filtered_df.head(20), use_container_width=True)


if __name__ == "__main__":
    main()
