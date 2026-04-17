from __future__ import annotations

import argparse
from pathlib import Path
from typing import Optional

import pandas as pd

from src.analysis import (
    build_kpis,
    category_analysis,
    detect_overspending,
    merchant_analysis,
    monthly_analysis,
    payment_method_analysis,
    weekday_analysis,
)
from src.data_generator import generate_synthetic_expenses
from src.data_processor import clean_expense_data
from src.insights import generate_insights, save_insights
from src.visualization import save_all_charts


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Expense Tracker Data Science Pipeline")
    parser.add_argument(
        "--input-csv",
        type=str,
        default=None,
        help="Optional path to input CSV. If omitted, synthetic data is generated.",
    )
    parser.add_argument(
        "--records",
        type=int,
        default=1200,
        help="Number of synthetic records to create when no input CSV is provided.",
    )
    parser.add_argument(
        "--months",
        type=int,
        default=12,
        help="Number of months over which synthetic data will be generated.",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Random seed for synthetic data generation.",
    )
    parser.add_argument(
        "--overspend-threshold",
        type=float,
        default=1.2,
        help="Threshold multiplier for overspending detection against trailing 3-month average.",
    )
    return parser.parse_args()


def load_or_generate_data(
    input_csv: Optional[str], records: int, months: int, seed: int
) -> tuple[pd.DataFrame, str]:
    if input_csv:
        dataset = pd.read_csv(input_csv)
        source = f"Loaded dataset from {input_csv}"
    else:
        dataset = generate_synthetic_expenses(num_records=records, months=months, seed=seed)
        source = f"Generated synthetic dataset with {len(dataset)} rows"

    return dataset, source


def run_pipeline(args: argparse.Namespace) -> None:
    project_root = Path(__file__).resolve().parent
    data_dir = project_root / "data"
    charts_dir = project_root / "outputs" / "charts"
    reports_dir = project_root / "outputs" / "reports"

    for folder in [data_dir, charts_dir, reports_dir]:
        folder.mkdir(parents=True, exist_ok=True)

    raw_df, source_message = load_or_generate_data(
        input_csv=args.input_csv,
        records=args.records,
        months=args.months,
        seed=args.seed,
    )

    raw_data_path = data_dir / "expenses_raw.csv"
    raw_df.to_csv(raw_data_path, index=False)

    cleaned_df, cleaning_report = clean_expense_data(raw_df)
    cleaned_data_path = data_dir / "expenses_cleaned.csv"
    cleaned_df.to_csv(cleaned_data_path, index=False)

    kpis = build_kpis(cleaned_df)
    category_df = category_analysis(cleaned_df)
    monthly_df = monthly_analysis(cleaned_df)
    payment_df = payment_method_analysis(cleaned_df)
    merchant_df = merchant_analysis(cleaned_df, top_n=10)
    weekday_df = weekday_analysis(cleaned_df)
    overspending_df = detect_overspending(monthly_df, threshold=args.overspend_threshold)

    pd.DataFrame([cleaning_report]).to_csv(reports_dir / "cleaning_report.csv", index=False)
    pd.DataFrame([kpis]).to_csv(reports_dir / "kpi_summary.csv", index=False)
    category_df.to_csv(reports_dir / "category_summary.csv", index=False)
    monthly_df.to_csv(reports_dir / "monthly_summary.csv", index=False)
    payment_df.to_csv(reports_dir / "payment_summary.csv", index=False)
    merchant_df.to_csv(reports_dir / "top_merchants.csv", index=False)
    weekday_df.to_csv(reports_dir / "weekday_summary.csv", index=False)
    overspending_df.to_csv(reports_dir / "overspending_report.csv", index=False)

    chart_paths = save_all_charts(
        cleaned_df=cleaned_df,
        category_df=category_df,
        monthly_df=monthly_df,
        payment_df=payment_df,
        output_dir=charts_dir,
    )

    insights = generate_insights(
        kpis=kpis,
        category_df=category_df,
        monthly_df=monthly_df,
        overspending_df=overspending_df,
    )
    save_insights(insights, reports_dir / "insights.txt")

    print("\nExpense Tracker App - Pipeline Complete")
    print("=" * 62)
    print(source_message)
    print(f"Raw dataset saved to: {raw_data_path}")
    print(f"Cleaned dataset saved to: {cleaned_data_path}")
    print(f"Reports saved to: {reports_dir}")
    print(f"Charts saved to: {charts_dir}")
    print("\nKey KPIs")
    print(f"Total Spend: {kpis['total_spend']:.2f}")
    print(f"Transactions: {kpis['transactions']}")
    print(f"Average Transaction: {kpis['avg_transaction']:.2f}")
    print(f"Top Category: {kpis['top_category']}")
    print("\nGenerated Charts")
    for chart_path in chart_paths:
        print(f"- {chart_path.name}")
    print("\nTop Insights")
    for index, insight in enumerate(insights[:5], start=1):
        print(f"{index}. {insight}")


def main() -> None:
    args = parse_args()
    run_pipeline(args)


if __name__ == "__main__":
    main()
