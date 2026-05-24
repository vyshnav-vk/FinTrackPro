"""
FinTrack Pro
JWT Authentication + Password Hashing + Google OAuth
(PostgreSQL Production Version)
"""

import os
import bcrypt
import jwt
import datetime
import requests

from dotenv import load_dotenv
from urllib.parse import urlencode
from utils.database import get_connection


# ============================================================
# Load Environment Variables
# ============================================================
load_dotenv()

SECRET_KEY = os.getenv("JWT_SECRET")
ALGORITHM = "HS256"
TOKEN_EXPIRY_HOURS = 24

GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID")
GOOGLE_CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET")
GOOGLE_REDIRECT_URI = os.getenv("GOOGLE_REDIRECT_URI")


# Validate JWT secret
if not SECRET_KEY or len(SECRET_KEY) < 32:
    raise ValueError(
        "JWT_SECRET must be at least 32 characters in .env"
    )


# ============================================================
# Password Hashing
# ============================================================
def hash_password(password: str) -> str:
    return bcrypt.hashpw(
        password.encode("utf-8"),
        bcrypt.gensalt()
    ).decode("utf-8")


def verify_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(
        password.encode("utf-8"),
        hashed.encode("utf-8")
    )


# ============================================================
# JWT Token Handling
# ============================================================
def create_token(user_id: int, username: str) -> str:

    payload = {
        "user_id": user_id,
        "username": username,
        "exp": datetime.datetime.utcnow()
        + datetime.timedelta(hours=TOKEN_EXPIRY_HOURS),
        "iat": datetime.datetime.utcnow()
    }

    return jwt.encode(
        payload,
        SECRET_KEY,
        algorithm=ALGORITHM
    )


def decode_token(token: str):

    try:
        return jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM]
        )

    except jwt.ExpiredSignatureError:
        return {"error": "Token expired"}

    except jwt.InvalidTokenError:
        return {"error": "Invalid token"}

    except Exception as e:
        return {"error": str(e)}


# ============================================================
# Google OAuth
# ============================================================
def get_google_auth_url():

    params = {
        "client_id": GOOGLE_CLIENT_ID,
        "redirect_uri": GOOGLE_REDIRECT_URI,
        "response_type": "code",
        "scope": "openid email profile",
        "access_type": "offline",
        "prompt": "select_account"
    }

    return (
        "https://accounts.google.com/o/oauth2/v2/auth?"
        + urlencode(params)
    )


def google_login(code):

    token_url = "https://oauth2.googleapis.com/token"

    token_data = {
        "code": code,
        "client_id": GOOGLE_CLIENT_ID,
        "client_secret": GOOGLE_CLIENT_SECRET,
        "redirect_uri": GOOGLE_REDIRECT_URI,
        "grant_type": "authorization_code"
    }

    token_res = requests.post(token_url, data=token_data)

    if token_res.status_code != 200:
        return {
            "success": False,
            "message": "Google token exchange failed"
        }

    access_token = token_res.json()["access_token"]

    user_info = requests.get(
        "https://www.googleapis.com/oauth2/v2/userinfo",
        headers={
            "Authorization": f"Bearer {access_token}"
        }
    ).json()

    email = user_info["email"]
    full_name = user_info.get("name", "")
    username = email.split("@")[0]

    conn = get_connection()
    c = conn.cursor()

    try:
        c.execute(
            "SELECT * FROM users WHERE email=%s",
            (email,)
        )

        user = c.fetchone()

        if not user:
            c.execute("""
                INSERT INTO users (
                    username,
                    email,
                    password_hash,
                    full_name
                )
                VALUES (%s,%s,%s,%s)
                RETURNING *
            """, (
                username,
                email,
                hash_password("google_oauth"),
                full_name
            ))

            conn.commit()
            user = c.fetchone()

        token = create_token(
            user["id"],
            user["username"]
        )

        return {
            "success": True,
            "token": token,
            "user": dict(user)
        }

    except Exception as e:
        conn.rollback()
        return {
            "success": False,
            "message": str(e)
        }

    finally:
        conn.close()


