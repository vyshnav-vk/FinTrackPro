import os
import streamlit as st
from streamlit_oauth import OAuth2Component

GOOGLE_CLIENT_ID     = os.getenv("GOOGLE_CLIENT_ID", "")
GOOGLE_CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET", "")

AUTHORIZE_URL = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_URL     = "https://oauth2.googleapis.com/token"
REFRESH_URL   = "https://oauth2.googleapis.com/token"
REVOKE_URL    = "https://oauth2.googleapis.com/revoke"
USERINFO_URL  = "https://www.googleapis.com/oauth2/v2/userinfo"
SCOPE         = "openid email profile"


def get_oauth_component():
    if not GOOGLE_CLIENT_ID or not GOOGLE_CLIENT_SECRET:
        return None
    return OAuth2Component(
        client_id=GOOGLE_CLIENT_ID,
        client_secret=GOOGLE_CLIENT_SECRET,
        authorize_endpoint=AUTHORIZE_URL,
        token_endpoint=TOKEN_URL,
        refresh_token_endpoint=REFRESH_URL,
        revoke_token_endpoint=REVOKE_URL,
    )


def render_google_button(key: str = "google_oauth_btn"):
    """
    key must be unique per call site — pass 'google_signin' or 'google_register'.
    Returns user info dict on success, None otherwise.
    """
    import requests

    component = get_oauth_component()
    if not component:
        return None

    result = component.authorize_button(
        name="Continue with Google",
        icon="https://www.google.com/favicon.ico",
        redirect_uri=os.getenv("GOOGLE_REDIRECT_URI", "http://localhost:8501"),
        scope=SCOPE,
        key=key,
        extras_params={"prompt": "select_account", "access_type": "offline"},
        use_container_width=True,
    )

    if result and "token" in result:
        access_token = result["token"].get("access_token")
        if not access_token:
            st.error("Google sign-in failed: no access token received.")
            return None
        resp = requests.get(
            USERINFO_URL,
            headers={"Authorization": f"Bearer {access_token}"},
            timeout=10,
        )
        if resp.status_code != 200:
            st.error("Failed to fetch Google profile.")
            return None
        return resp.json()

    return None
