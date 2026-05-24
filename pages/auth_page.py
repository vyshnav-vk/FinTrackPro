import streamlit as st
from utils.auth import login_user, register_user, google_login_or_register


def render_auth():
    col1, col2, col3 = st.columns([1, 1.2, 1])
    with col2:
        st.markdown('<div class="auth-logo">💳</div>', unsafe_allow_html=True)
        st.markdown('<div class="auth-title">FinTrack Pro</div>', unsafe_allow_html=True)
        st.markdown('<div class="auth-subtitle">Intelligent Financial Management</div>', unsafe_allow_html=True)

        tab1, tab2 = st.tabs(["🔐 Sign In", "📝 Register"])

        with tab1:
            # Unique key for sign-in tab
            _render_google_section(key="google_signin")

            with st.form("login_form"):
                username  = st.text_input("Username", placeholder="Enter username")
                password  = st.text_input("Password", type="password", placeholder="Enter password")
                submitted = st.form_submit_button("Sign In", use_container_width=True)
                if submitted:
                    if not username or not password:
                        st.error("Please fill in all fields.")
                    else:
                        result = login_user(username, password)
                        if result["success"]:
                            _set_session(result)
                            st.rerun()
                        else:
                            st.error(result["message"])

            st.markdown("""
            <div style="text-align:center;margin-top:16px;padding:12px;
                        background:#1a1f2e;border-radius:8px;">
                <div style="font-size:12px;color:#6b7280;margin-bottom:4px;">Demo Account</div>
                <div style="font-family:monospace;color:#8892a4">
                    Username: <strong style="color:#6366f1">demo</strong> |
                    Password: <strong style="color:#6366f1">demo123</strong>
                </div>
            </div>
            """, unsafe_allow_html=True)

        with tab2:
            # Unique key for register tab
            _render_google_section(key="google_register")

            with st.form("register_form"):
                col_a, col_b = st.columns(2)
                with col_a:
                    full_name  = st.text_input("Full Name", placeholder="John Doe")
                    username_r = st.text_input("Username",  placeholder="johndoe")
                with col_b:
                    email      = st.text_input("Email",    placeholder="john@email.com")
                    password_r = st.text_input("Password", type="password", placeholder="Min 6 chars")

                col_c, col_d = st.columns(2)
                with col_c:
                    income = st.number_input("Monthly Income (₹)", min_value=0.0,
                                             value=50000.0, step=1000.0)
                with col_d:
                    budget = st.number_input("Monthly Budget (₹)", min_value=0.0,
                                             value=35000.0, step=1000.0)

                reg_submitted = st.form_submit_button("Create Account", use_container_width=True)
                if reg_submitted:
                    if not all([full_name, username_r, email, password_r]):
                        st.error("Please fill in all fields.")
                    elif len(password_r) < 6:
                        st.error("Password must be at least 6 characters.")
                    elif budget > income:
                        st.warning("Budget exceeds income. Please review.")
                    else:
                        result = register_user(username_r, email, password_r,
                                               full_name, income, budget)
                        if result["success"]:
                            st.success("Account created! Please sign in.")
                        else:
                            st.error(result["message"])

    _seed_demo_account()


def _render_google_section(key: str):
    import os
    if not os.getenv("GOOGLE_CLIENT_ID"):
        return
    from utils.google_auth import render_google_button
    user_info = render_google_button(key=key)
    if user_info:
        result = google_login_or_register(user_info)
        if result["success"]:
            _set_session(result)
            st.rerun()
        else:
            st.error(result["message"])
    st.markdown("""
    <div style="display:flex;align-items:center;gap:10px;margin:12px 0;">
        <div style="flex:1;height:1px;background:#2a2d3e;"></div>
        <span style="color:#6b7280;font-size:12px;">or</span>
        <div style="flex:1;height:1px;background:#2a2d3e;"></div>
    </div>
    """, unsafe_allow_html=True)


def _set_session(result: dict):
    st.session_state.authenticated = True
    st.session_state.user          = result["user"]
    st.session_state.token         = result["token"]


def _seed_demo_account():
    from utils.database import get_connection
    from utils.auth import register_user
    from utils.expenses import add_expense
    from datetime import datetime, timedelta
    import random

    conn = get_connection()
    c    = conn.cursor()
    c.execute("SELECT id FROM users WHERE username='demo'")
    exists = c.fetchone()
    conn.close()
    if exists:
        return

    register_user("demo", "demo@fintrack.pro", "demo123",
                  "Alex Johnson", 65000, 45000)

    conn = get_connection()
    c    = conn.cursor()
    c.execute("SELECT id FROM users WHERE username='demo'")
    user = c.fetchone()
    conn.close()
    if not user:
        return

    uid         = user["id"]
    categories  = ["Food","Transport","Shopping","Entertainment",
                   "Health","Utilities","Education","Others"]
    cat_weights = [0.28, 0.12, 0.20, 0.10, 0.08, 0.10, 0.08, 0.04]
    descs = {
        "Food":          ["Grocery shopping","Restaurant dinner","Breakfast café","Food delivery"],
        "Transport":     ["Fuel","Auto-rickshaw","Bus pass","Cab ride"],
        "Shopping":      ["Clothing","Electronics","Online order","Books"],
        "Entertainment": ["Movie tickets","Streaming subscription","Concert","Gaming"],
        "Health":        ["Pharmacy","Doctor visit","Gym membership","Vitamins"],
        "Utilities":     ["Electricity bill","Internet bill","Mobile recharge","Water bill"],
        "Education":     ["Online course","Books","Workshop","Tuition"],
        "Others":        ["Gifts","Miscellaneous","Charity","Subscriptions"],
    }
    now = datetime.now()
    for days_back in range(180):
        date = now - timedelta(days=days_back)
        if random.random() < 0.7:
            cat    = random.choices(categories, weights=cat_weights)[0]
            amount = round(random.uniform(100, 3000), 2)
            desc   = random.choice(descs[cat])
            add_expense(uid, amount, cat, desc, date.strftime("%Y-%m-%d"))
