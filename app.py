"""
FinTrack Pro - Financial Expense Tracking & Analytics System
Main Application Entry Point
"""

import streamlit as st
import sys
import os

# ── Dynamic project path (works on any machine) ──────────────────────────────
PROJECT_PATH = os.path.dirname(os.path.abspath(__file__))
if PROJECT_PATH not in sys.path:
    sys.path.insert(0, PROJECT_PATH)
os.chdir(PROJECT_PATH)

from utils.database import init_db
from utils.auth import decode_token

# ── Database init ─────────────────────────────────────────────────────────────
init_db()

# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="FinTrack Pro",
    page_icon="💳",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# ── Global CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@300;400;500;600;700&family=DM+Mono:wght@400;500&display=swap');

html, body, [class*="css"] {
    font-family: 'DM Sans', sans-serif;
}

/* Theme adaptive colors */
:root {
    --bg: var(--background-color);
    --text: var(--text-color);
    --secondary: rgba(128,128,128,0.75);
    --card: rgba(255,255,255,0.04);
    --border: rgba(128,128,128,0.18);
    --accent: #6366f1;
}

/* Main app */
.stApp {
    background: var(--bg);
    color: var(--text);
}

/* Sidebar */
[data-testid="stSidebar"] {
    background: var(--card) !important;
    border-right: 1px solid var(--border);
}

/* Hide multipage nav */
[data-testid="stSidebarNav"] {
    display:none !important;
}

/* Inputs */
.stTextInput input,
.stNumberInput input,
.stSelectbox div,
.stDateInput input {
    background: var(--card) !important;
    color: var(--text) !important;
    border: 1px solid var(--border) !important;
    border-radius: 10px !important;
}

/* Buttons */
.stButton > button {
    background: linear-gradient(135deg,#6366f1,#8b5cf6)!important;
    color:white!important;
    border:none!important;
    border-radius:10px!important;
    font-weight:600!important;
}

/* Metric cards */
.metric-card,
.pred-card {
    background: var(--card);
    border:1px solid var(--border);
    border-radius:16px;
    padding:20px;
    color:var(--text);
}

.metric-card .label {
    color: var(--secondary);
}

.metric-card .value,
.pred-amount {
    color: var(--text);
    font-family:'DM Mono',monospace;
}

.metric-card .sub {
    color: var(--secondary);
}

/* Headers */
.section-header {
    color: var(--text);
    border-bottom:1px solid var(--border);
}

/* Alerts */
.alert-success,
.alert-danger,
.alert-warning,
.alert-info {
    border-radius:10px;
    padding:12px;
    margin-bottom:10px;
    color:var(--text);
}

/* Auth */
.auth-title {
    color: var(--text);
}

.auth-subtitle {
    color: var(--secondary);
}

/* Streamlit chrome */
#MainMenu {visibility:hidden;}
footer {visibility:hidden;}
header {background:transparent!important;}

</style>
""", unsafe_allow_html=True)


# ── Session State Defaults ────────────────────────────────────────────────────
def _init_session():
    defaults = {
        "authenticated": False,
        "user": None,
        "token": None,
        "page": "Dashboard",
    }
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val

_init_session()


# ── Router ────────────────────────────────────────────────────────────────────
VALID_PAGES = {"Dashboard", "Add Expense", "Analytics", "Predictions", "Budget", "Profile"}

if not st.session_state.authenticated:
    # Fully hide the sidebar on the login/register page
    st.markdown("""
    <style>
        [data-testid="stSidebar"]          { display: none !important; }
        [data-testid="collapsedControl"]   { display: none !important; }
    </style>
    """, unsafe_allow_html=True)
    from pages.auth_page import render_auth
    render_auth()

else:
    # Validate token on every render
    token_data = decode_token(st.session_state.token)
    if "error" in token_data:
        st.session_state.authenticated = False
        st.session_state.user = None
        st.session_state.token = None
        st.rerun()

    # Guard against invalid page state
    if st.session_state.page not in VALID_PAGES:
        st.session_state.page = "Dashboard"

    from pages.sidebar import render_sidebar
    from pages.dashboard import render_dashboard
    from pages.add_expense import render_add_expense
    from pages.analytics import render_analytics
    from pages.predictions import render_predictions
    from pages.budget import render_budget
    from pages.profile import render_profile

    render_sidebar()

    routes = {
        "Dashboard":   render_dashboard,
        "Add Expense": render_add_expense,
        "Analytics":   render_analytics,
        "Predictions": render_predictions,
        "Budget":      render_budget,
        "Profile":     render_profile,
    }

    routes.get(st.session_state.page, render_dashboard)()
