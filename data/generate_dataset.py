"""
Generate synthetic expense dataset for ML model training.
"""
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import random

random.seed(42)
np.random.seed(42)

CATEGORIES = ["Food", "Transport", "Shopping", "Entertainment", "Health", "Utilities", "Education", "Others"]

CATEGORY_PROFILES = {
    "Food":          {"base": 8000,  "std": 1500, "trend": 200},
    "Transport":     {"base": 3000,  "std": 800,  "trend": 50},
    "Shopping":      {"base": 5000,  "std": 2000, "trend": 300},
    "Entertainment": {"base": 2000,  "std": 600,  "trend": 100},
    "Health":        {"base": 1500,  "std": 700,  "trend": 30},
    "Utilities":     {"base": 2500,  "std": 400,  "trend": 80},
    "Education":     {"base": 3000,  "std": 1000, "trend": 150},
    "Others":        {"base": 1000,  "std": 500,  "trend": 20},
}

def generate_user_expense_history(user_id, num_months=24):
    records = []
    start_date = datetime.now() - timedelta(days=num_months * 30)

    income_base = random.randint(30000, 80000)
    budget_ratio = random.uniform(0.5, 0.85)
    monthly_budget = income_base * budget_ratio

    for month_offset in range(num_months):
        current_date = start_date + timedelta(days=month_offset * 30)
        year = current_date.year
        month = current_date.month

        season_factor = 1 + 0.1 * np.sin(2 * np.pi * month / 12)

        for category, profile in CATEGORY_PROFILES.items():
            trend_factor = 1 + (profile["trend"] / profile["base"]) * month_offset / num_months
            noise = np.random.normal(0, profile["std"])
            amount = max(0, profile["base"] * trend_factor * season_factor + noise)
            amount = round(amount, 2)

            num_transactions = random.randint(3, 15)
            tx_amounts = np.random.dirichlet(np.ones(num_transactions)) * amount
            for tx_idx, tx_amount in enumerate(tx_amounts):
                day = random.randint(1, 28)
                tx_date = datetime(year, month, day)
                records.append({
                    "user_id": user_id,
                    "date": tx_date.strftime("%Y-%m-%d"),
                    "year": year,
                    "month": month,
                    "category": category,
                    "amount": round(tx_amount, 2),
                    "monthly_budget": round(monthly_budget, 2),
                    "income": income_base,
                    "description": f"{category} expense #{tx_idx+1}"
                })

    return records


def generate_monthly_aggregates(transactions_df):
    monthly = transactions_df.groupby(["user_id", "year", "month"]).agg(
        total_expense=("amount", "sum"),
        monthly_budget=("monthly_budget", "first"),
        income=("income", "first"),
        num_transactions=("amount", "count")
    ).reset_index()

    monthly["savings"] = monthly["income"] - monthly["total_expense"]
    monthly["budget_utilization"] = (monthly["total_expense"] / monthly["monthly_budget"] * 100).round(2)
    monthly["month_index"] = (monthly["year"] - monthly["year"].min()) * 12 + monthly["month"]

    cat_monthly = transactions_df.groupby(["user_id", "year", "month", "category"])["amount"].sum().unstack(fill_value=0).reset_index()
    monthly = monthly.merge(cat_monthly, on=["user_id", "year", "month"], how="left")

    # Lag features
    monthly = monthly.sort_values(["user_id", "year", "month"])
    monthly["prev_month_expense"] = monthly.groupby("user_id")["total_expense"].shift(1)
    monthly["prev_2month_expense"] = monthly.groupby("user_id")["total_expense"].shift(2)
    monthly["rolling_avg_3m"] = monthly.groupby("user_id")["total_expense"].transform(lambda x: x.rolling(3, min_periods=1).mean())
    monthly = monthly.dropna(subset=["prev_month_expense"])

    return monthly


print("Generating synthetic expense dataset...")
all_transactions = []
num_users = 100

for uid in range(1, num_users + 1):
    user_records = generate_user_expense_history(user_id=uid, num_months=24)
    all_transactions.extend(user_records)

transactions_df = pd.DataFrame(all_transactions)
transactions_df.to_csv("/home/claude/expense_tracker/data/transactions.csv", index=False)
print(f"Transactions dataset: {len(transactions_df)} records")

monthly_df = generate_monthly_aggregates(transactions_df)
monthly_df.to_csv("/home/claude/expense_tracker/data/monthly_aggregates.csv", index=False)
print(f"Monthly aggregates dataset: {len(monthly_df)} records")
print("Dataset generation complete!")
