from __future__ import annotations

from pathlib import Path
from typing import List

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns


def _set_style() -> None:
    sns.set_theme(style="whitegrid", context="talk")


def plot_category_spend(category_df: pd.DataFrame, output_path: Path) -> None:
    _set_style()
    fig, ax = plt.subplots(figsize=(12, 7))
    sns.barplot(
        data=category_df,
        x="category",
        y="total_spend",
        hue="category",
        dodge=False,
        legend=False,
        ax=ax,
        palette="crest",
    )

    ax.set_title("Category-wise Spending", fontsize=18, pad=14)
    ax.set_xlabel("Category")
    ax.set_ylabel("Total Spend")
    ax.tick_params(axis="x", rotation=35)

    for patch in ax.patches:
        height = patch.get_height()
        ax.annotate(
            f"{height:.0f}",
            (patch.get_x() + patch.get_width() / 2, height),
            ha="center",
            va="bottom",
            fontsize=9,
            xytext=(0, 4),
            textcoords="offset points",
        )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(output_path, dpi=300)
    plt.close(fig)


def plot_monthly_trend(monthly_df: pd.DataFrame, output_path: Path) -> None:
    _set_style()
    trend = monthly_df.sort_values("month").copy()
    trend["rolling_avg_3m"] = trend["total_spend"].rolling(window=3, min_periods=1).mean()

    fig, ax = plt.subplots(figsize=(13, 7))
    sns.lineplot(data=trend, x="month_year", y="total_spend", marker="o", linewidth=2.4, ax=ax)
    sns.lineplot(
        data=trend,
        x="month_year",
        y="rolling_avg_3m",
        marker="D",
        linewidth=2,
        linestyle="--",
        ax=ax,
        color="black",
        label="Rolling Avg (3M)",
    )

    ax.set_title("Monthly Expense Trend", fontsize=18, pad=14)
    ax.set_xlabel("Month")
    ax.set_ylabel("Total Spend")
    ax.tick_params(axis="x", rotation=35)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(output_path, dpi=300)
    plt.close(fig)


def plot_payment_method_pie(payment_df: pd.DataFrame, output_path: Path) -> None:
    _set_style()
    fig, ax = plt.subplots(figsize=(9, 9))

    wedges, texts, autotexts = ax.pie(
        payment_df["total_spend"],
        labels=payment_df["payment_method"],
        autopct="%1.1f%%",
        startangle=120,
        wedgeprops={"width": 0.45, "edgecolor": "white"},
    )
    plt.setp(autotexts, size=10)
    ax.set_title("Spend Share by Payment Method", fontsize=16, pad=18)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(output_path, dpi=300)
    plt.close(fig)


def plot_category_month_heatmap(df: pd.DataFrame, output_path: Path) -> None:
    _set_style()
    pivot = df.pivot_table(
        values="amount",
        index="category",
        columns="month_year",
        aggfunc="sum",
        fill_value=0,
    )

    ordered_columns = sorted(pivot.columns, key=lambda value: pd.to_datetime(value))
    pivot = pivot[ordered_columns]

    fig, ax = plt.subplots(figsize=(14, 8))
    sns.heatmap(pivot, cmap="YlGnBu", linewidths=0.4, ax=ax)
    ax.set_title("Category Spend Intensity by Month", fontsize=17, pad=14)
    ax.set_xlabel("Month")
    ax.set_ylabel("Category")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(output_path, dpi=300)
    plt.close(fig)


def save_all_charts(
    cleaned_df: pd.DataFrame,
    category_df: pd.DataFrame,
    monthly_df: pd.DataFrame,
    payment_df: pd.DataFrame,
    output_dir: Path,
) -> List[Path]:
    output_dir.mkdir(parents=True, exist_ok=True)

    chart_paths = [
        output_dir / "category_spend_bar.png",
        output_dir / "monthly_trend_line.png",
        output_dir / "payment_method_donut.png",
        output_dir / "category_month_heatmap.png",
    ]

    plot_category_spend(category_df, chart_paths[0])
    plot_monthly_trend(monthly_df, chart_paths[1])
    plot_payment_method_pie(payment_df, chart_paths[2])
    plot_category_month_heatmap(cleaned_df, chart_paths[3])

    return chart_paths
