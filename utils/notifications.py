import os
"""
SMTP Email Alerts & SNTP Time Synchronization utilities.
"""
import smtplib
import ntplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
import time

# ─── SNTP Time Sync ──────────────────────────────────────────
NTP_SERVERS = ["pool.ntp.org", "time.google.com", "time.cloudflare.com"]

def get_synced_time():
    """Get accurate time via SNTP protocol."""
    client = ntplib.NTPClient()
    for server in NTP_SERVERS:
        try:
            response = client.request(server, version=3)
            synced = datetime.fromtimestamp(response.tx_time)
            return {
                "success": True,
                "time": synced,
                "server": server,
                "offset_ms": round(response.offset * 1000, 2)
            }
        except Exception:
            continue
    return {"success": False, "time": datetime.now(), "server": "local", "offset_ms": 0}

# ─── SMTP Email ───────────────────────────────────────────────
SMTP_CONFIG = {
    "host": "smtp.gmail.com",
    "port": 587,
    "sender": os.getenv("EMAIL_USER", ""),  # Use env variable in production
    "password": os.getenv("EMAIL_PASSWORD", "")  # Use env variable in production
}

def send_email_alert(recipient_email, subject, html_body):
    """Send HTML email via SMTP."""
    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = SMTP_CONFIG["sender"]
        msg["To"] = recipient_email
        msg.attach(MIMEText(html_body, "html"))

        with smtplib.SMTP(SMTP_CONFIG["host"], SMTP_CONFIG["port"]) as server:
            server.starttls()
            server.login(SMTP_CONFIG["sender"], SMTP_CONFIG["password"])
            server.send_message(msg)
        return {"success": True}
    except Exception as e:
        return {"success": False, "error": str(e)}

def build_overspend_email(user_name, category, spent, budget, pct):
    return f"""
    <html><body style="font-family:sans-serif;background:#f8f9fa;padding:20px">
    <div style="max-width:600px;margin:auto;background:white;border-radius:12px;overflow:hidden;box-shadow:0 4px 20px rgba(0,0,0,0.1)">
      <div style="background:linear-gradient(135deg,#e74c3c,#c0392b);padding:30px;color:white">
        <h1 style="margin:0">🚨 Budget Alert</h1>
        <p style="margin:8px 0 0;opacity:0.9">Expense Tracker Notification</p>
      </div>
      <div style="padding:30px">
        <p style="font-size:16px">Hi <strong>{user_name}</strong>,</p>
        <p>You've exceeded your <strong>{category}</strong> budget this month.</p>
        <table style="width:100%;border-collapse:collapse;margin:20px 0">
          <tr style="background:#fff5f5">
            <td style="padding:12px;border:1px solid #fee">Amount Spent</td>
            <td style="padding:12px;border:1px solid #fee;font-weight:bold;color:#e74c3c">₹{spent:,.2f}</td>
          </tr>
          <tr>
            <td style="padding:12px;border:1px solid #eee">Budget Limit</td>
            <td style="padding:12px;border:1px solid #eee">₹{budget:,.2f}</td>
          </tr>
          <tr style="background:#fff5f5">
            <td style="padding:12px;border:1px solid #fee">Overspent By</td>
            <td style="padding:12px;border:1px solid #fee;color:#e74c3c;font-weight:bold">{pct:.1f}%</td>
          </tr>
        </table>
        <p>Consider reviewing your spending habits to stay within budget.</p>
      </div>
    </div></body></html>
    """

def build_savings_email(user_name, predicted_savings, month_label):
    return f"""
    <html><body style="font-family:sans-serif;background:#f8f9fa;padding:20px">
    <div style="max-width:600px;margin:auto;background:white;border-radius:12px;overflow:hidden;box-shadow:0 4px 20px rgba(0,0,0,0.1)">
      <div style="background:linear-gradient(135deg,#27ae60,#229954);padding:30px;color:white">
        <h1 style="margin:0">💰 Savings Forecast</h1>
      </div>
      <div style="padding:30px">
        <p>Hi <strong>{user_name}</strong>,</p>
        <p>Great news! Based on your spending patterns, you're predicted to save:</p>
        <div style="text-align:center;padding:30px;background:#f0fff4;border-radius:8px;margin:20px 0">
          <div style="font-size:40px;font-weight:bold;color:#27ae60">₹{predicted_savings:,.0f}</div>
          <div style="color:#666;margin-top:8px">in {month_label}</div>
        </div>
        <p>Keep up the great financial habits! 🎉</p>
      </div>
    </div></body></html>
    """
