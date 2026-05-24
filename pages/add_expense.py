"""
Add Expense Page
"""
import streamlit as st
from datetime import datetime, date
from utils.expenses import add_expense, get_expenses, delete_expense, CATEGORIES
from utils.notifications import get_synced_time

def render_add_expense():
    st.markdown('<h1 style="font-size:28px;font-weight:800;color:#e8eaed;margin-bottom:24px">➕ Add Expense</h1>', unsafe_allow_html=True)

    user = st.session_state.user
    uid = user["id"]

    # Time sync info
    time_info = get_synced_time()
    server_label = f"🕐 Synced via SNTP ({time_info['server']}) — {time_info['time'].strftime('%H:%M:%S')}"
    if not time_info["success"]:
        server_label = "🕐 Using local time (SNTP unavailable)"
    st.caption(server_label)

    col_form, col_recent = st.columns([1, 1.2])

    with col_form:
        st.markdown('<div class="section-header">New Transaction</div>', unsafe_allow_html=True)

        with st.form("add_expense_form", clear_on_submit=True):
            amount = st.number_input("Amount (₹)", min_value=0.01, step=10.0, format="%.2f")
            category = st.selectbox("Category", CATEGORIES)
            description = st.text_input("Description", placeholder="e.g. Grocery shopping at D-Mart")
            expense_date = st.date_input("Date", value=date.today(), max_value=date.today())

            submitted = st.form_submit_button("💾 Add Expense", use_container_width=True)

            if submitted:
                if amount <= 0:
                    st.error("Amount must be greater than 0.")
                else:
                    eid = add_expense(uid, amount, category, description or f"{category} expense",
                                     expense_date.strftime("%Y-%m-%d"))
                    st.success(f"✅ ₹{amount:,.2f} added to {category}!")
                    st.balloons()

        # Quick add presets
        st.markdown('<div style="margin-top:24px"><div class="section-header">⚡ Quick Add</div>', unsafe_allow_html=True)
        presets = [
            ("☕ Coffee", 80, "Food", "Morning coffee"),
            ("🚌 Bus", 30, "Transport", "Bus fare"),
            ("🍔 Lunch", 150, "Food", "Lunch"),
            ("⛽ Fuel", 500, "Transport", "Fuel"),
            ("🛒 Groceries", 800, "Food", "Grocery shopping"),
            ("💊 Medicine", 200, "Health", "Medicine"),
        ]
        cols = st.columns(3)
        for i, (label, amt, cat, desc) in enumerate(presets):
            with cols[i % 3]:
                if st.button(f"{label}\n₹{amt}", key=f"preset_{i}", use_container_width=True):
                    add_expense(uid, amt, cat, desc, date.today().strftime("%Y-%m-%d"))
                    st.success(f"Added {label}!")
                    st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)

    with col_recent:
        st.markdown('<div class="section-header">🧾 Recent Expenses</div>', unsafe_allow_html=True)

        # Filters
        filter_col1, filter_col2 = st.columns(2)
        with filter_col1:
            filter_cat = st.selectbox("Filter by Category", ["All"] + CATEGORIES, key="filter_cat")
        with filter_col2:
            filter_limit = st.selectbox("Show", [10, 25, 50], key="filter_limit")

        cat_filter = None if filter_cat == "All" else filter_cat
        expenses = get_expenses(uid, category=cat_filter)[:filter_limit]

        if expenses:
            for exp in expenses:
                cat_emoji = {
                    "Food": "🍔", "Transport": "🚗", "Shopping": "🛍️",
                    "Entertainment": "🎬", "Health": "💊", "Utilities": "💡",
                    "Education": "📚", "Others": "📦"
                }.get(exp["category"], "📦")

                col_info, col_del = st.columns([5, 1])
                with col_info:
                    st.markdown(f"""
                    <div style="background:#1e2130;border-radius:10px;padding:12px 16px;margin-bottom:8px;border-left:3px solid #6366f1">
                        <div style="display:flex;justify-content:space-between;align-items:center">
                            <div>
                                <span style="font-size:16px">{cat_emoji}</span>
                                <span style="font-weight:600;color:#e8eaed;margin-left:8px">{exp['description']}</span>
                            </div>
                            <div style="font-family:monospace;font-weight:700;color:#6366f1">₹{exp['amount']:,.2f}</div>
                        </div>
                        <div style="font-size:12px;color:#6b7280;margin-top:4px">
                            {exp['category']} · {exp['date']}
                        </div>
                    </div>
                    """, unsafe_allow_html=True)
                with col_del:
                    st.markdown("<div style='padding-top:6px'>", unsafe_allow_html=True)
                    if st.button("🗑️", key=f"del_{exp['id']}", help="Delete"):
                        delete_expense(exp["id"], uid)
                        st.rerun()
                    st.markdown("</div>", unsafe_allow_html=True)
        else:
            st.info("No expenses found. Start adding!")
