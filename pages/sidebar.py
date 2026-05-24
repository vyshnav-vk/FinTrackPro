"""
Sidebar – navigation, monthly summary, sign-out.
"""

import streamlit as st
from utils.expenses import get_notifications, get_total_monthly
from datetime import datetime


PAGES = {
    "📊 Dashboard":   "Dashboard",
    "➕ Add Expense":  "Add Expense",
    "📈 Analytics":   "Analytics",
    "🤖 Predictions": "Predictions",
    "🎯 Budget":      "Budget",
    "👤 Profile":     "Profile",
}

_LABEL_FOR = {v: k for k, v in PAGES.items()}   # "Dashboard" → "📊 Dashboard"


def render_sidebar():
    user = st.session_state.get("user")
    if not user:
        return

    notifs      = get_notifications(user["id"], unread_only=True)
    unread_count = len(notifs)

    with st.sidebar:

        # ── Hide Streamlit's auto-generated multipage nav list ──────────────
        # (appears because the app has a pages/ folder)
        st.markdown("""
        <style>
            /* Hide the auto-generated multipage navigation */
            [data-testid="stSidebarNav"] { display: none !important; }

            /* Style the radio as a clean nav menu */
            [data-testid="stSidebar"] .stRadio > div {
                gap: 2px;
            }
            [data-testid="stSidebar"] .stRadio label {
                display: block;
                padding: 9px 14px;
                border-radius: 8px;
                color: #8892a4 !important;
                font-size: 14px;
                font-weight: 500;
                cursor: pointer;
                transition: background 0.15s, color 0.15s;
            }
            [data-testid="stSidebar"] .stRadio label:hover {
                background: #1e2130;
                color: #e8eaed !important;
            }
            /* Selected item */
            [data-testid="stSidebar"] .stRadio [aria-checked="true"] + div label,
            [data-testid="stSidebar"] .stRadio label:has(input:checked) {
                background: rgba(99,102,241,0.15);
                color: #a5b4fc !important;
            }
        </style>
        """, unsafe_allow_html=True)

        # ── Brand + user ────────────────────────────────────────────────────
        st.markdown(
            f"""
            <div style="padding:8px 0 4px">
                <div style="font-size:22px;font-weight:800;color:#e8eaed;letter-spacing:-0.5px">
                    💳 FinTrack Pro
                </div>
                <div style="color:#6366f1;font-size:13px;margin-top:2px">
                    {user.get('full_name', user.get('username', ''))}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.divider()

        # ── Navigation radio ────────────────────────────────────────────────
        current_page  = st.session_state.get("page", "Dashboard")
        if current_page not in _LABEL_FOR:
            current_page = "Dashboard"
            st.session_state.page = current_page

        labels        = list(PAGES.keys())
        current_label = _LABEL_FOR[current_page]

        selected_label = st.radio(
            "Navigation",
            labels,
            index=labels.index(current_label),
            label_visibility="collapsed",
        )

        selected_page = PAGES[selected_label]
        if selected_page != st.session_state.page:
            st.session_state.page = selected_page
            st.rerun()

        # ── Notification badge ──────────────────────────────────────────────
        if unread_count > 0:
            st.markdown(
                f"""
                <div style="
                    background:rgba(239,68,68,0.12);
                    border:1px solid rgba(239,68,68,0.35);
                    border-radius:8px;
                    padding:8px 12px;
                    font-size:13px;
                    color:#fca5a5;
                    margin:8px 0 0;
                ">
                    🔔 {unread_count} unread notification{'s' if unread_count > 1 else ''}
                </div>
                """,
                unsafe_allow_html=True,
            )

        st.divider()

        # ── Monthly budget progress ─────────────────────────────────────────
        now    = datetime.now()
        total  = get_total_monthly(user["id"], now.year, now.month)
        budget = user.get("monthly_budget") or 0

        pct = min(100.0, total / budget * 100) if budget > 0 else 0.0

        bar_color = (
            "#ef4444" if pct >= 90
            else "#f59e0b" if pct >= 70
            else "#10b981"
        )

        st.markdown(
            f"""
            <div style="margin-bottom:6px">
                <div style="display:flex;justify-content:space-between;
                            font-size:11px;color:#6b7280;margin-bottom:4px">
                    <span>Monthly spending</span>
                    <span>{pct:.1f}%</span>
                </div>
                <div style="background:#252838;border-radius:4px;height:6px">
                    <div style="width:{pct}%;height:6px;background:{bar_color};
                                border-radius:4px;transition:width 0.4s ease">
                    </div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        delta_label = f"{pct:.1f}% of ₹{budget:,.0f}" if budget > 0 else "No budget set"
        st.metric("Spent", f"₹{total:,.0f}", delta_label, delta_color="off")

        st.divider()

        # ── Sign out ────────────────────────────────────────────────────────
        if st.button("🚪 Sign Out", use_container_width=True):
            st.session_state.authenticated = False
            st.session_state.user          = None
            st.session_state.token         = None
            st.session_state.page          = "Dashboard"
            st.rerun()
