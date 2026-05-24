"""
Budget Management Page
"""
import streamlit as st
import plotly.graph_objects as go
from datetime import datetime
from utils.expenses import (CATEGORIES, get_monthly_summary, get_category_budgets,
                             set_category_budget, get_total_monthly)

def render_budget():
    st.markdown('<h1 style="font-size:28px;font-weight:800;color:#e8eaed;margin-bottom:24px">🎯 Budget Manager</h1>', unsafe_allow_html=True)

    user = st.session_state.user
    uid = user["id"]
    now = datetime.now()
    income = user.get("monthly_income", 0)
    overall_budget = user.get("monthly_budget", 0)

    col_set, col_view = st.columns([1, 1.4])

    with col_set:
        st.markdown('<div class="section-header">⚙️ Set Category Budgets</div>', unsafe_allow_html=True)

        # Month/Year selector
        c1, c2 = st.columns(2)
        with c1:
            sel_month = st.selectbox("Month", range(1, 13), index=now.month - 1,
                                     format_func=lambda m: datetime(2024, m, 1).strftime("%B"))
        with c2:
            sel_year = st.selectbox("Year", [now.year, now.year + 1], index=0)

        existing_budgets = get_category_budgets(uid, sel_month, sel_year)
        total_allocated = sum(existing_budgets.values())

        st.markdown(f"""
        <div style="background:#1e2130;border-radius:10px;padding:14px;margin:12px 0;border:1px solid #2e3248">
            <div style="display:flex;justify-content:space-between;font-size:13px">
                <span style="color:#6b7280">Overall Budget</span>
                <span style="color:#e8eaed;font-family:monospace">₹{overall_budget:,.0f}</span>
            </div>
            <div style="display:flex;justify-content:space-between;font-size:13px;margin-top:6px">
                <span style="color:#6b7280">Allocated</span>
                <span style="color:{'#ef4444' if total_allocated > overall_budget else '#10b981'};font-family:monospace">₹{total_allocated:,.0f}</span>
            </div>
            <div style="display:flex;justify-content:space-between;font-size:13px;margin-top:6px">
                <span style="color:#6b7280">Unallocated</span>
                <span style="font-family:monospace;color:#6366f1">₹{max(0, overall_budget - total_allocated):,.0f}</span>
            </div>
        </div>
        """, unsafe_allow_html=True)

        cat_icons = {"Food":"🍔","Transport":"🚗","Shopping":"🛍️","Entertainment":"🎬",
                     "Health":"💊","Utilities":"💡","Education":"📚","Others":"📦"}

        with st.form("budget_form"):
            budget_inputs = {}
            for cat in CATEGORIES:
                current = existing_budgets.get(cat, 0.0)
                budget_inputs[cat] = st.number_input(
                    f"{cat_icons.get(cat,'')} {cat}", min_value=0.0, value=float(current),
                    step=100.0, key=f"budget_{cat}", format="%.0f"
                )
            submit = st.form_submit_button("💾 Save Budgets", use_container_width=True)

            if submit:
                saved = 0
                for cat, val in budget_inputs.items():
                    if val > 0:
                        set_category_budget(uid, cat, val, sel_month, sel_year)
                        saved += 1
                st.success(f"✅ Saved budgets for {saved} categories!")
                st.rerun()

    with col_view:
        st.markdown('<div class="section-header">📊 Budget vs Actual — This Month</div>', unsafe_allow_html=True)

        summary = get_monthly_summary(uid, now.year, now.month)
        budgets = get_category_budgets(uid, now.month, now.year)
        actual_total = get_total_monthly(uid, now.year, now.month)

        if not summary:
            st.info("No expenses this month yet.")
        else:
            actual_dict = {s["category"]: s["total"] for s in summary}
            all_cats = list(set(list(budgets.keys()) + list(actual_dict.keys())))

            if all_cats and budgets:
                cats_to_show = [c for c in all_cats if c in budgets]

                fig = go.Figure()
                budget_vals = [budgets.get(c, 0) for c in cats_to_show]
                actual_vals = [actual_dict.get(c, 0) for c in cats_to_show]
                colors = ["#ef4444" if a > b else "#6366f1"
                          for a, b in zip(actual_vals, budget_vals)]

                fig.add_trace(go.Bar(
                    name="Budget", x=cats_to_show, y=budget_vals,
                    marker_color="#2e3248", opacity=0.8
                ))
                fig.add_trace(go.Bar(
                    name="Actual", x=cats_to_show, y=actual_vals,
                    marker_color=colors
                ))
                fig.update_layout(
                    paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                    font=dict(color="#8892a4", family="DM Sans"),
                    xaxis=dict(showgrid=False, color="#4b5563"),
                    yaxis=dict(gridcolor="#1e2130", color="#4b5563", tickprefix="₹", tickformat=",.0f"),
                    legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(color="#8892a4")),
                    margin=dict(l=0, r=0, t=10, b=0),
                    barmode="group", height=280
                )
                st.plotly_chart(fig, use_container_width=True)

        # Category progress
        st.markdown('<div class="section-header">🏷️ Category Budget Status</div>', unsafe_allow_html=True)
        budgets_now = get_category_budgets(uid, now.month, now.year)
        actual_dict = {s["category"]: s["total"] for s in (summary or [])}

        if not budgets_now:
            st.info("No budgets set for this month. Set them on the left!")
        else:
            for cat in CATEGORIES:
                if cat not in budgets_now:
                    continue
                limit = budgets_now[cat]
                spent = actual_dict.get(cat, 0)
                pct = min(100, spent / limit * 100) if limit > 0 else 0
                remaining = max(0, limit - spent)

                color = "#ef4444" if pct >= 100 else "#f59e0b" if pct >= 80 else "#10b981"
                status = "🚨 OVER BUDGET" if pct >= 100 else "⚠️ Near limit" if pct >= 80 else "✅ On track"

                st.markdown(f"""
                <div style="background:#1e2130;border-radius:10px;padding:14px;margin-bottom:8px;border:1px solid #2e3248">
                    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px">
                        <div>
                            <span style="font-size:16px">{cat_icons.get(cat,'📦')}</span>
                            <span style="font-weight:600;color:#e8eaed;margin-left:8px">{cat}</span>
                        </div>
                        <span style="font-size:11px;color:{color}">{status}</span>
                    </div>
                    <div style="display:flex;justify-content:space-between;font-size:12px;color:#6b7280;margin-bottom:6px">
                        <span>Spent: <strong style="color:#e8eaed;font-family:monospace">₹{spent:,.0f}</strong></span>
                        <span>Budget: <strong style="color:#e8eaed;font-family:monospace">₹{limit:,.0f}</strong></span>
                        <span>Left: <strong style="color:{color};font-family:monospace">₹{remaining:,.0f}</strong></span>
                    </div>
                    <div style="background:#252838;border-radius:4px;height:6px">
                        <div style="width:{pct}%;height:6px;background:{color};border-radius:4px;transition:width 0.5s"></div>
                    </div>
                    <div style="font-size:11px;color:{color};margin-top:4px">{pct:.1f}% used</div>
                </div>
                """, unsafe_allow_html=True)

        # Overall budget gauge
        st.markdown('<div class="section-header">🎯 Overall Budget Gauge</div>', unsafe_allow_html=True)
        pct_overall = min(100, actual_total / overall_budget * 100) if overall_budget > 0 else 0
        fig_gauge = go.Figure(go.Indicator(
            mode="gauge+number+delta",
            value=pct_overall,
            number={"suffix": "%", "font": {"color": "#e8eaed", "size": 36, "family": "DM Mono"}},
            delta={"reference": 100, "increasing": {"color": "#ef4444"}, "decreasing": {"color": "#10b981"}},
            gauge={
                "axis": {"range": [0, 120], "tickcolor": "#4b5563"},
                "bar": {"color": "#ef4444" if pct_overall > 90 else "#f59e0b" if pct_overall > 70 else "#6366f1"},
                "bgcolor": "#252838",
                "borderwidth": 0,
                "steps": [
                    {"range": [0, 70], "color": "#1a2535"},
                    {"range": [70, 90], "color": "#2a1f10"},
                    {"range": [90, 120], "color": "#2a1010"},
                ],
                "threshold": {"line": {"color": "#f59e0b", "width": 3}, "value": 100}
            },
            title={"text": f"₹{actual_total:,.0f} of ₹{overall_budget:,.0f}",
                   "font": {"color": "#8892a4", "size": 13}}
        ))
        fig_gauge.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            font=dict(color="#e8eaed", family="DM Sans"),
            margin=dict(l=20, r=20, t=30, b=0),
            height=220
        )
        st.plotly_chart(fig_gauge, use_container_width=True)
