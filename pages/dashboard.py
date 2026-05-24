"""
Dashboard Page - Overview metrics, charts, notifications
"""
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
from datetime import datetime, timedelta
from utils.expenses import (get_expenses_dataframe, get_total_monthly,
                             get_monthly_summary, get_notifications,
                             mark_notifications_read)

DARK_BG = "#0f1117"
CARD_BG = "#1e2130"
ACCENT = "#6366f1"
COLORS = ["#6366f1","#8b5cf6","#ec4899","#f59e0b","#10b981","#3b82f6","#06b6d4","#f97316"]

def render_dashboard():
    user = st.session_state.user
    now = datetime.now()
    uid = user["id"]
    income = user.get("monthly_income", 0)
    budget = user.get("monthly_budget", 0)

    st.markdown(f"""
    <div style="margin-bottom:24px">
        <h1 style="font-size:32px;font-weight:800;color:#e8eaed;margin:0">
            Good {'morning' if now.hour < 12 else 'afternoon' if now.hour < 17 else 'evening'}, {user.get('full_name','').split()[0]} 👋
        </h1>
        <p style="color:#6b7280;margin:4px 0 0">{now.strftime('%A, %B %d, %Y')}</p>
    </div>
    """, unsafe_allow_html=True)

    # ─── Notifications ────────────────────────────────────────
    notifs = get_notifications(uid, unread_only=True)
    if notifs:
        with st.expander(f"🔔 {len(notifs)} Notification{'s' if len(notifs) > 1 else ''}", expanded=True):
            for n in notifs[:5]:
                color_map = {"danger": "alert-danger", "warning": "alert-warning", "info": "alert-info"}
                css_cls = color_map.get(n["type"], "alert-info")
                st.markdown(f'<div class="{css_cls}">{n["message"]}</div>', unsafe_allow_html=True)
            mark_notifications_read(uid)

    # ─── Key Metrics ──────────────────────────────────────────
    this_total = get_total_monthly(uid, now.year, now.month)
    last_month = now.replace(day=1) - timedelta(days=1)
    last_total = get_total_monthly(uid, last_month.year, last_month.month)
    savings = income - this_total
    budget_pct = (this_total / budget * 100) if budget > 0 else 0
    mom_change = ((this_total - last_total) / last_total * 100) if last_total > 0 else 0

    col1, col2, col3, col4 = st.columns(4)

    def metric_card(title, value, sub, icon, accent):
        return f"""
        <div class="metric-card" style="--accent:{accent}">
            <div class="icon">{icon}</div>
            <div class="label">{title}</div>
            <div class="value">{value}</div>
            <div class="sub">{sub}</div>
        </div>
        """

    with col1:
        st.markdown(metric_card("Total Spent", f"₹{this_total:,.0f}",
            f"{'↑' if mom_change > 0 else '↓'} {abs(mom_change):.1f}% vs last month",
            "💸", "#6366f1"), unsafe_allow_html=True)
    with col2:
        st.markdown(metric_card("Monthly Budget", f"₹{budget:,.0f}",
            f"{budget_pct:.1f}% utilized",
            "🎯", "#f59e0b" if budget_pct > 80 else "#10b981"), unsafe_allow_html=True)
    with col3:
        st.markdown(metric_card("Savings", f"₹{savings:,.0f}",
            f"{'Saved' if savings >= 0 else 'Deficit'} this month",
            "💰", "#10b981" if savings >= 0 else "#ef4444"), unsafe_allow_html=True)
    with col4:
        remaining = budget - this_total
        st.markdown(metric_card("Remaining", f"₹{max(0,remaining):,.0f}",
            f"{'On track ✓' if budget_pct < 80 else 'Watch spending ⚠️'}",
            "📊", "#3b82f6"), unsafe_allow_html=True)

    st.markdown("<div style='height:24px'></div>", unsafe_allow_html=True)

    # ─── Charts Row 1 ─────────────────────────────────────────
    col_left, col_right = st.columns([1.5, 1])

    with col_left:
        st.markdown('<div class="section-header">📈 Spending Trend (Last 6 Months)</div>', unsafe_allow_html=True)
        df = get_expenses_dataframe(uid)

        if not df.empty:
            monthly_totals = df.groupby(["year","month"])["amount"].sum().reset_index()
            monthly_totals["label"] = monthly_totals.apply(
                lambda r: datetime(int(r.year), int(r.month), 1).strftime("%b %Y"), axis=1)
            monthly_totals = monthly_totals.sort_values(["year","month"]).tail(6)

            fig = go.Figure()
            fig.add_trace(go.Scatter(
                x=monthly_totals["label"],
                y=monthly_totals["amount"],
                mode="lines+markers",
                line=dict(color=ACCENT, width=3),
                marker=dict(size=8, color=ACCENT, line=dict(color="white", width=2)),
                fill="tozeroy",
                fillcolor="rgba(99,102,241,0.1)",
                name="Expenses"
            ))
            fig.add_hline(y=budget, line_dash="dot", line_color="#f59e0b",
                          annotation_text="Budget", annotation_position="right")

            fig.update_layout(
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                font=dict(color="#8892a4", family="DM Sans"),
                xaxis=dict(showgrid=False, color="#4b5563"),
                yaxis=dict(showgrid=True, gridcolor="#1e2130", color="#4b5563",
                           tickprefix="₹", tickformat=",.0f"),
                margin=dict(l=0, r=0, t=10, b=0),
                height=280,
                showlegend=False
            )
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No expense data yet. Add your first expense!")

    with col_right:
        st.markdown('<div class="section-header">🥧 Category Breakdown</div>', unsafe_allow_html=True)
        summary = get_monthly_summary(uid, now.year, now.month)

        if summary:
            cats = [s["category"] for s in summary]
            vals = [s["total"] for s in summary]
            fig2 = go.Figure(go.Pie(
                labels=cats, values=vals,
                hole=0.6,
                marker=dict(colors=COLORS),
                textfont=dict(color="white", size=12)
            ))
            fig2.add_annotation(
                text=f"₹{sum(vals):,.0f}",
                x=0.5, y=0.5, showarrow=False,
                font=dict(size=16, color="white", family="DM Mono")
            )
            fig2.update_layout(
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                font=dict(color="#8892a4", family="DM Sans"),
                margin=dict(l=0, r=0, t=0, b=0),
                height=280,
                legend=dict(font=dict(color="#8892a4", size=11), bgcolor="rgba(0,0,0,0)")
            )
            st.plotly_chart(fig2, use_container_width=True)
        else:
            st.info("No expenses this month.")

    # ─── Charts Row 2 ─────────────────────────────────────────
    st.markdown('<div class="section-header">📅 Daily Spending Heatmap</div>', unsafe_allow_html=True)

    df = get_expenses_dataframe(uid)
    if not df.empty:
        recent = df[df["date"] >= pd.Timestamp.now() - pd.Timedelta(days=60)].copy()
        if not recent.empty:
            daily = recent.groupby("date")["amount"].sum().reset_index()
            daily["weekday"] = daily["date"].dt.day_name()
            daily["week"] = daily["date"].dt.isocalendar().week

            fig3 = px.bar(daily, x="date", y="amount",
                          color="amount",
                          color_continuous_scale=["#1e2540","#6366f1","#a855f7","#ec4899"],
                          labels={"amount": "Amount (₹)", "date": "Date"})
            fig3.update_layout(
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                font=dict(color="#8892a4"),
                xaxis=dict(showgrid=False, color="#4b5563"),
                yaxis=dict(gridcolor="#1e2130", color="#4b5563", tickprefix="₹", tickformat=",.0f"),
                coloraxis_showscale=False,
                margin=dict(l=0, r=0, t=10, b=0),
                height=200
            )
            st.plotly_chart(fig3, use_container_width=True)

    # ─── Recent Transactions ──────────────────────────────────
    col_a, col_b = st.columns([2, 1])
    with col_a:
        st.markdown('<div class="section-header">🧾 Recent Transactions</div>', unsafe_allow_html=True)
        df = get_expenses_dataframe(uid)
        if not df.empty:
            recent_tx = df.head(10)[["date","category","description","amount"]].copy()
            recent_tx["date"] = recent_tx["date"].dt.strftime("%d %b")
            recent_tx["amount"] = recent_tx["amount"].apply(lambda x: f"₹{x:,.2f}")
            st.dataframe(recent_tx, use_container_width=True, hide_index=True,
                         column_config={
                             "date": "Date", "category": "Category",
                             "description": "Description", "amount": "Amount"
                         })
        else:
            st.info("No transactions yet.")

    with col_b:
        st.markdown('<div class="section-header">📊 Budget Progress</div>', unsafe_allow_html=True)
        summary = get_monthly_summary(uid, now.year, now.month)
        from utils.expenses import get_category_budgets
        cat_budgets = get_category_budgets(uid, now.month, now.year)

        if summary:
            for s in summary[:6]:
                cat = s["category"]
                spent = s["total"]
                limit = cat_budgets.get(cat, None)

                if limit:
                    pct = min(100, spent / limit * 100)
                    color = "#ef4444" if pct > 90 else "#f59e0b" if pct > 70 else "#10b981"
                    st.markdown(f"""
                    <div style="margin-bottom:12px">
                        <div style="display:flex;justify-content:space-between;font-size:12px;color:#8892a4;margin-bottom:4px">
                            <span>{cat}</span><span>₹{spent:,.0f}/₹{limit:,.0f}</span>
                        </div>
                        <div style="background:#252838;border-radius:4px;height:6px">
                            <div style="width:{pct}%;height:6px;background:{color};border-radius:4px"></div>
                        </div>
                    </div>
                    """, unsafe_allow_html=True)
                else:
                    st.markdown(f"""
                    <div style="display:flex;justify-content:space-between;font-size:13px;color:#8892a4;padding:6px 0;border-bottom:1px solid #1e2130">
                        <span>{cat}</span><span style="color:#e8eaed;font-family:monospace">₹{spent:,.0f}</span>
                    </div>
                    """, unsafe_allow_html=True)
        else:
            st.info("No data this month.")
