from __future__ import annotations

from typing import Dict

import numpy as np
import pandas as pd


def build_kpis(df: pd.DataFrame) -> Dict[str, float]:
    total_spend = float(df["amount"].sum())
    avg_transaction = float(df["amount"].mean())
    max_transaction = float(df["amount"].max())
    transactions = int(df["amount"].count())
    active_months = int(df["month_year"].nunique())
    top_category = str(df.groupby("category")["amount"].sum().idxmax())

    return {
        "total_spend": round(total_spend, 2),
        "avg_transaction": round(avg_transaction, 2),
        "max_transaction": round(max_transaction, 2),
        "transactions": transactions,
        "active_months": active_months,
        "top_category": top_category,
    }


def category_analysis(df: pd.DataFrame) -> pd.DataFrame:
    summary = (
        df.groupby("category", as_index=False)
        .agg(
            total_spend=("amount", "sum"),
            transactions=("amount", "count"),
            avg_spend=("amount", "mean"),
        )
        .sort_values(by="total_spend", ascending=False)
    )
    summary["share_pct"] = (summary["total_spend"] / summary["total_spend"].sum() * 100).round(2)
    summary["total_spend"] = summary["total_spend"].round(2)
    summary["avg_spend"] = summary["avg_spend"].round(2)
    return summary.reset_index(drop=True)


def monthly_analysis(df: pd.DataFrame) -> pd.DataFrame:
    monthly = (
        df.groupby("month_year", as_index=False)
        .agg(
            total_spend=("amount", "sum"),
            transactions=("amount", "count"),
            avg_transaction=("amount", "mean"),
        )
    )
    monthly["month"] = pd.to_datetime(monthly["month_year"])
    monthly = monthly.sort_values("month").reset_index(drop=True)
    monthly["total_spend"] = monthly["total_spend"].round(2)
    monthly["avg_transaction"] = monthly["avg_transaction"].round(2)
    return monthly


def payment_method_analysis(df: pd.DataFrame) -> pd.DataFrame:
    payment = (
        df.groupby("payment_method", as_index=False)
        .agg(total_spend=("amount", "sum"), transactions=("amount", "count"))
        .sort_values(by="total_spend", ascending=False)
        .reset_index(drop=True)
    )
    payment["share_pct"] = (payment["total_spend"] / payment["total_spend"].sum() * 100).round(2)
    payment["total_spend"] = payment["total_spend"].round(2)
    return payment


def merchant_analysis(df: pd.DataFrame, top_n: int = 10) -> pd.DataFrame:
    merchant = (
        df.groupby("merchant", as_index=False)
        .agg(total_spend=("amount", "sum"), transactions=("amount", "count"))
        .sort_values(by="total_spend", ascending=False)
        .head(top_n)
        .reset_index(drop=True)
    )
    merchant["total_spend"] = merchant["total_spend"].round(2)
    return merchant


def weekday_analysis(df: pd.DataFrame) -> pd.DataFrame:
    day_order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    weekday = (
        df.groupby("day_name", as_index=False)
        .agg(total_spend=("amount", "sum"), transactions=("amount", "count"))
        .reset_index(drop=True)
    )
    weekday["day_name"] = pd.Categorical(weekday["day_name"], categories=day_order, ordered=True)
    weekday = weekday.sort_values("day_name").reset_index(drop=True)
    weekday["total_spend"] = weekday["total_spend"].round(2)
    return weekday


def detect_overspending(monthly_df: pd.DataFrame, threshold: float = 1.2) -> pd.DataFrame:
    """
    Flag a month as overspending if spend exceeds threshold x trailing 3-month average.
    """
    overspending_df = monthly_df.copy().sort_values("month").reset_index(drop=True)
    overspending_df["rolling_3m_avg"] = (
        overspending_df["total_spend"].shift(1).rolling(window=3, min_periods=2).mean()
    )

    overspending_df["overspending"] = (
        overspending_df["rolling_3m_avg"].notna()
        & (overspending_df["total_spend"] > overspending_df["rolling_3m_avg"] * threshold)
    )

    overspending_df["overspend_pct"] = np.where(
        overspending_df["rolling_3m_avg"].notna(),
        (
            (overspending_df["total_spend"] - overspending_df["rolling_3m_avg"])
            / overspending_df["rolling_3m_avg"]
            * 100
        ).round(2),
        np.nan,
    )

    return overspending_df