# ============================================================
# Register User
# ============================================================
def register_user(
    username,
    email,
    password,
    full_name,
    income,
    budget
):

    conn = get_connection()
    c = conn.cursor()

    try:

        pw_hash = hash_password(password)

        c.execute("""
            INSERT INTO users (
                username,
                email,
                password_hash,
                full_name,
                monthly_income,
                monthly_budget
            )
            VALUES (%s,%s,%s,%s,%s,%s)
        """, (
            username,
            email,
            pw_hash,
            full_name,
            income,
            budget
        ))

        conn.commit()

        return {
            "success": True,
            "message": "Registration successful!"
        }

    except Exception as e:

        conn.rollback()
        msg = str(e).lower()

        if "username" in msg:
            return {
                "success": False,
                "message": "Username already exists."
            }

        if "email" in msg:
            return {
                "success": False,
                "message": "Email already registered."
            }

        return {
            "success": False,
            "message": str(e)
        }

    finally:
        conn.close()


# ============================================================
# Login
# ============================================================
def login_user(username, password):

    conn = get_connection()
    c = conn.cursor()

    try:

        c.execute(
            "SELECT * FROM users WHERE username=%s",
            (username,)
        )

        user = c.fetchone()

        if not user:
            return {
                "success": False,
                "message": "User not found."
            }

        if not verify_password(
            password,
            user["password_hash"]
        ):
            return {
                "success": False,
                "message": "Incorrect password."
            }

        token = create_token(
            user["id"],
            user["username"]
        )

        return {
            "success": True,
            "token": token,
            "user": dict(user)
        }

    finally:
        conn.close()


# ============================================================
# Get User
# ============================================================
def get_user_by_id(user_id):

    conn = get_connection()
    c = conn.cursor()

    try:

        c.execute(
            "SELECT * FROM users WHERE id=%s",
            (user_id,)
        )

        user = c.fetchone()

        return dict(user) if user else None

    finally:
        conn.close()


# ============================================================
# Update Profile
# ============================================================
def update_user_profile(
    user_id,
    full_name,
    email,
    income,
    budget
):

    conn = get_connection()
    c = conn.cursor()

    try:

        c.execute("""
            UPDATE users
            SET
                full_name=%s,
                email=%s,
                monthly_income=%s,
                monthly_budget=%s
            WHERE id=%s
        """, (
            full_name,
            email,
            income,
            budget,
            user_id
        ))

        conn.commit()

        return {
            "success": True
        }

    except Exception as e:

        conn.rollback()

        return {
            "success": False,
            "message": str(e)
        }

    finally:
        conn.close()

# ============================================================
# Google OAuth — called after streamlit-oauth fetches user info
# ============================================================
def google_login_or_register(user_info: dict):
    """
    Accepts the Google user_info dict returned by streamlit-oauth,
    upserts the user in the DB, returns {success, token, user}.
    """
    email     = user_info.get("email", "").strip().lower()
    full_name = user_info.get("name", "")

    if not email:
        return {"success": False, "message": "Google did not return an email."}

    base_username = email.split("@")[0].replace(".", "_").replace("-", "_")

    conn = get_connection()
    c    = conn.cursor()

    try:
        c.execute("SELECT * FROM users WHERE email = %s", (email,))
        user = c.fetchone()

        if not user:
            username = base_username
            c.execute("SELECT id FROM users WHERE username = %s", (username,))
            if c.fetchone():
                import uuid
                username = f"{base_username}_{uuid.uuid4().hex[:6]}"

            c.execute("""
                INSERT INTO users (username, email, password_hash, full_name)
                VALUES (%s, %s, %s, %s)
                RETURNING *
            """, (username, email,
                  hash_password("google_oauth_" + email), full_name))
            conn.commit()
            user = c.fetchone()

        token = create_token(user["id"], user["username"])
        return {"success": True, "token": token, "user": dict(user)}

    except Exception as e:
        conn.rollback()
        return {"success": False, "message": str(e)}

    finally:
        conn.close()
