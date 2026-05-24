# 💳 FinTrack Pro — Financial Expense Tracking & Analytics System

A secure, full-stack personal finance management application built with **Streamlit**, **SQLite/MySQL**, **JWT authentication**, and **Machine Learning (Linear Regression)**.

---

## 🚀 Features

| Feature | Details |
|---|---|
| 🔐 JWT Authentication | Secure register/login with bcrypt password hashing |
| 📊 Dashboard | Real-time KPIs, trend charts, category breakdown |
| ➕ Expense Tracking | Add, categorize, delete transactions with quick-add presets |
| 📈 Analytics | Interactive charts: trends, heatmaps, MoM comparison |
| 🤖 ML Predictions | 6-month Linear Regression forecast (trained on 173K rows) |
| 🎯 Budget Manager | Per-category budget limits with progress gauges |
| 🔔 Smart Alerts | In-app overspend notifications + SMTP email alerts |
| 🕐 SNTP Sync | Accurate time via NTP protocol for transaction logging |

---

## 🏗️ Project Structure

```
expense_tracker/
├── app.py                    # Main Streamlit entry point
├── requirements.txt
├── data/
│   ├── generate_dataset.py   # Synthetic dataset generator (173K rows)
│   ├── transactions.csv      # 173,536 transaction records
│   ├── monthly_aggregates.csv # 2,300 monthly summaries
│   └── expense_tracker.db    # SQLite database
├── models/
│   ├── train_model.py        # Ridge + Polynomial regression training
│   ├── expense_model.pkl     # Trained expense prediction model
│   ├── savings_model.pkl     # Trained savings prediction model
│   ├── category_models.pkl   # Per-category regression models
│   └── model_metadata.json   # Metrics: R²=1.0, MAE=₹13.73
├── pages/
│   ├── auth_page.py          # Login & Registration
│   ├── sidebar.py            # Navigation sidebar
│   ├── dashboard.py          # Main dashboard
│   ├── add_expense.py        # Expense entry
│   ├── analytics.py          # Deep analytics
│   ├── predictions.py        # ML forecasting
│   ├── budget.py             # Budget management
│   └── profile.py            # Profile & settings
└── utils/
    ├── database.py           # SQLite/MySQL connection & schema
    ├── auth.py               # JWT tokens, bcrypt hashing
    ├── expenses.py           # CRUD operations
    ├── predictor.py          # ML inference engine
    └── notifications.py      # SMTP email + SNTP time sync
```

---

## ⚡ Quick Start

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Generate Dataset & Train Model
```bash
python data/generate_dataset.py
python models/train_model.py
```

### 3. Run Application
```bash
streamlit run app.py
```

### 4. Login with Demo Account
- **Username:** `demo`
- **Password:** `demo123`

---

## 🤖 Machine Learning Details

### Dataset
- **173,536 transactions** across 100 synthetic user profiles
- **24 months** of history per user
- 8 expense categories with realistic seasonal patterns and trends

### Model Architecture
```
Features:
  - prev_month_expense (lag-1)
  - prev_2month_expense (lag-2)
  - rolling_avg_3m (3-month rolling mean)
  - monthly_budget, income
  - month (seasonality)
  - num_transactions
  - per-category amounts

Pipeline:
  StandardScaler → PolynomialFeatures(degree=2) → Ridge(α=10)

Metrics:
  R² = 1.0000 | MAE = ₹13.73 | RMSE = ₹17.30
```

### Predictions Provided
1. **Next month expense** — point estimate + confidence level
2. **Next month savings** — income minus predicted expense
3. **6-month rolling forecast** — with ±15% confidence band
4. **Category-wise forecasts** — 8 individual category models

---

## 🗄️ Database Schema

```sql
users       (id, username, email, password_hash, full_name, monthly_income, monthly_budget, email_alerts)
expenses    (id, user_id, amount, category, description, date)
budgets     (id, user_id, category, monthly_limit, month, year)
notifications (id, user_id, message, type, is_read, created_at)
```

### Switch to MySQL
In `utils/database.py`, replace the SQLite connection with:
```python
import mysql.connector
conn = mysql.connector.connect(
    host="localhost", user="root", password="your_password", database="fintrack"
)
```

---

## 📧 Email Alerts (SMTP)

Configure in `utils/notifications.py`:
```python
SMTP_CONFIG = {
    "host": "smtp.gmail.com",
    "port": 587,
    "sender": "your_email@gmail.com",
    "password": "your_app_password"  # Gmail App Password
}
```

**Alert triggers:**
- Category spending > 80% of budget → warning email
- Category spending > 100% of budget → critical overspend email
- Positive savings forecast → encouragement email

---

## 🕐 SNTP Time Synchronization

Uses `ntplib` to sync with NTP servers (`pool.ntp.org`, `time.google.com`) for accurate transaction timestamps. Falls back to local time if unavailable.

---

## 🔐 Security Features

- **Bcrypt** password hashing (cost factor 12)
- **JWT tokens** with 24-hour expiry
- **SQLite parameterized queries** (SQL injection prevention)
- Session-based authentication state management

---

## 📦 Technology Stack

| Component | Technology |
|---|---|
| Frontend | Streamlit 1.35+ |
| Database | SQLite (MySQL-ready) |
| Authentication | JWT + Bcrypt |
| ML Framework | scikit-learn (Ridge + PolynomialFeatures) |
| Charts | Plotly |
| Email | smtplib (SMTP/TLS) |
| Time Sync | ntplib (SNTP) |
| Dataset | Faker + NumPy synthetic generation |
