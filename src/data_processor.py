from __future__ import annotations

from typing import Dict, Tuple

import pandas as pd


REQUIRED_COLUMNS = ["date", "category", "amount", "payment_method", "merchant"]


def _standardize_columns(df: pd.DataFrame) -> pd.DataFrame:
    renamed = df.copy()
    renamed.columns = [column.strip().lower() for column in renamed.columns]
    return renamed


def clean_expense_data(df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict[str, int]]:
    """Clean input expense data and return a cleaned DataFrame with a cleaning report."""
    cleaned = _standardize_columns(df)
    missing_columns = [column for column in REQUIRED_COLUMNS if column not in cleaned.columns]

    if missing_columns:
        raise ValueError(f"Missing required columns: {missing_columns}")

    report: Dict[str, int] = {"initial_rows": int(len(cleaned))}

    cleaned["date"] = pd.to_datetime(cleaned["date"], errors="coerce")
    invalid_dates = int(cleaned["date"].isna().sum())
    report["invalid_dates_removed"] = invalid_dates
    cleaned = cleaned.dropna(subset=["date"])

    cleaned["category"] = cleaned["category"].fillna("Unknown").astype(str).str.strip().str.title()
    cleaned["payment_method"] = (
        cleaned["payment_method"].fillna("Unknown").astype(str).str.strip().str.title()
    )
    cleaned["merchant"] = cleaned["merchant"].fillna("Unspecified").astype(str).str.strip()

    cleaned["amount"] = pd.to_numeric(cleaned["amount"], errors="coerce")
    invalid_amount_mask = cleaned["amount"].isna() | (cleaned["amount"] <= 0)
    report["invalid_amount_rows_removed"] = int(invalid_amount_mask.sum())
    cleaned = cleaned.loc[~invalid_amount_mask].copy()

    cleaned["capped_amount"] = cleaned.groupby("category")["amount"].transform(
        lambda series: series.clip(upper=series.quantile(0.99))
    )
    report["outliers_capped"] = int((cleaned["capped_amount"] < cleaned["amount"]).sum())
    cleaned["amount"] = cleaned["capped_amount"].round(2)
    cleaned = cleaned.drop(columns=["capped_amount"])

    before_dedup = len(cleaned)
    cleaned = cleaned.drop_duplicates(subset=["date", "category", "amount", "payment_method", "merchant"])
    report["duplicates_removed"] = int(before_dedup - len(cleaned))

    cleaned["month_year"] = cleaned["date"].dt.to_period("M").astype(str)
    cleaned["day_name"] = cleaned["date"].dt.day_name()
    cleaned["weekday_index"] = cleaned["date"].dt.weekday

    cleaned = cleaned.sort_values(by="date").reset_index(drop=True)
    report["final_rows"] = int(len(cleaned))

    return cleaned, report
