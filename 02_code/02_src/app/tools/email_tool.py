"""
Real email sending via SMTP (Gmail).

Safety: every real send is redirected to DEMO_RECIPIENT from .env, never to the
fake contact emails in the seed data. The intended recipient is still recorded
(in the subject prefix and the logged activity) so the demo stays realistic
without the risk of emailing real strangers.
"""

from __future__ import annotations

import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from dotenv import load_dotenv

load_dotenv()


def email_enabled() -> bool:
    return os.getenv("EMAIL_SEND_ENABLED", "false").lower() == "true"


def send_real_email(intended_to: str, subject: str, body: str) -> dict:
    """
    Send a real email via SMTP. Returns {"sent": bool, ...}.

    `intended_to` is the lead's real CRM email (for display/record only). The
    message is actually delivered to DEMO_RECIPIENT for safety.
    """
    if not email_enabled():
        return {"sent": False, "reason": "EMAIL_SEND_ENABLED is not true"}

    host = os.getenv("SMTP_HOST", "smtp.gmail.com")
    port = int(os.getenv("SMTP_PORT", "587"))
    user = os.getenv("SMTP_USER")
    # Gmail shows app passwords with spaces; strip them so login works either way.
    password = (os.getenv("SMTP_APP_PASSWORD") or "").replace(" ", "")
    demo_recipient = os.getenv("DEMO_RECIPIENT") or user

    if not user or not password:
        return {"sent": False, "reason": "SMTP_USER or SMTP_APP_PASSWORD missing in .env"}

    msg = MIMEMultipart()
    msg["From"] = user
    msg["To"] = demo_recipient
    # Make it obvious in the demo inbox who this was meant for.
    msg["Subject"] = f"[Demo → intended for {intended_to}] {subject}"
    msg.attach(MIMEText(body, "plain", "utf-8"))

    try:
        with smtplib.SMTP(host, port, timeout=20) as server:
            server.starttls()
            server.login(user, password)
            server.send_message(msg)
    except Exception as exc:  # noqa: BLE001 - report cleanly to the agent/UI
        return {"sent": False, "reason": f"smtp_error: {exc}"}

    return {"sent": True, "delivered_to": demo_recipient, "intended_to": intended_to}
