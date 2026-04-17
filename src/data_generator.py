from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Dict, List

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class CategoryProfile:
    name: str
    min_amount: float
    max_amount: float
    weight: float


CATEGORY_PROFILES = [
    CategoryProfile("Rent", 700, 2200, 0.08),
    CategoryProfile("Groceries", 15, 220, 0.18),
    CategoryProfile("Food", 5, 90, 0.16),
    CategoryProfile("Travel", 20, 350, 0.11),
    CategoryProfile("Utilities", 30, 280, 0.1),
    CategoryProfile("Shopping", 20, 450, 0.12),
    CategoryProfile("Entertainment", 15, 250, 0.08),
    CategoryProfile("Healthcare", 20, 600, 0.06),
    CategoryProfile("Education", 50, 700, 0.05),
    CategoryProfile("Others", 5, 120, 0.06),
]

PAYMENT_METHODS = ["UPI", "Card", "Cash", "NetBanking", "Wallet"]
PAYMENT_WEIGHTS = [0.42, 0.27, 0.13, 0.08, 0.10]

MERCHANTS_BY_CATEGORY: Dict[str, List[str]] = {
    "Rent": ["Landlord Transfer", "Housing Society", "Property Manager"],
    "Groceries": ["BigBasket", "DMart", "Local Mart", "Reliance Fresh"],
    "Food": ["Swiggy", "Zomato", "Cafe Coffee", "Office Canteen"],
    "Travel": ["Uber", "Ola", "IRCTC", "Fuel Station"],
    "Utilities": ["Electricity Board", "Water Supply", "Broadband Provider"],
    "Shopping": ["Amazon", "Flipkart", "Myntra", "Local Store"],
    "Entertainment": ["Netflix", "BookMyShow", "Spotify", "Gaming Store"],
    "Healthcare": ["Apollo Pharmacy", "Clinic", "Diagnostic Lab"],
    "Education": ["Coursera", "Udemy", "Book Store", "Training Center"],
    "Others": ["Gift Shop", "Donation", "Petty Cash", "Misc Vendor"],
}


def _generate_amounts(categories: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    profile_lookup = {profile.name: profile for profile in CATEGORY_PROFILES}
    amounts = np.zeros(shape=categories.size, dtype=float)

    for category in np.unique(categories):
        profile = profile_lookup[category]
        mask = categories == category
        mode = profile.min_amount + (profile.max_amount - profile.min_amount) * 0.55
        amounts[mask] = rng.triangular(
            left=profile.min_amount,
            mode=mode,
            right=profile.max_amount,
            size=mask.sum(),
        )

    return np.round(amounts, 2)


def generate_synthetic_expenses(
    num_records: int = 1200,
    months: int = 12,
    seed: int = 42,
) -> pd.DataFrame:
    """Generate realistic synthetic expense data with mild anomalies for cleaning practice."""
    if num_records <= 0:
        raise ValueError("num_records must be greater than 0")
    if months <= 0:
        raise ValueError("months must be greater than 0")

    rng = np.random.default_rng(seed)

    category_names = np.array([profile.name for profile in CATEGORY_PROFILES])
    category_weights = np.array([profile.weight for profile in CATEGORY_PROFILES], dtype=float)
    category_weights = category_weights / category_weights.sum()

    chosen_categories = rng.choice(category_names, size=num_records, p=category_weights)
    payment_methods = rng.choice(PAYMENT_METHODS, size=num_records, p=PAYMENT_WEIGHTS)

    end_date = datetime.today().date()
    start_date = end_date - timedelta(days=max(30, int(months * 30.5)))
    total_days = (end_date - start_date).days
    random_days = rng.integers(0, total_days + 1, size=num_records)
    dates = [start_date + timedelta(days=int(day)) for day in random_days]

    merchants = [rng.choice(MERCHANTS_BY_CATEGORY[category]) for category in chosen_categories]
    amounts = _generate_amounts(chosen_categories, rng)

    data = pd.DataFrame(
        {
            "expense_id": [f"EXP-{index:06d}" for index in range(1, num_records + 1)],
            "date": pd.to_datetime(dates),
            "category": chosen_categories,
            "amount": amounts,
            "payment_method": payment_methods,
            "merchant": merchants,
        }
    )

    # Add small imperfections so cleaning logic has practical value.
    missing_category_count = max(1, int(0.01 * num_records))
    missing_payment_count = max(1, int(0.01 * num_records))
    invalid_amount_count = max(1, int(0.005 * num_records))

    missing_category_idx = rng.choice(data.index, size=missing_category_count, replace=False)
    missing_payment_idx = rng.choice(data.index, size=missing_payment_count, replace=False)
    invalid_amount_idx = rng.choice(data.index, size=invalid_amount_count, replace=False)

    data.loc[missing_category_idx, "category"] = None
    data.loc[missing_payment_idx, "payment_method"] = None
    data.loc[invalid_amount_idx, "amount"] = -np.abs(data.loc[invalid_amount_idx, "amount"])

    duplicate_count = max(1, int(0.02 * num_records))
    duplicate_rows = data.sample(n=duplicate_count, random_state=seed)
    data = pd.concat([data, duplicate_rows], ignore_index=True)

    data = data.sample(frac=1, random_state=seed).reset_index(drop=True)
    return data
