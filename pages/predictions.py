"""
Predictions Page - ML-powered expense forecasting
"""
import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from utils.expenses import get_expenses_dataframe, get_monthly_summary
from utils.predictor import predict_next_month, get_6month_forecast, predict_category_expenses, get_model_metrics

COLORS = ["#6366f1","#8b5cf6","#ec4899","#f59e0b","#10b981","#3b82f6","#06b6d4","#f97316"]

def render_predictions():
    st.markdown('<h1 style="font-size:28px;font-weight:800;color:#e8eaed;margin-bottom:8px">🤖 AI Predictions</h1>', unsafe_allow_html=True)
    st.markdown('<p style="color:#6b7280;margin-bottom:24px">Linear Regression model trained on 173,536 synthetic transactions from 100 user profiles</p>', unsafe_allow_html=True)

    user = st.session_state.user
    uid = user["id"]
    income = user.get("monthly_income", 0)
    budget = user.get("monthly_budget", 0)

    # Model metrics strip
    metrics = get_model_metrics()
    m1, m2, m3 = st.columns(3)
    with m1:
        st.markdown(f"""
        <div style="background:linear-gradient(135deg,#1a1f35,#1e2540);border:1px solid #3730a3;border-radius:12px;padding:16px;text-align:center">
            <div style="font-size:11px;color:#6366f1;text-transform:uppercase;letter-spacing:1px;margin-bottom:6px">Model R² Score</div>
            <div style="font-size:28px;font-weight:700;color:#e8eaed;font-family:monospace">{metrics.get('r2', 0.99):.4f}</div>
            <div style="font-size:11px;color:#4b5563;margin-top:4px">Expense prediction accuracy</div>
        </div>
        """, unsafe_allow_html=True)
    with m2:
        st.markdown(f"""
        <div style="background:linear-gradient(135deg,#1a2e1a,#1e3d1e);border:1px solid #065f46;border-radius:12px;padding:16px;text-align:center">
            <div style="font-size:11px;color:#10b981;text-transform:uppercase;letter-spacing:1px;margin-bottom:6px">Mean Abs Error</div>
            <div style="font-size:28px;font-weight:700;color:#e8eaed;font-family:monospace">₹{metrics.get('mae', 13.7):.1f}</div>
            <div style="font-size:11px;color:#4b5563;margin-top:4px">Average prediction error</div>
        </div>
        """, unsafe_allow_html=True)
    with m3:
        st.markdown(f"""
        <div style="background:linear-gradient(135deg,#2a1a1a,#3d1e1e);border:1px solid #7f1d1d;border-radius:12px;padding:16px;text-align:center">
            <div style="font-size:11px;color:#f59e0b;text-transform:uppercase;letter-spacing:1px;margin-bottom:6px">RMSE</div>
            <div style="font-size:28px;font-weight:700;color:#e8eaed;font-family:monospace">₹{metrics.get('rmse', 17.3):.1f}</div>
            <div style="font-size:11px;color:#4b5563;margin-top:4px">Root mean sq. error</div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("<div style='height:20px'></div>", unsafe_allow_html=True)

    # Load user history
    df = get_expenses_dataframe(uid)

    if df.empty:
        st.warning("Add at least 2 months of expenses for predictions.")
        return

    monthly_totals = df.groupby(["year","month"])["amount"].sum().reset_index().sort_values(["year","month"])
    history = list(monthly_totals["amount"].values)

    if len(history) < 2:
        st.warning("Need at least 2 months of data for prediction.")
        return

    # Next month prediction
    pred = predict_next_month(history, budget, income)
    now = datetime.now()
    next_month = (now.month % 12) + 1
    next_year = now.year + (1 if next_month == 1 else 0)
    next_label = datetime(next_year, next_month, 1).strftime("%B %Y")

    conf_colors = {"high": "#10b981", "medium": "#f59e0b", "low": "#ef4444"}
    conf_color = conf_colors.get(pred["confidence"], "#6b7280")

    st.markdown(f'<div class="section-header">🎯 Next Month Prediction — {next_label}</div>', unsafe_allow_html=True)

    col1, col2, col3 = st.columns(3)
    with col1:
        st.markdown(f"""
        <div class="pred-card">
            <div style="font-size:12px;color:#8892a4;text-transform:uppercase;letter-spacing:1px;margin-bottom:12px">Predicted Expense</div>
            <div class="pred-amount" style="color:#6366f1">₹{pred['predicted_expense']:,.0f}</div>
            <div style="font-size:12px;color:#6b7280;margin-top:8px">
                vs Budget ₹{budget:,.0f}
                <span style="color:{'#ef4444' if pred['predicted_expense'] > budget else '#10b981'}">
                    ({pred['predicted_expense']/budget*100:.0f}% of budget)
                </span>
            </div>
        </div>
        """, unsafe_allow_html=True)
    with col2:
        sav = pred["predicted_savings"]
        st.markdown(f"""
        <div class="pred-card">
            <div style="font-size:12px;color:#8892a4;text-transform:uppercase;letter-spacing:1px;margin-bottom:12px">Predicted Savings</div>
            <div class="pred-amount" style="color:{'#10b981' if sav >= 0 else '#ef4444'}">₹{abs(sav):,.0f}</div>
            <div style="font-size:12px;color:#6b7280;margin-top:8px">{'Estimated savings ✓' if sav >= 0 else '⚠️ Predicted deficit'}</div>
        </div>
        """, unsafe_allow_html=True)
    with col3:
        st.markdown(f"""
        <div class="pred-card">
            <div style="font-size:12px;color:#8892a4;text-transform:uppercase;letter-spacing:1px;margin-bottom:12px">Confidence Level</div>
            <div style="font-size:28px;font-weight:700;color:{conf_color};text-transform:capitalize;margin:12px 0">{pred['confidence'].upper()}</div>
            <div style="font-size:12px;color:#6b7280">Based on {len(history)} months of data</div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("<div style='height:24px'></div>", unsafe_allow_html=True)

    # 6-Month Forecast
    st.markdown('<div class="section-header">📅 6-Month Forecast</div>', unsafe_allow_html=True)
    forecast = get_6month_forecast(history, budget, income)

    fig = go.Figure()

    # Historical
    hist_labels = [datetime(int(r.year), int(r.month), 1).strftime("%b '%y")
                   for _, r in monthly_totals.tail(6).iterrows()]
    hist_vals = list(monthly_totals["amount"].tail(6))

    fig.add_trace(go.Scatter(
        x=hist_labels, y=hist_vals,
        mode="lines+markers", name="Historical",
        line=dict(color="#6366f1", width=3),
        marker=dict(size=8, color="#6366f1"),
    ))

    # Forecast (connect from last historical point)
    forecast_x = [hist_labels[-1]] + forecast["months"]
    forecast_y = [hist_vals[-1]] + forecast["predicted_expenses"]

    fig.add_trace(go.Scatter(
        x=forecast_x, y=forecast_y,
        mode="lines+markers", name="Forecast",
        line=dict(color="#8b5cf6", width=3, dash="dash"),
        marker=dict(size=8, color="#8b5cf6", symbol="diamond"),
    ))

    # Confidence band
    upper = [v * 1.15 for v in forecast["predicted_expenses"]]
    lower = [v * 0.85 for v in forecast["predicted_expenses"]]
    fig.add_trace(go.Scatter(
        x=forecast["months"] + forecast["months"][::-1],
        y=upper + lower[::-1],
        fill="toself", fillcolor="rgba(139,92,246,0.1)",
        line=dict(color="rgba(0,0,0,0)"), name="Confidence Band", showlegend=True
    ))

    fig.add_hline(y=budget, line_dash="dot", line_color="#f59e0b",
                  annotation_text="Monthly Budget")
    fig.add_hline(y=income, line_dash="dot", line_color="#10b981",
                  annotation_text="Monthly Income")

    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#8892a4", family="DM Sans"),
        xaxis=dict(showgrid=False, color="#4b5563"),
        yaxis=dict(gridcolor="#1e2130", color="#4b5563", tickprefix="₹", tickformat=",.0f"),
        legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(color="#8892a4")),
        margin=dict(l=0, r=0, t=10, b=0),
        height=350
    )
    st.plotly_chart(fig, use_container_width=True)

    # Forecast table
    st.markdown('<div class="section-header">📋 Forecast Details</div>', unsafe_allow_html=True)
    forecast_df = pd.DataFrame({
        "Month": forecast["months"],
        "Predicted Expense": [f"₹{v:,.0f}" for v in forecast["predicted_expenses"]],
        "Predicted Savings": [f"₹{v:,.0f}" if v >= 0 else f"-₹{abs(v):,.0f}" for v in forecast["predicted_savings"]],
        "vs Budget": [f"{'▲ Over' if v > budget else '✓ Under'} ({v/budget*100:.0f}%)"
                      for v in forecast["predicted_expenses"]],
    })
    st.dataframe(forecast_df, use_container_width=True, hide_index=True)

    # Category predictions
    st.markdown('<div class="section-header">🏷️ Category-wise Forecast (Next Month)</div>', unsafe_allow_html=True)
    now_summary = get_monthly_summary(uid, now.year, now.month)
    cat_breakdown = {s["category"]: s["total"] for s in now_summary} if now_summary else {}

    cat_preds = predict_category_expenses(history, budget, cat_breakdown)

    if cat_preds:
        cols = st.columns(4)
        cat_icons = {"Food":"🍔","Transport":"🚗","Shopping":"🛍️","Entertainment":"🎬",
                     "Health":"💊","Utilities":"💡","Education":"📚","Others":"📦"}
        for i, (cat, amt) in enumerate(cat_preds.items()):
            with cols[i % 4]:
                current = cat_breakdown.get(cat, 0)
                change = ((amt - current) / current * 100) if current > 0 else 0
                st.markdown(f"""
                <div style="background:#1e2130;border-radius:12px;padding:14px;text-align:center;border:1px solid #2e3248;margin-bottom:8px">
                    <div style="font-size:20px">{cat_icons.get(cat, '📦')}</div>
                    <div style="font-size:11px;color:#6b7280;margin:4px 0">{cat}</div>
                    <div style="font-size:18px;font-weight:700;color:#e8eaed;font-family:monospace">₹{amt:,.0f}</div>
                    <div style="font-size:11px;color:{'#ef4444' if change > 5 else '#10b981' if change < -5 else '#6b7280'}">
                        {'↑' if change > 0 else '↓'} {abs(change):.1f}%
                    </div>
                </div>
                """, unsafe_allow_html=True)

    # AI Tips
    st.markdown('<div class="section-header">💡 Smart Insights</div>', unsafe_allow_html=True)
    tips = []
    if pred["predicted_expense"] > budget:
        overage = pred["predicted_expense"] - budget
        tips.append(f"⚠️ You're predicted to overspend by ₹{overage:,.0f} next month. Consider reducing discretionary spending.")
    if pred["predicted_savings"] > 0:
        tips.append(f"🎉 Great! You're projected to save ₹{pred['predicted_savings']:,.0f} next month.")
    if len(history) >= 3:
        trend = (history[-1] - history[-3]) / history[-3] * 100
        if trend > 10:
            tips.append(f"📈 Your spending has increased {trend:.1f}% over the last 3 months. Review your habits.")
        elif trend < -5:
            tips.append(f"📉 Great discipline! Your spending decreased {abs(trend):.1f}% over 3 months.")

    if cat_breakdown:
        top_cat = max(cat_breakdown, key=cat_breakdown.get)
        top_pct = cat_breakdown[top_cat] / sum(cat_breakdown.values()) * 100
        tips.append(f"🏆 {top_cat} accounts for {top_pct:.0f}% of your spending — the largest category.")

    for tip in tips:
        color = "alert-warning" if "⚠️" in tip else "alert-success" if "🎉" in tip or "📉" in tip else "alert-info"
        st.markdown(f'<div class="{color}">{tip}</div>', unsafe_allow_html=True)
