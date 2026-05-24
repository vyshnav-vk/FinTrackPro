"""
Analytics Page - Deep dive into spending patterns
"""
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import pandas as pd
from datetime import datetime, timedelta
from utils.expenses import get_expenses_dataframe, get_monthly_summary

COLORS = ["#6366f1","#8b5cf6","#ec4899","#f59e0b","#10b981","#3b82f6","#06b6d4","#f97316"]
DARK = "#0f1117"
CARD = "#1e2130"

def render_analytics():
    st.markdown('<h1 style="font-size:28px;font-weight:800;color:#e8eaed;margin-bottom:24px">📈 Analytics</h1>', unsafe_allow_html=True)

    user = st.session_state.user
    uid = user["id"]
    income = user.get("monthly_income", 0)
    budget = user.get("monthly_budget", 0)

    df = get_expenses_dataframe(uid)
    if df.empty:
        st.info("No expense data available. Start adding expenses to see analytics!")
        return

    # ─── Filters ─────────────────────────────────────────────
    col_f1, col_f2, col_f3 = st.columns(3)
    with col_f1:
        months_back = st.selectbox("Time Period", [3, 6, 12], index=1, format_func=lambda x: f"Last {x} months")
    with col_f2:
        from utils.expenses import CATEGORIES
        sel_cats = st.multiselect("Categories", CATEGORIES, default=CATEGORIES)
    with col_f3:
        chart_type = st.selectbox("View", ["All Charts", "Trends", "Categories", "Comparison"])

    # Filter data
    cutoff = datetime.now() - timedelta(days=months_back * 30)
    df_filtered = df[df["date"] >= pd.Timestamp(cutoff)]
    if sel_cats:
        df_filtered = df_filtered[df_filtered["category"].isin(sel_cats)]

    if df_filtered.empty:
        st.warning("No data for selected filters.")
        return

    # ─── Summary Strip ────────────────────────────────────────
    total = df_filtered["amount"].sum()
    avg_monthly = total / months_back
    max_cat = df_filtered.groupby("category")["amount"].sum().idxmax()
    tx_count = len(df_filtered)

    c1, c2, c3, c4 = st.columns(4)
    for col, label, val, sub in [
        (c1, "Total Spent", f"₹{total:,.0f}", f"Over {months_back} months"),
        (c2, "Avg Monthly", f"₹{avg_monthly:,.0f}", "Per month"),
        (c3, "Top Category", max_cat, "Highest spending"),
        (c4, "Transactions", str(tx_count), "Total records"),
    ]:
        with col:
            st.markdown(f"""
            <div style="background:#1e2130;border-radius:12px;padding:16px;border:1px solid #2e3248;text-align:center">
                <div style="font-size:11px;color:#6b7280;text-transform:uppercase;letter-spacing:1px">{label}</div>
                <div style="font-size:22px;font-weight:700;color:#6366f1;font-family:monospace;margin:8px 0">{val}</div>
                <div style="font-size:11px;color:#4b5563">{sub}</div>
            </div>
            """, unsafe_allow_html=True)

    st.markdown("<div style='height:20px'></div>", unsafe_allow_html=True)

    # ─── Monthly Trend Line ───────────────────────────────────
    if chart_type in ["All Charts", "Trends"]:
        st.markdown('<div class="section-header">📊 Monthly Spending Trend by Category</div>', unsafe_allow_html=True)

        monthly_cat = df_filtered.groupby(["year","month","category"])["amount"].sum().reset_index()
        monthly_cat["label"] = monthly_cat.apply(
            lambda r: datetime(int(r.year), int(r.month), 1).strftime("%b '%y"), axis=1)
        monthly_cat = monthly_cat.sort_values(["year","month"])

        fig = px.line(monthly_cat, x="label", y="amount", color="category",
                      color_discrete_sequence=COLORS, markers=True,
                      labels={"amount":"Amount (₹)", "label":"Month", "category":"Category"})
        fig.add_hline(y=budget/len(sel_cats) if sel_cats else budget,
                      line_dash="dot", line_color="#f59e0b", annotation_text="Avg Budget/Cat")

        _dark_fig(fig, height=320)
        st.plotly_chart(fig, use_container_width=True)

    # ─── Category Stacked Bar ────────────────────────────────
    if chart_type in ["All Charts", "Categories"]:
        col_l, col_r = st.columns(2)

        with col_l:
            st.markdown('<div class="section-header">🏷️ Spending by Category</div>', unsafe_allow_html=True)
            cat_totals = df_filtered.groupby("category")["amount"].sum().reset_index().sort_values("amount", ascending=True)
            fig2 = go.Figure(go.Bar(
                x=cat_totals["amount"], y=cat_totals["category"],
                orientation="h",
                marker=dict(color=COLORS[:len(cat_totals)], opacity=0.9),
                text=[f"₹{v:,.0f}" for v in cat_totals["amount"]],
                textposition="outside", textfont=dict(color="#8892a4")
            ))
            _dark_fig(fig2, height=280)
            fig2.update_xaxes(tickprefix="₹", tickformat=",.0f")
            st.plotly_chart(fig2, use_container_width=True)

        with col_r:
            st.markdown('<div class="section-header">📈 Monthly Stacked</div>', unsafe_allow_html=True)
            monthly_cat2 = df_filtered.groupby(["year","month","category"])["amount"].sum().reset_index()
            monthly_cat2["label"] = monthly_cat2.apply(
                lambda r: datetime(int(r.year), int(r.month), 1).strftime("%b '%y"), axis=1)
            monthly_cat2 = monthly_cat2.sort_values(["year","month"])

            fig3 = px.bar(monthly_cat2, x="label", y="amount", color="category",
                          color_discrete_sequence=COLORS, barmode="stack",
                          labels={"amount":"₹","label":"Month","category":"Category"})
            _dark_fig(fig3, height=280)
            fig3.update_yaxes(tickprefix="₹", tickformat=",.0f")
            st.plotly_chart(fig3, use_container_width=True)

    # ─── Month vs Month Comparison ───────────────────────────
    if chart_type in ["All Charts", "Comparison"]:
        st.markdown('<div class="section-header">🔄 Month-over-Month Comparison</div>', unsafe_allow_html=True)

        monthly_totals = df_filtered.groupby(["year","month"])["amount"].sum().reset_index()
        monthly_totals["label"] = monthly_totals.apply(
            lambda r: datetime(int(r.year), int(r.month), 1).strftime("%b %Y"), axis=1)
        monthly_totals = monthly_totals.sort_values(["year","month"])
        monthly_totals["pct_change"] = monthly_totals["amount"].pct_change() * 100
        monthly_totals["savings"] = income - monthly_totals["amount"]

        fig4 = make_subplots(rows=2, cols=1, subplot_titles=["Monthly Expenses vs Budget vs Savings", "Month-over-Month Change (%)"],
                              vertical_spacing=0.15)

        fig4.add_trace(go.Bar(x=monthly_totals["label"], y=monthly_totals["amount"],
                              name="Expenses", marker_color="#6366f1", opacity=0.85), row=1, col=1)
        fig4.add_trace(go.Bar(x=monthly_totals["label"], y=monthly_totals["savings"].clip(lower=0),
                              name="Savings", marker_color="#10b981", opacity=0.85), row=1, col=1)
        fig4.add_hline(y=budget, line_dash="dot", line_color="#f59e0b", row=1, col=1)

        colors_mom = ["#ef4444" if v > 0 else "#10b981" for v in monthly_totals["pct_change"].fillna(0)]
        fig4.add_trace(go.Bar(x=monthly_totals["label"],
                              y=monthly_totals["pct_change"].fillna(0),
                              name="MoM %", marker_color=colors_mom), row=2, col=1)

        fig4.update_layout(
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            font=dict(color="#8892a4", family="DM Sans"),
            height=500, barmode="group",
            legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(color="#8892a4")),
            margin=dict(l=0, r=0, t=40, b=0)
        )
        for i in [1, 2]:
            fig4.update_xaxes(showgrid=False, color="#4b5563", row=i, col=1)
            fig4.update_yaxes(gridcolor="#1e2130", color="#4b5563", row=i, col=1)
        fig4.update_yaxes(tickprefix="₹", tickformat=",.0f", row=1, col=1)
        fig4.update_yaxes(ticksuffix="%", row=2, col=1)

        st.plotly_chart(fig4, use_container_width=True)

    # ─── Day of Week Analysis ─────────────────────────────────
    if chart_type in ["All Charts"]:
        col_a, col_b = st.columns(2)
        with col_a:
            st.markdown('<div class="section-header">📆 Spending by Day of Week</div>', unsafe_allow_html=True)
            df_filtered["weekday"] = pd.to_datetime(df_filtered["date"]).dt.day_name()
            day_order = ["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"]
            dow = df_filtered.groupby("weekday")["amount"].sum().reindex(day_order).fillna(0)
            fig5 = go.Figure(go.Bar(
                x=dow.index, y=dow.values,
                marker=dict(color=COLORS[0], opacity=0.85),
                text=[f"₹{v:,.0f}" for v in dow.values],
                textposition="outside"
            ))
            _dark_fig(fig5, height=250)
            fig5.update_yaxes(tickprefix="₹", tickformat=",.0f")
            st.plotly_chart(fig5, use_container_width=True)

        with col_b:
            st.markdown('<div class="section-header">🎯 Budget vs Actual</div>', unsafe_allow_html=True)
            now = datetime.now()
            summary = get_monthly_summary(uid, now.year, now.month)
            from utils.expenses import get_category_budgets
            cat_budgets = get_category_budgets(uid, now.month, now.year)

            if summary and cat_budgets:
                cats_b = [s["category"] for s in summary if s["category"] in cat_budgets]
                actual = [s["total"] for s in summary if s["category"] in cat_budgets]
                budgets = [cat_budgets.get(s["category"], 0) for s in summary if s["category"] in cat_budgets]

                if cats_b:
                    fig6 = go.Figure()
                    fig6.add_trace(go.Bar(name="Budget", x=cats_b, y=budgets,
                                          marker_color="#2e3248", opacity=0.9))
                    fig6.add_trace(go.Bar(name="Actual", x=cats_b, y=actual,
                                          marker_color=["#ef4444" if a > b else "#6366f1"
                                                        for a, b in zip(actual, budgets)]))
                    _dark_fig(fig6, height=250)
                    fig6.update_layout(barmode="overlay")
                    fig6.update_yaxes(tickprefix="₹", tickformat=",.0f")
                    st.plotly_chart(fig6, use_container_width=True)
            else:
                st.info("Set category budgets to see comparison.")

def _dark_fig(fig, height=300):
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#8892a4", family="DM Sans"),
        margin=dict(l=0, r=0, t=10, b=0),
        height=height,
        legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(color="#8892a4", size=11))
    )
    fig.update_xaxes(showgrid=False, color="#4b5563")
    fig.update_yaxes(gridcolor="#1e2130", color="#4b5563")
