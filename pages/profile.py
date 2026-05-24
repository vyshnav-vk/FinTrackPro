"""
Profile Page
"""
import streamlit as st
from datetime import datetime
from utils.auth import update_user_profile, get_user_by_id
from utils.expenses import get_expenses_dataframe, get_total_monthly
from utils.notifications import get_synced_time, send_email_alert, build_savings_email
from utils.predictor import predict_next_month, get_model_metrics

def render_profile():
    st.markdown('<h1 style="font-size:28px;font-weight:800;color:#e8eaed;margin-bottom:24px">👤 Profile & Settings</h1>', unsafe_allow_html=True)

    user = st.session_state.user
    uid = user["id"]
    now = datetime.now()

    col_profile, col_settings = st.columns([1, 1])

    with col_profile:
        st.markdown('<div class="section-header">Personal Information</div>', unsafe_allow_html=True)

        fresh_user = get_user_by_id(uid)

        with st.form("profile_form"):
            full_name = st.text_input("Full Name", value=fresh_user.get("full_name", ""))
            email = st.text_input("Email", value=fresh_user.get("email", ""))
            income = st.number_input("Monthly Income (₹)", value=float(fresh_user.get("monthly_income", 0)), step=1000.0)
            budget = st.number_input("Monthly Budget (₹)", value=float(fresh_user.get("monthly_budget", 0)), step=1000.0)

            if budget > income:
                st.warning("Budget exceeds income!")

            save = st.form_submit_button("💾 Update Profile", use_container_width=True)
            if save:
                update_user_profile(uid, full_name, email, income, budget)
                st.session_state.user.update({
                    "full_name": full_name, "email": email,
                    "monthly_income": income, "monthly_budget": budget
                })
                st.success("Profile updated!")

        # Account stats
        st.markdown('<div style="margin-top:24px"><div class="section-header">Account Statistics</div>', unsafe_allow_html=True)
        df = get_expenses_dataframe(uid)
        total_spent = df["amount"].sum() if not df.empty else 0
        num_tx = len(df)
        months_active = df["date"].dt.to_period("M").nunique() if not df.empty else 0
        avg_tx = total_spent / num_tx if num_tx > 0 else 0

        stats = [
            ("Total Spent (All Time)", f"₹{total_spent:,.0f}"),
            ("Total Transactions", str(num_tx)),
            ("Months Active", str(months_active)),
            ("Avg Transaction Size", f"₹{avg_tx:,.0f}"),
        ]
        for label, val in stats:
            st.markdown(f"""
            <div style="display:flex;justify-content:space-between;padding:10px 0;border-bottom:1px solid #1e2130">
                <span style="color:#6b7280;font-size:13px">{label}</span>
                <span style="color:#e8eaed;font-family:monospace;font-weight:600">{val}</span>
            </div>
            """, unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)

    with col_settings:
        

        notif_types = st.multiselect("Alert Types", [
            "Budget Overspend (>80%)", "Budget Exceeded (100%)",
            "Monthly Summary", "Savings Forecast"
        ], default=["Budget Overspend (>80%)", "Budget Exceeded (100%)"])

        test_email = st.text_input("Test Email Address", value=fresh_user.get("email", ""))
        if st.button("📧 Send Test Alert"):
            hist = list(df.groupby(["year","month"])["amount"].sum().values) if not df.empty else [30000]
            pred = predict_next_month(hist, budget, income)
            html = build_savings_email(
                fresh_user.get("full_name", "User"),
                pred["predicted_savings"],
                datetime(now.year, (now.month % 12) + 1, 1).strftime("%B %Y")
            )
            result = send_email_alert(test_email, "FinTrack Pro - Savings Forecast", html)
            if result["success"]:
                st.success("Test email sent!")
            else:
                st.warning(f"Email failed (check SMTP config): {result.get('error','')}")

        st.markdown("<div style='height:20px'></div>", unsafe_allow_html=True)
        st.markdown('<div class="section-header">🕐 SNTP Time Sync</div>', unsafe_allow_html=True)

        if st.button("🔄 Sync Time Now"):
            time_info = get_synced_time()
            if time_info["success"]:
                st.markdown(f"""
                <div class="alert-success">
                    ✅ Time synced via <strong>{time_info['server']}</strong><br>
                    🕐 Server time: <strong>{time_info['time'].strftime('%Y-%m-%d %H:%M:%S')}</strong><br>
                    📡 Clock offset: <strong>{time_info['offset_ms']} ms</strong>
                </div>
                """, unsafe_allow_html=True)
            else:
                st.markdown("""
                <div class="alert-warning">⚠️ SNTP sync failed. Using local system time.</div>
                """, unsafe_allow_html=True)

        metrics = get_model_metrics()

        st.markdown("### 🤖 ML Model Info")
        st.caption("Linear Regression (Ridge + Polynomial Features)")

        col1, col2, col3 = st.columns(3)

        with col1:
            st.metric(
                "MAE",
                f"₹{float(metrics['mae']):,.2f}"
            )

        with col2:
            st.metric(
                "RMSE",
                f"₹{float(metrics['rmse']):,.2f}"
            )

        with col3:
            st.metric(
                "R² Score",
                f"{float(metrics['r2']):.6f}"
            )

        st.caption(
            "Trained on 173,536 transactions • "
            "100 synthetic user profiles • "
            "24-month window"
        )

        st.markdown("<div style='height:20px'></div>", unsafe_allow_html=True)
        st.markdown('<div class="section-header">⚠️ Danger Zone</div>', unsafe_allow_html=True)
        if st.button("🗑️ Clear All My Expenses", type="secondary"):
            if st.checkbox("I confirm I want to delete all my expenses"):
                from utils.database import get_connection
                conn = get_connection()
                c = conn.cursor()
                c.execute("DELETE FROM expenses WHERE user_id=%s", (uid,))
                conn.commit()
                conn.close()
                st.success("All expenses cleared.")
                st.rerun()
