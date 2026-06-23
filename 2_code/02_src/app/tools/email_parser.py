"""
Email parsing — turn a pasted email thread into structured CRM fields.

Reuses the agent's entity extractor (which already calls the LLM), so a full
email body is handled the same way as a short typed update. Returns the fields
needed to create a lead plus a note/next-action for activity logging.
"""

from __future__ import annotations

import re

from app.agents.extract import extract_entities


def looks_like_email(text: str) -> bool:
    """Heuristic: does this pasted text look like an email thread?"""
    t = text.lower()
    has_headers = ("from:" in t and ("subject:" in t or "to:" in t))
    has_address = bool(re.search(r"[\w.+-]+@[\w.-]+\.\w+", text))
    is_longish = len(text.splitlines()) >= 3 or len(text) > 120
    return (has_headers or has_address) and is_longish


def _sender_email(text: str) -> str | None:
    m = re.search(r"from:\s*.*?([\w.+-]+@[\w.-]+\.\w+)", text, re.IGNORECASE)
    if m:
        return m.group(1)
    m = re.search(r"[\w.+-]+@[\w.-]+\.\w+", text)
    return m.group(0) if m else None


def parse_email(email_text: str) -> dict:
    """
    Extract CRM fields from a pasted email.

    Returns a dict: contact, company, email, interest, budget, stage,
    next_action, note.
    """
    entities = extract_entities(email_text)
    return {
        "contact":     entities.get("contact"),
        "company":     entities.get("company"),
        "email":       _sender_email(email_text),
        "interest":    entities.get("interest"),
        "budget":      entities.get("budget"),
        "stage":       entities.get("stage") or "new",
        "next_action": entities.get("next_action"),
        # Keep a short snippet of the original email as the activity note.
        "note":        " ".join(email_text.split())[:400],
    }
