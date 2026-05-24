"""
Train and save Linear Regression model for expense prediction.
"""
import pandas as pd
import numpy as np
from sklearn.linear_model import LinearRegression, Ridge
from sklearn.preprocessing import StandardScaler, PolynomialFeatures
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.metrics import mean_absolute_error, r2_score, mean_squared_error
from sklearn.pipeline import Pipeline
import pickle
import json
import os

CATEGORIES = ["Food", "Transport", "Shopping", "Entertainment", "Health", "Utilities", "Education", "Others"]

def train_expense_model():
    print("Loading dataset...")
    monthly_df = pd.read_csv("/home/claude/expense_tracker/data/monthly_aggregates.csv")
    print(f"Dataset shape: {monthly_df.shape}")

    feature_cols = ["prev_month_expense", "prev_2month_expense", "rolling_avg_3m",
                    "monthly_budget", "income", "month", "num_transactions"]

    for cat in CATEGORIES:
        if cat in monthly_df.columns:
            feature_cols.append(cat)

    feature_cols = [c for c in feature_cols if c in monthly_df.columns]
    monthly_df_clean = monthly_df[feature_cols + ["total_expense", "savings"]].dropna()

    X = monthly_df_clean[feature_cols]
    y_expense = monthly_df_clean["total_expense"]
    y_savings = monthly_df_clean["savings"]

    X_train, X_test, y_exp_train, y_exp_test, y_sav_train, y_sav_test = train_test_split(
        X, y_expense, y_savings, test_size=0.2, random_state=42
    )

    # Expense prediction pipeline
    expense_pipeline = Pipeline([
        ("scaler", StandardScaler()),
        ("poly", PolynomialFeatures(degree=2, interaction_only=True, include_bias=False)),
        ("model", Ridge(alpha=10.0))
    ])
    expense_pipeline.fit(X_train, y_exp_train)

    # Savings prediction pipeline
    savings_pipeline = Pipeline([
        ("scaler", StandardScaler()),
        ("model", LinearRegression())
    ])
    savings_pipeline.fit(X_train, y_sav_train)

    # Evaluate
    exp_pred = expense_pipeline.predict(X_test)
    sav_pred = savings_pipeline.predict(X_test)

    exp_mae = mean_absolute_error(y_exp_test, exp_pred)
    exp_r2  = r2_score(y_exp_test, exp_pred)
    exp_rmse = np.sqrt(mean_squared_error(y_exp_test, exp_pred))

    sav_mae = mean_absolute_error(y_sav_test, sav_pred)
    sav_r2  = r2_score(y_sav_test, sav_pred)

    print(f"\n=== Expense Model Metrics ===")
    print(f"MAE:  ₹{exp_mae:,.2f}")
    print(f"RMSE: ₹{exp_rmse:,.2f}")
    print(f"R²:   {exp_r2:.4f}")
    print(f"\n=== Savings Model Metrics ===")
    print(f"MAE:  ₹{sav_mae:,.2f}")
    print(f"R²:   {sav_r2:.4f}")

    # Category-level models
    category_models = {}
    for cat in CATEGORIES:
        if cat not in monthly_df.columns:
            continue
        cat_df = monthly_df[["prev_month_expense", "prev_2month_expense", "rolling_avg_3m",
                              "month", "monthly_budget", cat]].dropna()
        if len(cat_df) < 50:
            continue
        Xc = cat_df.drop(columns=[cat])
        yc = cat_df[cat]
        Xc_train, Xc_test, yc_train, yc_test = train_test_split(Xc, yc, test_size=0.2, random_state=42)
        cat_pipe = Pipeline([
            ("scaler", StandardScaler()),
            ("model", Ridge(alpha=5.0))
        ])
        cat_pipe.fit(Xc_train, yc_train)
        cat_pred = cat_pipe.predict(Xc_test)
        cat_r2 = r2_score(yc_test, cat_pred)
        print(f"  {cat} model R²: {cat_r2:.4f}")
        category_models[cat] = cat_pipe

    os.makedirs("/home/claude/expense_tracker/models", exist_ok=True)

    with open("/home/claude/expense_tracker/models/expense_model.pkl", "wb") as f:
        pickle.dump(expense_pipeline, f)

    with open("/home/claude/expense_tracker/models/savings_model.pkl", "wb") as f:
        pickle.dump(savings_pipeline, f)

    with open("/home/claude/expense_tracker/models/category_models.pkl", "wb") as f:
        pickle.dump(category_models, f)

    metadata = {
        "feature_cols": feature_cols,
        "categories": CATEGORIES,
        "expense_metrics": {"mae": exp_mae, "rmse": exp_rmse, "r2": exp_r2},
        "savings_metrics": {"mae": sav_mae, "r2": sav_r2},
        "training_samples": len(X_train),
        "test_samples": len(X_test)
    }
    with open("/home/claude/expense_tracker/models/model_metadata.json", "w") as f:
        json.dump(metadata, f, indent=2)

    print("\nModels saved successfully!")
    return expense_pipeline, savings_pipeline, category_models, feature_cols

if __name__ == "__main__":
    train_expense_model()
