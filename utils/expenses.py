"""
Expense management CRUD - PostgreSQL version.
All placeholders use %s, date functions use PostgreSQL syntax.
"""
import pandas as pd
from datetime import datetime
from utils.database import get_connection

CATEGORIES = ["Food", "Transport", "Shopping", "Entertainment",
               "Health", "Utilities", "Education", "Others"]


def add_expense(user_id, amount, category, description, date):
    conn = get_connection()
    c = conn.cursor()
    c.execute("""
        INSERT INTO expenses (user_id, amount, category, description, date)
        VALUES (%s, %s, %s, %s, %s)
        RETURNING id
    """, (user_id, amount, category, description, date))
    expense_id = c.fetchone()["id"]
    conn.commit()
    conn.close()
    check_budget_alert(user_id, category)
    return expense_id


def get_expenses(user_id, start_date=None, end_date=None, category=None):
    conn = get_connection()
    c = conn.cursor()
    query  = "SELECT * FROM expenses WHERE user_id = %s"
    params = [user_id]
    if start_date:
        query += " AND date >= %s"
        params.append(start_date)
    if end_date:
        query += " AND date <= %s"
        params.append(end_date)
    if category:
        query += " AND category = %s"
        params.append(category)
    query += " ORDER BY date DESC"
    c.execute(query, params)
    rows = c.fetchall()
    conn.close()
    return [dict(r) for r in rows]


def delete_expense(expense_id, user_id):
    conn = get_connection()
    c = conn.cursor()
    c.execute("DELETE FROM expenses WHERE id = %s AND user_id = %s",
              (expense_id, user_id))
    conn.commit()
    conn.close()


def get_monthly_summary(user_id, year, month):
    conn = get_connection()
    c = conn.cursor()
    c.execute("""
        SELECT category, SUM(amount) AS total, COUNT(*) AS count
        FROM expenses
        WHERE user_id = %s
          AND EXTRACT(YEAR  FROM date) = %s
          AND EXTRACT(MONTH FROM date) = %s
        GROUP BY category
    """, (user_id, year, month))
    rows = c.fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_total_monthly(user_id, year, month):
    conn = get_connection()
    c = conn.cursor()
    c.execute("""
        SELECT COALESCE(SUM(amount), 0) AS total
        FROM expenses
        WHERE user_id = %s
          AND EXTRACT(YEAR  FROM date) = %s
          AND EXTRACT(MONTH FROM date) = %s
    """, (user_id, year, month))
    row = c.fetchone()
    conn.close()
    return float(row["total"]) if row else 0.0


def get_expenses_dataframe(user_id):
    expenses = get_expenses(user_id)
    if not expenses:
        return pd.DataFrame(columns=["id","user_id","amount",
                                     "category","description","date"])
    df = pd.DataFrame(expenses)
    df["date"]       = pd.to_datetime(df["date"])
    df["year"]       = df["date"].dt.year
    df["month"]      = df["date"].dt.month
    df["month_name"] = df["date"].dt.strftime("%b %Y")
    return df


def get_recent_months_data(user_id, num_months=6):
    conn = get_connection()
    c = conn.cursor()
    c.execute("""
        SELECT
            EXTRACT(YEAR  FROM date)::int AS year,
            EXTRACT(MONTH FROM date)::int AS month,
            SUM(amount) AS total,
            category
        FROM expenses
        WHERE user_id = %s
        GROUP BY year, month, category
        ORDER BY year DESC, month DESC
        LIMIT %s
    """, (user_id, num_months * len(CATEGORIES)))
    rows = c.fetchall()
    conn.close()
    return [dict(r) for r in rows]


def set_category_budget(user_id, category, limit, month, year):
    conn = get_connection()
    c = conn.cursor()
    c.execute("""
        INSERT INTO budgets (user_id, category, monthly_limit, month, year)
        VALUES (%s, %s, %s, %s, %s)
        ON CONFLICT (user_id, category, month, year)
        DO UPDATE SET monthly_limit = EXCLUDED.monthly_limit
    """, (user_id, category, limit, month, year))
    conn.commit()
    conn.close()


def get_category_budgets(user_id, month, year):
    conn = get_connection()
    c = conn.cursor()
    c.execute("""
        SELECT * FROM budgets
        WHERE user_id = %s AND month = %s AND year = %s
    """, (user_id, month, year))
    rows = c.fetchall()
    conn.close()
    return {r["category"]: r["monthly_limit"] for r in rows}


def check_budget_alert(user_id, category):
    now  = datetime.now()
    conn = get_connection()
    c    = conn.cursor()

    c.execute("""
        SELECT monthly_limit FROM budgets
        WHERE user_id = %s AND category = %s
          AND month = %s AND year = %s
    """, (user_id, category, now.month, now.year))
    budget_row = c.fetchone()
    if not budget_row:
        conn.close()
        return

    c.execute("""
        SELECT COALESCE(SUM(amount), 0) AS total
        FROM expenses
        WHERE user_id = %s AND category = %s
          AND EXTRACT(YEAR  FROM date) = %s
          AND EXTRACT(MONTH FROM date) = %s
    """, (user_id, category, now.year, now.month))
    spent = float(c.fetchone()["total"])
    limit = float(budget_row["monthly_limit"])
    pct   = (spent / limit * 100) if limit > 0 else 0

    if pct >= 100:
        msg = (f"🚨 OVERSPENT in {category}! "
               f"Spent ₹{spent:,.0f} vs budget ₹{limit:,.0f} ({pct:.0f}%)")
        c.execute("""
            INSERT INTO notifications (user_id, message, type)
            VALUES (%s, %s, %s)
        """, (user_id, msg, "danger"))
        conn.commit()
    elif pct >= 80:
        msg = (f"⚠️ {category} budget at {pct:.0f}%! "
               f"Spent ₹{spent:,.0f} of ₹{limit:,.0f}")
        c.execute("""
            INSERT INTO notifications (user_id, message, type)
            VALUES (%s, %s, %s)
        """, (user_id, msg, "warning"))
        conn.commit()
    conn.close()


def get_notifications(user_id, unread_only=False):
    conn = get_connection()
    c    = conn.cursor()
    if unread_only:
        c.execute("""
            SELECT * FROM notifications
            WHERE user_id = %s AND is_read = FALSE
            ORDER BY created_at DESC
        """, (user_id,))
    else:
        c.execute("""
            SELECT * FROM notifications
            WHERE user_id = %s
            ORDER BY created_at DESC
            LIMIT 20
        """, (user_id,))
    rows = c.fetchall()
    conn.close()
    return [dict(r) for r in rows]


def mark_notifications_read(user_id):
    conn = get_connection()
    c    = conn.cursor()
    c.execute("""
        UPDATE notifications SET is_read = TRUE WHERE user_id = %s
    """, (user_id,))
    conn.commit()
    conn.close()
