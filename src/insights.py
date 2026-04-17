from __future__ import annotations

from pathlib import Path
from typing import Dict, List

import pandas as pd


def generate_insights(
    kpis: Dict[str, float],
    category_df: pd.DataFrame,
    monthly_df: pd.DataFrame,
    overspending_df: pd.DataFrame,
) -> List[str]:
    insights: List[str] = []

    avg_monthly = monthly_df["total_spend"].mean()
    highest_month = monthly_df.loc[monthly_df["total_spend"].idxmax()]
    lowest_month = monthly_df.loc[monthly_df["total_spend"].idxmin()]
    top_category = category_df.iloc[0]

    insights.append(
        f"Total spend is {kpis['total_spend']:.2f} across {kpis['transactions']} transactions, "
        f"with an average transaction of {kpis['avg_transaction']:.2f}."
    )
    insights.append(
        f"Top category is {top_category['category']} contributing {top_category['share_pct']:.2f}% "
        f"of total spend."
    )
    insights.append(
        f"Highest spending month: {highest_month['month_year']} ({highest_month['total_spend']:.2f}); "
        f"lowest spending month: {lowest_month['month_year']} ({lowest_month['total_spend']:.2f})."
    )
    insights.append(f"Average monthly spend is {avg_monthly:.2f}.")

    flagged = overspending_df.loc[overspending_df["overspending"]]
    if flagged.empty:
        insights.append(
            "No overspending month detected using the configured threshold against trailing 3-month average."
        )
    else:
        for _, row in flagged.iterrows():
            insights.append(
                f"Overspending detected in {row['month_year']}: "
                f"{row['overspend_pct']:.2f}% above trailing average."
            )

    return insights


def save_insights(insights: List[str], output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as file:
        file.write("Expense Tracker Insights\n")
        file.write("=" * 80 + "\n")
        for index, insight in enumerate(insights, start=1):
            file.write(f"{index}. {insight}\n")
