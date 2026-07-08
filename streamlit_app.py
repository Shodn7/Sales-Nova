from __future__ import annotations

import os
import time
import urllib.parse
import pandas as pd
import streamlit as st
from datetime import datetime

from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from langchain_openai import ChatOpenAI

# ── Streamlit Cloud: mirror secrets into environment variables BEFORE importing
# app modules that read them (rag_tools, database, email, etc.). Locally this is
# a no-op because values come from .env. Wrapped in try/except so it's harmless
# when no secrets file exists.
try:
    for _k in ("OPENAI_API_KEY", "DATABASE_URL", "KNOWLEDGE_DIR",
               "AUTHORIZED_MANAGER_IDS", "EMAIL_SEND_ENABLED",
               "SMTP_HOST", "SMTP_PORT", "SMTP_USER", "SMTP_APP_PASSWORD",
               "DEMO_RECIPIENT"):
        if not os.environ.get(_k) and _k in st.secrets:
            os.environ[_k] = str(st.secrets[_k])
except Exception:
    pass

from app.tools.rag_tools import (
    search_sales_knowledge,
    search_lead_qualification_knowledge,
    search_deal_management_knowledge,
    search_followup_knowledge,
    search_reporting_knowledge,
)
from app.tools.analytics_tool import run_analytical_query, format_query_result

# Native st.audio_input (Streamlit ≥1.40) — no third-party iframe, fully CSS-stylable
_VOICE_AVAILABLE = hasattr(st, "audio_input")

# ─────────────────────────────────────────────────────────────────────────────
# ICON SYSTEM — Lucide (https://lucide.dev), inline SVG, single library
# One helper, one consistent 24×24 stroke grid. No emojis anywhere in the UI.
# ─────────────────────────────────────────────────────────────────────────────
_LUCIDE = {
    "layout-dashboard": '<rect width="7" height="9" x="3" y="3" rx="1"/><rect width="7" height="5" x="14" y="3" rx="1"/><rect width="7" height="9" x="14" y="12" rx="1"/><rect width="7" height="5" x="3" y="16" rx="1"/>',
    "bot": '<path d="M12 8V4H8"/><rect width="16" height="12" x="4" y="8" rx="2"/><path d="M2 14h2"/><path d="M20 14h2"/><path d="M15 13v2"/><path d="M9 13v2"/>',
    "square-kanban": '<rect width="18" height="18" x="3" y="3" rx="2"/><path d="M8 7v7"/><path d="M12 7v4"/><path d="M16 7v9"/>',
    "users": '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/>',
    "users-round": '<path d="M18 21a8 8 0 0 0-16 0"/><circle cx="10" cy="8" r="5"/><path d="M22 20c0-3.37-2-6.5-4-8a5 5 0 0 0-.45-8.3"/>',
    "trending-up": '<polyline points="22 7 13.5 15.5 8.5 10.5 2 17"/><polyline points="16 7 22 7 22 13"/>',
    "plug": '<path d="M12 22v-5"/><path d="M9 8V2"/><path d="M15 8V2"/><path d="M18 8v5a4 4 0 0 1-4 4h-4a4 4 0 0 1-4-4V8Z"/>',
    "settings": '<path d="M12.22 2h-.44a2 2 0 0 0-2 2v.18a2 2 0 0 1-1 1.73l-.43.25a2 2 0 0 1-2 0l-.15-.08a2 2 0 0 0-2.73.73l-.22.38a2 2 0 0 0 .73 2.73l.15.1a2 2 0 0 1 1 1.72v.51a2 2 0 0 1-1 1.74l-.15.09a2 2 0 0 0-.73 2.73l.22.38a2 2 0 0 0 2.73.73l.15-.08a2 2 0 0 1 2 0l.43.25a2 2 0 0 1 1 1.73V20a2 2 0 0 0 2 2h.44a2 2 0 0 0 2-2v-.18a2 2 0 0 1 1-1.73l.43-.25a2 2 0 0 1 2 0l.15.08a2 2 0 0 0 2.73-.73l.22-.39a2 2 0 0 0-.73-2.73l-.15-.08a2 2 0 0 1-1-1.74v-.5a2 2 0 0 1 1-1.74l.15-.09a2 2 0 0 0 .73-2.73l-.22-.38a2 2 0 0 0-2.73-.73l-.15.08a2 2 0 0 1-2 0l-.43-.25a2 2 0 0 1-1-1.73V4a2 2 0 0 0-2-2z"/><circle cx="12" cy="12" r="3"/>',
    "dollar-sign": '<line x1="12" x2="12" y1="2" y2="22"/><path d="M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6"/>',
    "handshake": '<path d="m11 17 2 2a1 1 0 1 0 3-3"/><path d="m14 14 2.5 2.5a1 1 0 1 0 3-3l-3.88-3.88a3 3 0 0 0-4.24 0l-.88.88a1 1 0 1 1-3-3l2.81-2.81a5.79 5.79 0 0 1 7.06-.87l.47.28a2 2 0 0 0 1.42.25L21 4"/><path d="m21 3 1 11h-2"/><path d="M3 3 2 14l6.5 6.5a1 1 0 1 0 3-3"/><path d="M3 4h8"/>',
    "target": '<circle cx="12" cy="12" r="10"/><circle cx="12" cy="12" r="6"/><circle cx="12" cy="12" r="2"/>',
    "bar-chart-3": '<path d="M3 3v18h18"/><path d="M18 17V9"/><path d="M13 17V5"/><path d="M8 17v-3"/>',
    "line-chart": '<path d="M3 3v18h18"/><path d="m19 9-5 5-4-4-3 3"/>',
    "phone": '<path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72 12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45 12.84 12.84 0 0 0 2.81.7A2 2 0 0 1 22 16.92z"/>',
    "mail": '<rect width="20" height="16" x="2" y="4" rx="2"/><path d="m22 7-8.97 5.7a1.94 1.94 0 0 1-2.06 0L2 7"/>',
    "calendar": '<path d="M8 2v4"/><path d="M16 2v4"/><rect width="18" height="18" x="3" y="4" rx="2"/><path d="M3 10h18"/>',
    "file-text": '<path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z"/><path d="M14 2v4a2 2 0 0 0 2 2h4"/><path d="M16 13H8"/><path d="M16 17H8"/><path d="M10 9H8"/>',
    "check-circle": '<path d="M21.801 10A10 10 0 1 1 17 3.335"/><path d="m9 11 3 3L22 4"/>',
    "briefcase": '<path d="M16 20V4a2 2 0 0 0-2-2h-4a2 2 0 0 0-2 2v16"/><rect width="20" height="14" x="2" y="6" rx="2"/>',
    "monitor": '<rect width="20" height="14" x="2" y="3" rx="2"/><line x1="8" x2="16" y1="21" y2="21"/><line x1="12" x2="12" y1="17" y2="21"/>',
    "trophy": '<path d="M6 9H4.5a2.5 2.5 0 0 1 0-5H6"/><path d="M18 9h1.5a2.5 2.5 0 0 0 0-5H18"/><path d="M4 22h16"/><path d="M10 14.66V17c0 .55-.47.98-.97 1.21C7.85 18.75 7 20.24 7 22"/><path d="M14 14.66V17c0 .55.47.98.97 1.21C16.15 18.75 17 20.24 17 22"/><path d="M18 2H6v7a6 6 0 0 0 12 0V2Z"/>',
    "list-checks": '<path d="m3 17 2 2 4-4"/><path d="m3 7 2 2 4-4"/><path d="M13 6h8"/><path d="M13 12h8"/><path d="M13 18h8"/>',
    "lightbulb": '<path d="M15 14c.2-1 .7-1.7 1.5-2.5 1-.9 1.5-2.2 1.5-3.5A6 6 0 0 0 6 8c0 1 .2 2.2 1.5 3.5.7.7 1.3 1.5 1.5 2.5"/><path d="M9 18h6"/><path d="M10 22h4"/>',
    "credit-card": '<rect width="20" height="14" x="2" y="5" rx="2"/><line x1="2" x2="22" y1="10" y2="10"/>',
    "sparkles": '<path d="M9.937 15.5A2 2 0 0 0 8.5 14.063l-6.135-1.582a.5.5 0 0 1 0-.962L8.5 9.936A2 2 0 0 0 9.937 8.5l1.582-6.135a.5.5 0 0 1 .962 0L14.063 8.5A2 2 0 0 0 15.5 9.937l6.135 1.581a.5.5 0 0 1 0 .964L15.5 14.063a2 2 0 0 0-1.437 1.437l-1.582 6.135a.5.5 0 0 1-.962 0z"/><path d="M20 3v4"/><path d="M22 5h-4"/><path d="M4 17v2"/><path d="M5 18H3"/>',
    "linkedin": '<path d="M16 8a6 6 0 0 1 6 6v7h-4v-7a2 2 0 0 0-2-2 2 2 0 0 0-2 2v7h-4v-7a6 6 0 0 1 6-6z"/><rect width="4" height="12" x="2" y="9"/><circle cx="4" cy="4" r="2"/>',
    "git-merge": '<circle cx="18" cy="18" r="3"/><circle cx="6" cy="6" r="3"/><path d="M6 21V9a9 9 0 0 0 9 9"/>',
    "zap": '<path d="M4 14a1 1 0 0 1-.78-1.63l9.9-10.2a.5.5 0 0 1 .86.46l-1.92 6.02A1 1 0 0 0 13 10h7a1 1 0 0 1 .78 1.63l-9.9 10.2a.5.5 0 0 1-.86-.46l1.92-6.02A1 1 0 0 0 11 14z"/>',
    "notebook-text": '<path d="M2 6h4"/><path d="M2 10h4"/><path d="M2 14h4"/><path d="M2 18h4"/><rect width="16" height="20" x="4" y="2" rx="2"/><path d="M9.5 8h5"/><path d="M9.5 12H16"/><path d="M9.5 16H14"/>',
    "bell": '<path d="M10.268 21a2 2 0 0 0 3.464 0"/><path d="M3.262 15.326A1 1 0 0 0 4 17h16a1 1 0 0 0 .74-1.673C19.41 13.956 18 12.499 18 8A6 6 0 0 0 6 8c0 4.499-1.411 5.956-2.738 7.326"/>',
    "message-square": '<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>',
    "copy": '<rect width="14" height="14" x="8" y="8" rx="2" ry="2"/><path d="M4 16c-1.1 0-2-.9-2-2V4c0-1.1.9-2 2-2h10c1.1 0 2 .9 2 2"/>',
    "rotate-cw": '<path d="M21 12a9 9 0 1 1-9-9c2.52 0 4.93 1 6.74 2.74L21 8"/><path d="M21 3v5h-5"/>',
    "search": '<circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/>',
    "trending-down": '<polyline points="22 17 13.5 8.5 8.5 13.5 2 7"/><polyline points="16 17 22 17 22 11"/>',
    "alert-triangle": '<path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3Z"/><path d="M12 9v4"/><path d="M12 17h.01"/>',
    "clock": '<circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/>',
    "award": '<path d="m15.477 12.89 1.515 8.526a.5.5 0 0 1-.81.47l-3.58-2.687a1 1 0 0 0-1.197 0l-3.586 2.686a.5.5 0 0 1-.81-.469l1.514-8.526"/><circle cx="12" cy="8" r="6"/>',
    "arrow-up-right": '<path d="M7 7h10v10"/><path d="M7 17 17 7"/>',
    "flame": '<path d="M8.5 14.5A2.5 2.5 0 0 0 11 12c0-1.38-.5-2-1-3-1.072-2.143-.224-4.054 2-6 .5 2.5 2 4.9 4 6.5 2 1.6 3 3.5 3 5.5a7 7 0 1 1-14 0c0-1.153.433-2.294 1-3a2.5 2.5 0 0 0 2.5 2.5z"/>',
    "users-2": '<path d="M14 19a6 6 0 0 0-12 0"/><circle cx="8" cy="9" r="4"/><path d="M22 19a6 6 0 0 0-6-6 4 4 0 1 0 0-8"/>',
    "circle-user": '<circle cx="12" cy="12" r="10"/><circle cx="12" cy="10" r="3"/><path d="M7 20.662V19a2 2 0 0 1 2-2h6a2 2 0 0 1 2 2v1.662"/>',
    "loader-2": '<path d="M21 12a9 9 0 1 1-6.219-8.56"/>',
    "check-check": '<path d="M18 6 7 17l-5-5"/><path d="m22 10-7.5 7.5L13 16"/>',
    "send": '<path d="M14.536 21.686a.5.5 0 0 0 .937-.024l6.5-19a.496.496 0 0 0-.635-.635l-19 6.5a.5.5 0 0 0-.024.937l7.93 3.18a2 2 0 0 1 1.112 1.11z"/><path d="m21.854 2.147-10.94 10.939"/>',
}

def icon(name: str, size: int = 16, cls: str = "", stroke: str = "currentColor", sw: float = 2) -> str:
    """Return an inline Lucide SVG string. Single, consistent icon system."""
    inner = _LUCIDE.get(name, "")
    return (
        f'<svg class="lucide {cls}" width="{size}" height="{size}" viewBox="0 0 24 24" '
        f'fill="none" stroke="{stroke}" stroke-width="{sw}" stroke-linecap="round" '
        f'stroke-linejoin="round" style="vertical-align:middle;flex-shrink:0">{inner}</svg>'
    )

# ─────────────────────────────────────────────────────────────────────────────
# INIT
# ─────────────────────────────────────────────────────────────────────────────
load_dotenv()
DATABASE_URL = os.getenv("DATABASE_URL")

_FAVICON = os.path.join(os.path.dirname(__file__), "assets", "favicon.svg")
st.set_page_config(
    page_title="SalesNova · AI CRM",
    page_icon=_FAVICON if os.path.exists(_FAVICON) else None,
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─────────────────────────────────────────────────────────────────────────────
# DESIGN SYSTEM
# ─────────────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');

/* ── Reset & tokens ───────────────────────────────────── */
*, *::before, *::after { box-sizing: border-box; }

:root {
  --bg:      #070d1f;
  --surf:    #0c1528;
  --surf2:   #101c35;
  --border:  rgba(255,255,255,.06);
  --pink:    #f472b6;
  --pink-d:  rgba(244,114,182,.12);
  --pink-g:  linear-gradient(135deg,#f472b6,#be185d);
  --sky:     #38bdf8;
  --text:    #e2e8f0;
  --muted:   #0xFF9E9E9E;
  --dim:     #64748b;
  --r:       12px;
  --r-sm:    8px;
  --r-lg:    16px;
  --ease:    cubic-bezier(.4,0,.2,1);
}

/* ── App shell ────────────────────────────────────────── */
.stApp { background: var(--bg) !important; color: var(--text); font-family: 'Inter', sans-serif !important; }
.block-container { padding: 0 2rem 2rem !important; max-width: 100% !important; }
#MainMenu, footer { visibility: hidden; }

/* Hide header bar entirely — we provide our own sidebar toggle */
header[data-testid="stHeader"] {
    background: transparent !important;
    border-bottom: none !important;
    height: 0 !important;
    overflow: visible !important;
}
header[data-testid="stHeader"] > div > div { visibility: hidden; }

/* ── Sidebar restore button — fixed pill on the left edge ──
   Streamlit 1.58 renamed the collapsed expand control to
   [data-testid="stExpandSidebarButton"]. It only appears when
   the sidebar is collapsed, which is exactly when we want the
   pill, so we restyle it into an always-visible left-edge tab.
   (Older builds used "collapsedControl" — kept as a fallback.) */
[data-testid="stExpandSidebarButton"],
[data-testid="collapsedControl"] {
    visibility: visible !important;
    position: fixed !important;
    left: 0 !important;
    top: 50% !important;
    transform: translateY(-50%) !important;
    width: 30px !important;
    height: 56px !important;
    background: linear-gradient(180deg, #f472b6 0%, #be185d 100%) !important;
    border: none !important;
    border-radius: 0 12px 12px 0 !important;
    cursor: pointer !important;
    z-index: 999999 !important;
    display: flex !important;
    align-items: center !important;
    justify-content: center !important;
    box-shadow: 3px 0 16px rgba(244,114,182,.45) !important;
    transition: width .2s ease, box-shadow .2s ease !important;
    padding: 0 !important;
    margin: 0 !important;
    opacity: 1 !important;
}
[data-testid="stExpandSidebarButton"]:hover,
[data-testid="collapsedControl"]:hover {
    width: 38px !important;
    box-shadow: 4px 0 24px rgba(244,114,182,.65) !important;
}
/* Force a chevron icon + label so the tab is unmistakable */
[data-testid="stExpandSidebarButton"] button,
[data-testid="stExpandSidebarButton"] {
    background: transparent !important;
    border: none !important;
    width: 100% !important;
    height: 100% !important;
}
[data-testid="stExpandSidebarButton"] svg,
[data-testid="collapsedControl"] svg {
    width: 18px !important;
    height: 18px !important;
    stroke: #fff !important;
    fill: #fff !important;
    stroke-width: 2.5 !important;
    color: #fff !important;
}
/* NOTE: no pulse/animation pseudo-element here on purpose.
   A looping box-shadow halo read as a translucent "moving layer"
   bleeding over the page content when the sidebar was collapsed.
   The static pink pill is affordance enough. */

/* ── Sidebar ──────────────────────────────────────────── */
section[data-testid="stSidebar"] {
    background: #060c1d !important;
    border-right: 1px solid var(--border) !important;
    padding-top: 0 !important;
}
section[data-testid="stSidebar"] > div,
section[data-testid="stSidebar"] > div > div {
    background: #060c1d !important;
    padding-top: 0 !important;
}

/* ── No overlay / blur / dim over main content ────────────
   The main content area must never be obscured. Strip any
   filter, blur, dim, or stray scrim — whether from Streamlit
   or our own CSS — and keep it fully interactive. */
[data-testid="stAppViewContainer"],
[data-testid="stMain"],
[data-testid="stMainBlockContainer"],
.block-container {
    filter: none !important;
    backdrop-filter: none !important;
    -webkit-backdrop-filter: none !important;
    opacity: 1 !important;
    pointer-events: auto !important;
}

/* When collapsed (aria-expanded="false"), the sidebar must not
   bleed onto, dim, or capture clicks over the page. Streamlit
   already slides it off-canvas; this guarantees no leftover
   border/shadow strip and no click-blocking. */
section[data-testid="stSidebar"][aria-expanded="false"] {
    border-right: none !important;
    box-shadow: none !important;
    pointer-events: none !important;
}
/* The restore pill is the one collapsed-state element that must
   stay clickable. */
[data-testid="stExpandSidebarButton"] { pointer-events: auto !important; }

/* Logo block */
.sb-brand {
    padding: 28px 20px 20px;
    border-bottom: 1px solid var(--border);
    margin-bottom: 6px;
}
.sb-wordmark {
    display: flex;
    align-items: center;
    gap: 9px;
    font-size: 28px;
    font-weight: 800;
    letter-spacing: -0.8px;
    line-height: 1.15;
}
.sb-wordmark span {
    background: linear-gradient(135deg, #f472b6 20%, #38bdf8 80%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
}
.sb-tagline {
    font-size: 10.5px;
    color: var(--muted);
    margin-top: 3px;
    letter-spacing: 0.04em;
    font-weight: 500;
}

/* Refresh-data anchor in the sidebar */
.sb-refresh {
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 8px;
    margin: 10px 12px 0;
    padding: 9px;
    border: 1px solid var(--border);
    border-radius: 8px;
    color: #9e9e9e;
    font-size: 12.5px;
    font-weight: 600;
    text-decoration: none;
    transition: border-color .15s var(--ease), color .15s var(--ease);
}
.sb-refresh:hover { border-color: var(--pink); color: #f472b6; }
.sb-refresh:hover .lucide { stroke: #f472b6; }

/* Nav section label */
.sb-section {
    padding: 16px 20px 4px;
    font-size: 9.5px;
    font-weight: 700;
    letter-spacing: 0.12em;
    text-transform: uppercase;
    color: #9e9e9e !important;
}

/* Nav radio → full-width nav list (Linear / HubSpot style) */
section[data-testid="stSidebar"] .stRadio { margin: 0 !important; }
section[data-testid="stSidebar"] .stRadio > label { display: none !important; }
section[data-testid="stSidebar"] .stRadio > div {
    display: flex !important;
    flex-direction: column !important;
    gap: 2px !important;
    padding: 4px 8px !important;  /* small outer gutter only */
    width: 100% !important;
    box-sizing: border-box !important;
}
section[data-testid="stSidebar"] .stRadio > div > label {
    display: flex !important;
    align-items: center !important;
    gap: 11px !important;
    /* full width row — pill effect comes from border-radius on the row itself */
    width: 100% !important;
    box-sizing: border-box !important;
    padding: 9px 14px !important;
    border-radius: 7px !important;
    cursor: pointer !important;
    color: #9e9e9e !important;
    font-size: 13.5px !important;
    font-weight: 500 !important;
    transition: background .15s, color .15s !important;
    border: none !important;
    position: relative !important;
    white-space: nowrap !important;
    overflow: hidden !important;
    text-overflow: ellipsis !important;
}
/* Lucide icon (background-image set per nth-of-type in Python) */
section[data-testid="stSidebar"] .stRadio > div > label::before {
    content: "" !important;
    width: 18px !important;
    height: 18px !important;
    flex-shrink: 0 !important;
    background-repeat: no-repeat !important;
    background-position: center !important;
    background-size: contain !important;
}
/* hide the radio circle widget */
section[data-testid="stSidebar"] .stRadio > div > label > div:first-child {
    display: none !important;
}
section[data-testid="stSidebar"] .stRadio > div > label:hover {
    background: rgba(244,114,182,.08) !important;
    color: #f0f4ff !important;
}
/* active row — full-width highlight + left accent (inset shadow, so the
   ::before pseudo stays free for the icon) */
section[data-testid="stSidebar"] .stRadio > div > label[data-checked="true"],
section[data-testid="stSidebar"] .stRadio > div > label[aria-checked="true"] {
    background: rgba(244,114,182,.14) !important;
    color: #f8faff !important;
    font-weight: 600 !important;
    box-shadow: inset 3px 0 0 var(--pink) !important;
}
section[data-testid="stSidebar"] .stRadio input { display: none !important; }
section[data-testid="stSidebar"] .stRadio p {
    color: inherit !important;
    font-size: inherit !important;
    font-weight: inherit !important;
    margin: 0 !important;
}

/* Sidebar footer */
.sb-footer {
    padding: 14px 20px 20px;
    border-top: 1px solid var(--border);
    margin-top: 12px;
}
.sb-online {
    display: flex;
    align-items: center;
    gap: 7px;
    font-size: 11.5px;
    color: var(--muted);
    font-weight: 500;
}
.sb-online-dot {
    width: 7px; height: 7px;
    border-radius: 50%;
    background: #22c55e;
    box-shadow: 0 0 0 2px rgba(34,197,94,.25);
    flex-shrink: 0;
    animation: blink 2.4s ease-in-out infinite;
}
@keyframes blink { 0%,100%{opacity:1} 50%{opacity:.4} }

/* Sidebar button */
section[data-testid="stSidebar"] .stButton button {
    background: rgba(244,114,182,.07) !important;
    border: 1px solid rgba(244,114,182,.15) !important;
    color: #f9a8d4 !important;
    border-radius: var(--r-sm) !important;
    font-size: 12.5px !important;
    font-weight: 500 !important;
    font-family: 'Inter', sans-serif !important;
    transition: all .15s !important;
    box-shadow: none !important;
}
section[data-testid="stSidebar"] .stButton button:hover {
    background: rgba(244,114,182,.14) !important;
    border-color: rgba(244,114,182,.3) !important;
    color: #fff !important;
}

/* ── Page header ──────────────────────────────────────── */
.page-hdr {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    padding: 20px 0 20px;
    margin-bottom: 24px;
    border-bottom: 1px solid var(--border);
}
.page-hdr-lead { display: flex; align-items: center; gap: 14px; }
.page-hdr-ico {
    width: 44px; height: 44px; border-radius: 12px; flex-shrink: 0;
    display: flex; align-items: center; justify-content: center;
    background: rgba(244,114,182,.12);
    border: 1px solid rgba(244,114,182,.22);
}
.page-hdr-left h1 {
    font-size: 24px;
    font-weight: 800;
    color: #f0f4ff;
    letter-spacing: -0.6px;
    margin: 0;
}
.page-hdr-left p {
    font-size: 13px;
    color: var(--muted);
    margin: 4px 0 0;
}
.badge-live {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 6px 14px;
    border-radius: 20px;
    background: rgba(34,197,94,.09);
    border: 1px solid rgba(34,197,94,.2);
    font-size: 11.5px;
    font-weight: 600;
    color: #4ade80;
    white-space: nowrap;
}
.badge-live-dot {
    width: 6px; height: 6px;
    border-radius: 50%;
    background: #22c55e;
    box-shadow: 0 0 0 2px rgba(34,197,94,.3);
    animation: blink 2.4s ease-in-out infinite;
}

/* ── Cards ────────────────────────────────────────────── */
.card {
    position: relative;
    background: var(--surf);
    border: 1px solid var(--border);
    border-radius: var(--r-lg);
    padding: 22px;
    overflow: hidden;
    transition: box-shadow .2s var(--ease), transform .2s var(--ease);
}
.card:hover { box-shadow: 0 4px 24px rgba(0,0,0,.4); transform: translateY(-1px); }
.card::after {
    content: '';
    position: absolute;
    inset: 0 0 auto 0;
    height: 1px;
    background: linear-gradient(90deg, rgba(244,114,182,.4), rgba(56,189,248,.3), transparent);
}
.card-title {
    font-size: 13px;
    font-weight: 700;
    color: #f0f4ff;
    margin-bottom: 16px;
    display: flex;
    align-items: center;
    gap: 8px;
}
.card-title-icon {
    width: 28px; height: 28px;
    border-radius: 7px;
    background: var(--pink-d);
    display: flex; align-items: center; justify-content: center;
    font-size: 14px;
    flex-shrink: 0;
}

/* ── KPI grid ─────────────────────────────────────────── */
.kpi-grid {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 14px;
    margin-bottom: 22px;
}
.kpi-card {
    position: relative;
    background: var(--surf);
    border: 1px solid var(--border);
    border-radius: var(--r-lg);
    padding: 20px 20px 16px;
    overflow: hidden;
    transition: transform .2s var(--ease), box-shadow .2s var(--ease);
}
.kpi-card:hover { transform: translateY(-2px); box-shadow: 0 8px 28px rgba(0,0,0,.35); }
.kpi-card::after {
    content: '';
    position: absolute;
    inset: 0 0 auto 0;
    height: 2px;
    opacity: .7;
}
.kpi-card:nth-child(odd)::after  { background: linear-gradient(90deg,#f472b6,#be185d); }
.kpi-card:nth-child(even)::after { background: linear-gradient(90deg,#38bdf8,#0284c7); }
.kpi-icon-wrap {
    width: 36px; height: 36px;
    border-radius: 10px;
    background: var(--pink-d);
    display: flex; align-items: center; justify-content: center;
    font-size: 17px;
    margin-bottom: 12px;
}
.kpi-label {
    font-size: 11px;
    font-weight: 600;
    color: var(--muted);
    text-transform: uppercase;
    letter-spacing: .07em;
    margin-bottom: 5px;
}
.kpi-value {
    font-size: 26px;
    font-weight: 800;
    color: var(--pink);
    letter-spacing: -1px;
    line-height: 1;
}
.kpi-delta {
    font-size: 11px;
    color: var(--sky);
    margin-top: 5px;
    font-weight: 500;
}

/* ══════════════════════════════════════════════════════════
   DASHBOARD 2.0 — enterprise SaaS redesign
   ══════════════════════════════════════════════════════════ */

/* Executive metric strip — borderless, divider-separated (Stripe-style) */
.exec-strip {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    background: linear-gradient(180deg, rgba(255,255,255,.025), rgba(255,255,255,.005));
    border: 1px solid var(--border);
    border-radius: var(--r-lg);
    padding: 6px 0;
    margin-bottom: 18px;
}
.exec-cell {
    padding: 18px 24px;
    border-left: 1px solid rgba(255,255,255,.05);
    display: flex;
    flex-direction: column;
    gap: 7px;
}
.exec-cell:first-child { border-left: none; }
.exec-top { display: flex; align-items: center; gap: 8px; }
.exec-ico {
    width: 30px; height: 30px; border-radius: 9px;
    display: flex; align-items: center; justify-content: center;
    font-size: 15px; flex-shrink: 0;
}
.exec-ico.pink { background: rgba(244,114,182,.13); }
.exec-ico.sky  { background: rgba(56,189,248,.13); }
.exec-ico.grn  { background: rgba(52,211,153,.13); }
.exec-ico.vio  { background: rgba(167,139,250,.13); }
.exec-label {
    font-size: 11px; font-weight: 600; color: #94a3b8;
    text-transform: uppercase; letter-spacing: .06em;
}
.exec-value {
    font-size: 30px; font-weight: 800; color: #f1f5f9;
    letter-spacing: -1.2px; line-height: 1;
    font-variant-numeric: tabular-nums;
}
.exec-delta { font-size: 12px; font-weight: 600; display: flex; align-items: center; gap: 4px; }
.exec-delta.up   { color: #34d399; }
.exec-delta.down { color: #fb7185; }
.exec-delta .muted { color: #64748b; font-weight: 500; }

/* Section grid — 2 columns, premium spacing */
.dash-grid {
    display: grid;
    grid-template-columns: 1.55fr 1fr;
    gap: 18px;
    margin-bottom: 18px;
}

/* Panel — replaces the old generic .card (no heavy border / shadow) */
.panel {
    position: relative;
    background: var(--surf);
    border: 1px solid rgba(255,255,255,.05);
    border-radius: var(--r-lg);
    padding: 24px;
    overflow: hidden;
}
.panel-head {
    display: flex; align-items: flex-start; justify-content: space-between;
    margin-bottom: 18px;
}
.panel-eyebrow {
    font-size: 11px; font-weight: 600; color: #94a3b8;
    text-transform: uppercase; letter-spacing: .07em;
}
.panel-sub { font-size: 11.5px; color: #64748b; margin-top: 3px; }
.panel-tag {
    font-size: 10.5px; font-weight: 600; padding: 4px 9px; border-radius: 999px;
    background: rgba(56,189,248,.1); color: #7dd3fc;
}

/* Revenue Trend — executive KPI hero */
.rev-figure {
    font-size: 42px; font-weight: 800; color: #f8fafc;
    letter-spacing: -2px; line-height: 1; font-variant-numeric: tabular-nums;
}
.rev-meta { display: flex; align-items: center; gap: 12px; margin-top: 10px; }
.growth-pill {
    display: inline-flex; align-items: center; gap: 5px;
    font-size: 12.5px; font-weight: 700;
    padding: 5px 11px; border-radius: 999px;
    background: rgba(52,211,153,.13); color: #34d399;
}
.rev-caption { font-size: 12px; color: #64748b; }
.rev-chart { margin-top: 22px; }
.rev-chart svg { display: block; width: 100%; height: auto; }
.rev-legend { display: flex; gap: 18px; margin-top: 12px; }
.rev-legend span { font-size: 11px; color: #94a3b8; display: flex; align-items: center; gap: 6px; }
.rev-legend i { width: 18px; height: 3px; border-radius: 2px; display: inline-block; }

/* Pipeline funnel */
.funnel { display: flex; flex-direction: column; gap: 16px; }
.funnel-row { display: flex; flex-direction: column; gap: 7px; }
.funnel-meta { display: flex; align-items: center; justify-content: space-between; }
.funnel-name { font-size: 12.5px; font-weight: 600; color: #cbd5e1; display: flex; align-items: center; gap: 8px; }
.funnel-dot { width: 8px; height: 8px; border-radius: 3px; flex-shrink: 0; }
.funnel-count { font-size: 12.5px; font-weight: 700; color: #f1f5f9; font-variant-numeric: tabular-nums; }
.funnel-count small { color: #64748b; font-weight: 500; margin-left: 6px; }
.funnel-track { height: 8px; border-radius: 999px; background: rgba(255,255,255,.04); overflow: hidden; }
.funnel-fill { height: 100%; border-radius: 999px; transition: width .6s var(--ease); }

/* Activity feed — timeline */
.feed { position: relative; display: flex; flex-direction: column; }
.feed-item {
    position: relative; display: flex; gap: 14px;
    padding: 13px 0; border-bottom: 1px solid rgba(255,255,255,.04);
}
.feed-item:last-child { border-bottom: none; }
.feed-avatar {
    width: 36px; height: 36px; border-radius: 10px; flex-shrink: 0;
    display: flex; align-items: center; justify-content: center;
    font-size: 12.5px; font-weight: 700; color: #fff;
    position: relative;
}
.feed-badge {
    position: absolute; right: -3px; bottom: -3px;
    width: 16px; height: 16px; border-radius: 50%;
    display: flex; align-items: center; justify-content: center;
    font-size: 9px; background: var(--surf); border: 2px solid var(--surf);
}
.feed-body { flex: 1; min-width: 0; }
.feed-line { font-size: 12.5px; color: #cbd5e1; line-height: 1.5; }
.feed-line b { color: #f1f5f9; font-weight: 700; }
.feed-line .type { color: #7dd3fc; font-weight: 600; }
.feed-time { font-size: 10.5px; color: #64748b; margin-top: 3px; }

@media (max-width: 1100px) {
    .dash-grid { grid-template-columns: 1fr; }
    .exec-strip { grid-template-columns: repeat(2, 1fr); }
    .exec-cell:nth-child(3) { border-left: none; }
}

/* ── Sales Pipeline Kanban ────────────────────────────── */
.kb-board {
    display: grid !important;
    grid-template-columns: repeat(5, 1fr) !important;
    gap: 14px !important;
    margin-top: 8px !important;
    width: 100% !important;
}
.kb-col2 {
    display: flex !important;
    flex-direction: column !important;
    gap: 10px !important;
    min-width: 0 !important;
}
.kb-stage-hdr {
    background: var(--surf2);
    border: 1px solid var(--border);
    border-radius: var(--r);
    padding: 16px 14px 14px;
}
.kb-stage-label {
    font-size: 10px;
    font-weight: 700;
    letter-spacing: .1em;
    color: var(--muted);
    text-transform: uppercase;
    margin-bottom: 6px;
}
.kb-stage-val {
    font-size: 20px;
    font-weight: 800;
    color: var(--pink);
    line-height: 1.1;
}
.kb-stage-sub {
    font-size: 11.5px;
    color: var(--muted);
    margin-top: 4px;
}
.kb-card2 {
    background: var(--surf2);
    border: 1px solid var(--border);
    border-radius: var(--r);
    padding: 14px;
    transition: border-color .15s, transform .15s;
}
.kb-card2:hover {
    border-color: rgba(244,114,182,.3);
    transform: translateY(-1px);
}
.kb-card-company { font-size: 13px; font-weight: 700; color: var(--text); margin-bottom: 2px; }
.kb-card-value   { font-size: 16px; font-weight: 800; color: var(--pink); margin-bottom: 4px; }
.kb-card-meta    { font-size: 11px; color: var(--muted); margin-bottom: 8px; }
.kb-prob-bar     { height: 4px; background: rgba(255,255,255,.07); border-radius: 4px; overflow: hidden; margin-bottom: 5px; }
.kb-prob-fill    { height: 100%; border-radius: 4px; }
.kb-prob-label   { font-size: 10.5px; color: var(--muted); }
.kb-closed-badge { font-size: 11px; color: #34d399; font-weight: 600; display: inline-flex; align-items: center; gap: 5px; }
.kb-empty        { font-size: 11.5px; color: var(--dim); text-align: center; padding: 20px 0; }

/* ── Tables ───────────────────────────────────────────── */
.sn-table { width: 100%; border-collapse: collapse; }
.sn-table th {
    font-size: 10px; font-weight: 700; color: var(--dim);
    text-transform: uppercase; letter-spacing: .08em;
    padding: 9px 14px; border-bottom: 1px solid var(--border); text-align: left;
}
.sn-table td {
    padding: 11px 14px; font-size: 12.5px; color: #94a3b8;
    border-bottom: 1px solid rgba(255,255,255,.03);
}
.sn-table tr:hover td { background: rgba(244,114,182,.03); color: #e2e8f0; }
.sn-table td:first-child { color: #e2e8f0; }

/* score bar */
.score-wrap { display:flex; align-items:center; gap:8px; }
.score-bar  { width:72px; height:4px; background:rgba(255,255,255,.06); border-radius:3px; overflow:hidden; }
.score-fill { height:100%; background: linear-gradient(90deg,var(--sky),var(--pink)); border-radius:3px; }
.score-num  { font-size:11.5px; font-weight:700; color:var(--pink); }

/* badges */
.bdg {
    display:inline-block; padding:2px 10px; border-radius:20px;
    font-size:10.5px; font-weight:600; letter-spacing:.03em;
}
.bdg-pink  { background:rgba(244,114,182,.13); color:#f9a8d4; border:1px solid rgba(244,114,182,.22); }
.bdg-sky   { background:rgba(56,189,248,.1);   color:#7dd3fc; border:1px solid rgba(56,189,248,.2); }
.bdg-amber { background:rgba(251,146,60,.1);   color:#fdba74; border:1px solid rgba(251,146,60,.2); }
.bdg-green { background:rgba(34,197,94,.1);    color:#86efac; border:1px solid rgba(34,197,94,.2); }

/* avatar */
.av {
    display:inline-flex; align-items:center; justify-content:center;
    width:28px; height:28px; border-radius:50%;
    background: linear-gradient(135deg,#f472b6,#38bdf8);
    font-size:11px; font-weight:700; color:#fff;
    margin-right:9px; flex-shrink:0; vertical-align:middle;
}

/* quota bar */
.q-bar  { height:5px; background:rgba(255,255,255,.06); border-radius:3px; overflow:hidden; width:90px; }
.q-fill { height:100%; background:linear-gradient(90deg,var(--sky),var(--pink)); border-radius:3px; }

/* ══════════════════════════════════════════════════════════
   TEAM PERFORMANCE — executive dashboard
   ══════════════════════════════════════════════════════════ */

/* Top-performer hero banner */
.tp-hero {
    position: relative;
    display: flex;
    align-items: center;
    gap: 26px;
    padding: 26px 28px;
    border-radius: var(--r-lg);
    background:
        radial-gradient(900px 200px at 0% 0%, rgba(244,114,182,.16), transparent 60%),
        linear-gradient(135deg, #111c35 0%, #0c1528 100%);
    background-color: var(--surf);
    border: 1px solid rgba(244,114,182,.18);
    overflow: hidden;
    margin-bottom: 18px;
}
.tp-hero::after {
    content: "";
    position: absolute; inset: 0 0 auto 0; height: 2px;
    background: linear-gradient(90deg, #f472b6, #38bdf8, transparent);
}
.tp-eyebrow {
    display: inline-flex; align-items: center; gap: 7px;
    font-size: 10.5px; font-weight: 700; letter-spacing: .08em; text-transform: uppercase;
    color: #f9a8d4; margin-bottom: 10px;
}
.tp-avatar {
    width: 84px; height: 84px; border-radius: 22px; flex-shrink: 0;
    display: flex; align-items: center; justify-content: center;
    font-size: 28px; font-weight: 800; color: #fff;
    box-shadow: 0 10px 30px rgba(244,114,182,.35);
}
.tp-name { font-size: 26px; font-weight: 800; color: #f8fafc; letter-spacing: -.6px; line-height: 1.1; }
.tp-sub  { font-size: 12.5px; color: #94a3b8; margin-top: 3px; }
.tp-stats { display: flex; gap: 34px; margin-left: auto; padding-left: 24px; }
.tp-stat-label { font-size: 10.5px; font-weight: 600; letter-spacing: .06em; text-transform: uppercase; color: #94a3b8; }
.tp-stat-value { font-size: 24px; font-weight: 800; color: #f1f5f9; letter-spacing: -.5px; line-height: 1; margin-top: 6px; font-variant-numeric: tabular-nums; }
.tp-stat-value.pink { color: #f472b6; }
.tp-stat-sub { font-size: 11px; color: #64748b; margin-top: 4px; display:flex; align-items:center; gap:4px; }
.tp-badge {
    display: inline-flex; align-items: center; gap: 6px;
    margin-top: 12px; padding: 5px 12px; border-radius: 999px;
    background: linear-gradient(135deg, rgba(251,191,36,.16), rgba(244,114,182,.16));
    border: 1px solid rgba(251,191,36,.3);
    font-size: 11.5px; font-weight: 700; color: #fcd34d;
}

/* two-column: leaderboard + AI insights */
.team-grid { display: grid; grid-template-columns: 1.65fr 1fr; gap: 18px; }
@media (max-width: 1100px) { .team-grid { grid-template-columns: 1fr; } }

/* Leaderboard */
.lb-table { width: 100%; border-collapse: collapse; }
.lb-table th {
    text-align: left; font-size: 10px; font-weight: 700; letter-spacing: .07em;
    text-transform: uppercase; color: #64748b; padding: 0 14px 12px; border-bottom: 1px solid var(--border);
}
.lb-table th.num, .lb-table td.num { text-align: right; }
.lb-row td { padding: 13px 14px; border-bottom: 1px solid rgba(255,255,255,.04); font-size: 13px; vertical-align: middle; }
.lb-row:last-child td { border-bottom: none; }
.lb-row:hover td { background: rgba(244,114,182,.03); }
.lb-rank {
    width: 26px; height: 26px; border-radius: 8px; flex-shrink: 0;
    display: inline-flex; align-items: center; justify-content: center;
    font-size: 12px; font-weight: 800; color: #94a3b8; background: rgba(255,255,255,.05);
}
.lb-rank.g1 { background: linear-gradient(135deg,#fde047,#f59e0b); color:#3b2606; }
.lb-rank.g2 { background: linear-gradient(135deg,#e2e8f0,#94a3b8); color:#1e293b; }
.lb-rank.g3 { background: linear-gradient(135deg,#fcd34d,#b45309); color:#3b2606; }
.lb-person { display: flex; align-items: center; gap: 11px; }
.lb-av { width: 34px; height: 34px; border-radius: 10px; flex-shrink: 0;
    display: flex; align-items: center; justify-content: center; font-size: 12px; font-weight: 700; color: #fff; }
.lb-name { font-weight: 700; color: #f1f5f9; }
.lb-seg  { font-size: 10.5px; color: #64748b; margin-top: 1px; }
.lb-rev  { color: #f472b6; font-weight: 700; font-variant-numeric: tabular-nums; }
.lb-num  { color: #cbd5e1; font-weight: 600; font-variant-numeric: tabular-nums; }
.lb-contrib { display: flex; align-items: center; gap: 9px; justify-content: flex-end; }
.lb-track { width: 70px; height: 6px; border-radius: 999px; background: rgba(255,255,255,.06); overflow: hidden; }
.lb-fill  { height: 100%; border-radius: 999px; background: linear-gradient(90deg,#38bdf8,#f472b6); }
.trend { display: inline-flex; align-items: center; gap: 4px; font-size: 12px; font-weight: 700; font-variant-numeric: tabular-nums; }
.trend.up   { color: #34d399; }
.trend.down { color: #fb7185; }

/* AI insights panel */
.ai-panel { background: var(--surf); border: 1px solid rgba(255,255,255,.05); border-radius: var(--r-lg); padding: 20px; }
.ai-head { display: flex; align-items: center; gap: 10px; margin-bottom: 4px; }
.ai-badge {
    width: 30px; height: 30px; border-radius: 9px; flex-shrink: 0;
    display: flex; align-items: center; justify-content: center;
    background: linear-gradient(135deg, rgba(244,114,182,.18), rgba(56,189,248,.18));
}
.ai-title { font-size: 14px; font-weight: 700; color: #f1f5f9; }
.ai-by { font-size: 10.5px; color: #64748b; margin: 2px 0 16px 40px; }
.ai-insight { display: flex; gap: 12px; padding: 12px 0; border-bottom: 1px solid rgba(255,255,255,.04); }
.ai-insight:last-child { border-bottom: none; }
.ai-ico { width: 30px; height: 30px; border-radius: 9px; flex-shrink: 0; display: flex; align-items: center; justify-content: center; }
.ai-ico.up   { background: rgba(52,211,153,.13); }
.ai-ico.risk { background: rgba(251,146,60,.13); }
.ai-ico.action { background: rgba(56,189,248,.13); }
.ai-ico.info { background: rgba(167,139,250,.13); }
.ai-itext { flex: 1; min-width: 0; }
.ai-ititle { font-size: 12.5px; font-weight: 700; color: #e2e8f0; margin-bottom: 3px; }
.ai-ibody { font-size: 12px; color: #94a3b8; line-height: 1.55; }
.ai-ibody b { color: #f1f5f9; font-weight: 700; }

/* ══════════════════════════════════════════════════════════
   ANALYTICS — AI decision intelligence
   ══════════════════════════════════════════════════════════ */
.sec-label {
    font-size: 11px; font-weight: 700; letter-spacing: .08em; text-transform: uppercase;
    color: #64748b; margin: 22px 0 12px;
}
.sec-label:first-of-type { margin-top: 4px; }

/* 1. AI summary header — 3 key insights */
.intel-summary { display: grid; grid-template-columns: repeat(3, 1fr); gap: 14px; margin-bottom: 6px; }
.intel-sum-card {
    display: flex; align-items: center; gap: 14px; padding: 18px 20px;
    background: linear-gradient(135deg, rgba(244,114,182,.08), rgba(56,189,248,.05));
    border: 1px solid rgba(244,114,182,.18); border-radius: var(--r-lg);
}
.intel-sum-big { font-size: 19px; font-weight: 800; color: #f8fafc; letter-spacing: -.4px; line-height: 1.1; }
.intel-sum-sub { font-size: 11.5px; color: #94a3b8; margin-top: 3px; }

/* 2. Insight cards */
.ins-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; }
@media (max-width: 1000px) { .ins-grid { grid-template-columns: 1fr; } }
.ins-card {
    background: var(--surf); border: 1px solid rgba(255,255,255,.05);
    border-left: 3px solid #64748b; border-radius: var(--r); padding: 18px 20px;
}
.ins-card.up   { border-left-color: #34d399; }
.ins-card.risk { border-left-color: #fb923c; }
.ins-card.action { border-left-color: #38bdf8; }
.ins-card.info { border-left-color: #a78bfa; }
.ins-head { display: flex; align-items: flex-start; gap: 11px; margin-bottom: 12px; }
.ins-ico { width: 32px; height: 32px; border-radius: 9px; flex-shrink: 0; display: flex; align-items: center; justify-content: center; }
.ins-ico.up { background: rgba(52,211,153,.13); } .ins-ico.risk { background: rgba(251,146,60,.13); }
.ins-ico.action { background: rgba(56,189,248,.13); } .ins-ico.info { background: rgba(167,139,250,.13); }
.ins-obs { font-size: 14px; font-weight: 700; color: #f1f5f9; line-height: 1.35; }
.ins-row { display: flex; gap: 9px; font-size: 12px; color: #94a3b8; line-height: 1.55; margin-top: 8px; }
.ins-tag {
    flex-shrink: 0; font-size: 9.5px; font-weight: 700; letter-spacing: .05em; text-transform: uppercase;
    color: #64748b; background: rgba(255,255,255,.05); padding: 2px 7px; border-radius: 5px; height: fit-content; margin-top: 1px;
}
.ins-tag.act { color: #7dd3fc; background: rgba(56,189,248,.1); }

/* 3. Predictive */
.pred-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; margin-bottom: 18px; }
.pred-card { background: rgba(255,255,255,.02); border: 1px solid var(--border); border-radius: var(--r); padding: 14px 16px; }
.pred-label { font-size: 10.5px; font-weight: 600; letter-spacing: .04em; text-transform: uppercase; color: #94a3b8; }
.pred-val { font-size: 22px; font-weight: 800; color: #38bdf8; letter-spacing: -.5px; margin-top: 7px; font-variant-numeric: tabular-nums; }
.pred-val.risk { color: #fb923c; }
.pred-sub { font-size: 11px; color: #64748b; margin-top: 4px; }
.pred-deals-h { font-size: 11px; font-weight: 700; letter-spacing: .05em; text-transform: uppercase; color: #64748b; margin-bottom: 10px; }
.pred-deal { display: grid; grid-template-columns: 1fr auto 120px 42px; align-items: center; gap: 12px; padding: 8px 0; border-top: 1px solid rgba(255,255,255,.04); }
.pred-deal-co { font-size: 12.5px; font-weight: 600; color: #e2e8f0; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.pred-deal-v { font-size: 12.5px; font-weight: 700; color: #f472b6; font-variant-numeric: tabular-nums; }
.pred-bar { height: 6px; border-radius: 999px; background: rgba(255,255,255,.06); overflow: hidden; }
.pred-fill { height: 100%; border-radius: 999px; background: linear-gradient(90deg,#38bdf8,#34d399); }
.pred-prob { font-size: 12px; font-weight: 700; color: #34d399; text-align: right; font-variant-numeric: tabular-nums; }

/* 4. Smart funnel */
.sfun { display: flex; flex-direction: column; gap: 14px; }
.sfun-row { display: flex; flex-direction: column; gap: 6px; }
.sfun-meta { display: flex; justify-content: space-between; align-items: baseline; }
.sfun-name { font-size: 13px; font-weight: 600; color: #cbd5e1; }
.sfun-ct { font-size: 13px; font-weight: 700; color: #f1f5f9; font-variant-numeric: tabular-nums; }
.sfun-ct small { color: #fb923c; font-weight: 600; font-size: 10.5px; margin-left: 6px; }
.sfun-track { height: 10px; border-radius: 999px; background: rgba(255,255,255,.04); overflow: hidden; }
.sfun-fill { height: 100%; border-radius: 999px; }
.sfun-flag { display: flex; gap: 10px; align-items: flex-start; margin-top: 6px; padding: 13px 15px;
    background: rgba(251,146,60,.07); border: 1px solid rgba(251,146,60,.18); border-radius: var(--r);
    font-size: 12px; color: #cbd5e1; line-height: 1.55; }
.sfun-flag b { color: #fdba74; }

/* 5/6. Segmentation */
.seg-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; }
.seg-card { background: rgba(255,255,255,.02); border: 1px solid var(--border); border-radius: var(--r); padding: 16px; text-align: center; }
.seg-ico { width: 36px; height: 36px; border-radius: 10px; margin: 0 auto 10px; display: flex; align-items: center; justify-content: center; }
.seg-ct { font-size: 22px; font-weight: 800; color: #f1f5f9; letter-spacing: -.5px; font-variant-numeric: tabular-nums; }
.seg-label { font-size: 11.5px; color: #94a3b8; margin-top: 3px; font-weight: 500; }

/* 7. Conversation intelligence */
.conv-row { margin-bottom: 13px; }
.conv-meta { display: flex; justify-content: space-between; font-size: 12.5px; color: #cbd5e1; margin-bottom: 6px; }
.conv-meta b { color: #f1f5f9; font-variant-numeric: tabular-nums; }
.conv-track { height: 8px; border-radius: 999px; background: rgba(255,255,255,.05); overflow: hidden; }
.conv-fill { height: 100%; border-radius: 999px; }
.conv-foot { font-size: 11.5px; color: #64748b; margin-top: 14px; padding-top: 12px; border-top: 1px solid var(--border); }
.conv-foot b { color: #cbd5e1; }

/* 8. Report card */
.report-card { display: flex; gap: 12px; margin-top: 12px; padding: 20px 22px;
    background: linear-gradient(135deg, rgba(244,114,182,.06), rgba(56,189,248,.04));
    border: 1px solid rgba(244,114,182,.18); border-radius: var(--r-lg); }
.report-body { font-size: 13.5px; color: #cbd5e1; line-height: 1.7; }
.report-body b { color: #f8fafc; font-weight: 700; }

/* ── Integration cards ────────────────────────────────── */
.int-grid { display:grid; grid-template-columns:1fr 1fr; gap:14px; }
.int-card {
    background: var(--surf2);
    border: 1px solid var(--border);
    border-radius: var(--r);
    padding: 18px;
    transition: border-color .15s, transform .15s;
}
.int-card:hover { border-color:rgba(244,114,182,.2); transform:translateY(-1px); }
.int-card-hdr { display:flex; align-items:center; gap:11px; margin-bottom:8px; }
.int-icon {
    width:38px; height:38px; border-radius:9px;
    background:var(--pink-d); display:flex; align-items:center; justify-content:center;
    font-size:18px; flex-shrink:0;
}
.int-name { font-size:13.5px; font-weight:700; color:#f0f4ff; }
.int-desc { font-size:11.5px; color:var(--muted); line-height:1.55; margin-bottom:12px; }
.int-on  { font-size:11px; font-weight:600; color:#4ade80; display:flex; align-items:center; gap:5px; }
.int-off { font-size:11px; font-weight:600; color:var(--dim);  display:flex; align-items:center; gap:5px; }
.dot-on  { width:6px; height:6px; border-radius:50%; background:#22c55e; }
.dot-off { width:6px; height:6px; border-radius:50%; background:var(--dim); }

/* ── Settings ─────────────────────────────────────────── */
.setting-row {
    display:flex; justify-content:space-between; align-items:center;
    padding:14px 0; border-bottom:1px solid rgba(255,255,255,.04);
}
.setting-label { font-size:13.5px; font-weight:500; color:#e2e8f0; }
.setting-desc  { font-size:11.5px; color:var(--muted); margin-top:2px; }
.tog {
    width:40px; height:22px; border-radius:11px;
    position:relative; flex-shrink:0;
    transition:background .2s;
}
.tog.on  { background:var(--pink); }
.tog.off { background:var(--dim); }
.tog::after {
    content:''; position:absolute; top:3px;
    width:16px; height:16px; border-radius:50%; background:#fff;
    transition:left .2s;
}
.tog.on::after  { left:21px; }
.tog.off::after { left:3px; }

/* ── AI chat page ─────────────────────────────────────── */
.chat-shell {
    display: flex;
    flex-direction: column;
    height: calc(100vh - 180px);
    min-height: 400px;
}
/* Typing indicator — smooth Lucide loader (enterprise, not playful) */
.chat-typing {
    display: inline-flex; align-items: center; gap: 9px;
    color: #94a3b8; font-size: 12.5px; font-weight: 500;
}
.chat-typing .lucide { animation: sn-spin .7s linear infinite; transform-origin: center; }
@keyframes sn-spin { to { transform: rotate(360deg); } }
/* Crisp, consistent chat avatars (Streamlit renders the SVG we pass) */
[data-testid="stChatMessageAvatarUser"] img,
[data-testid="stChatMessageAvatarAssistant"] img,
[data-testid="stChatMessage"] [data-testid="stImage"] img { border-radius: 11px !important; }
/* Quick-action chips (HTML anchors with Lucide icons) */
.qa-row {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    margin-bottom: 14px;
}
.qa-chip {
    display: inline-flex;
    align-items: center;
    gap: 7px;
    background: rgba(244,114,182,.07);
    border: 1px solid rgba(244,114,182,.18);
    border-radius: 20px;
    padding: 7px 14px;
    font-size: 12.5px;
    color: #f9a8d4;
    font-weight: 500;
    text-decoration: none;
    white-space: nowrap;
    transition: background .15s var(--ease), border-color .15s var(--ease), color .15s var(--ease);
}
.qa-chip .lucide { stroke: #f9a8d4; }
.qa-chip:hover {
    background: rgba(244,114,182,.16);
    border-color: rgba(244,114,182,.35);
    color: #fff;
}
.qa-chip:hover .lucide { stroke: #fff; }

/* ── Copy / source pills ──────────────────────────────── */
.copy-btn {
    background:rgba(244,114,182,.07);
    border:1px solid rgba(244,114,182,.18);
    border-radius:6px; padding:4px 10px;
    font-size:11px; color:#f9a8d4;
    cursor:pointer; font-family:'Inter',sans-serif;
    transition:all .15s;
}
.copy-btn .lucide { stroke:#f9a8d4; }
.copy-btn:hover { background:rgba(244,114,182,.18); color:#fff; }
.copy-btn:hover .lucide { stroke:#fff; }
.src-pill {
    display:inline-flex;
    align-items:center;
    gap:5px;
    background:rgba(56,189,248,.08);
    border:1px solid rgba(56,189,248,.18);
    border-radius:12px; padding:3px 10px;
    font-size:10.5px; color:#7dd3fc;
    margin:3px 4px 0 0;
}
.src-pill .lucide { stroke:#7dd3fc; }

/* ── FAB — rendered as <a> tag so click = plain browser navigation ── */
#sn-fab {
    position: fixed;
    bottom: 28px; right: 28px;
    width: 58px; height: 58px;
    border-radius: 50%;
    background: var(--pink-g);
    border: none;
    cursor: pointer;
    display: flex; align-items: center; justify-content: center;
    box-shadow: 0 6px 20px rgba(244,114,182,.45), 0 0 0 0 rgba(244,114,182,.3);
    z-index: 9999;
    transition: transform .22s var(--ease), box-shadow .22s var(--ease);
    animation: fab-pulse 3s ease-in-out infinite;
    text-decoration: none;  /* suppress underline from <a> */
}
#sn-fab:hover {
    transform: scale(1.1) translateY(-2px);
    box-shadow: 0 10px 32px rgba(244,114,182,.6), 0 0 0 6px rgba(244,114,182,.12);
    animation: none;
}
@keyframes fab-pulse {
    0%,100% { box-shadow: 0 6px 20px rgba(244,114,182,.45), 0 0 0 0 rgba(244,114,182,.3); }
    50%      { box-shadow: 0 6px 20px rgba(244,114,182,.45), 0 0 0 10px rgba(244,114,182,.0); }
}
#sn-fab svg { width:24px; height:24px; fill:none; stroke:#fff; stroke-width:2; stroke-linecap:round; stroke-linejoin:round; }

/* ── Streamlit widget overrides ───────────────────────── */
/* Chat input — dark background, pink border */
div[data-testid="stChatInput"],
div[data-testid="stChatInput"] > div,
div[data-testid="stChatInput"] textarea,
div[data-testid="stChatInput"] input,
.stChatInput,
.stChatInput > div,
.stChatInput textarea {
    background: var(--surf) !important;
    background-color: var(--surf) !important;
    border: 1px solid rgba(244,114,182,.2) !important;
    border-radius: var(--r) !important;
    color: var(--text) !important;
}
/* The bottom floating bar Streamlit wraps the chat input in */
div[data-testid="stBottom"],
div[data-testid="stBottom"] > div {
    background: var(--bg) !important;
    background-color: var(--bg) !important;
}
div[data-testid="stChatMessage"] { background: transparent !important; }
div[data-testid="stChatMessage"] p,
div[data-testid="stChatMessage"] span,
div[data-testid="stChatMessage"] li { color: #9e9e9e !important; }
div[data-testid="stChatMessage"] strong,
div[data-testid="stChatMessage"] b { color: #e2e8f0 !important; }
div[data-testid="stChatInput"] textarea::placeholder { color: #9e9e9e !important; opacity: 1 !important; }
div[data-testid="stChatInput"] textarea { color: #e2e8f0 !important; }

/* Voice recorder (native st.audio_input) — collapsed to a bare pink mic icon,
   sitting just left of the chat send arrow with no background box. */
.st-key-voice_recorder {
    position: fixed !important;
    bottom: 20px !important;       /* same row as the send button */
    right: 70px !important;        /* just left of the native send arrow */
    width: 40px !important;
    height: 40px !important;
    overflow: hidden !important;   /* clip the timer / waveform / player */
    z-index: 1000 !important;
    margin: 0 !important;
}
/* Strip ALL backgrounds, borders and boxes from every layer */
.st-key-voice_recorder,
.st-key-voice_recorder *,
.st-key-voice_recorder [data-testid="stAudioInput"],
.st-key-voice_recorder [data-testid="stAudioInput"] * {
    background: transparent !important;
    background-color: transparent !important;
    border: none !important;
    box-shadow: none !important;
}
/* Keep only the record (mic) button; hide timer, waveform, play, download, clear */
.st-key-voice_recorder [data-testid="stAudioInput"] {
    min-height: 40px !important;
    width: 40px !important;
    overflow: hidden !important;
}
.st-key-voice_recorder [data-testid="stAudioInput"] svg { fill: #f472b6 !important; color: #f472b6 !important; }
.st-key-voice_recorder [data-testid="stAudioInput"] button:first-child { color: #f472b6 !important; }
.st-key-voice_recorder label { display: none !important; }
.st-key-voice_recorder:hover { background: rgba(244,114,182,.12) !important; border-radius: 50% !important; }

/* Tabs */
.stTabs [data-baseweb="tab-list"] {
    background: transparent !important;
    border-bottom: 1px solid var(--border) !important;
    gap: 0;
}
.stTabs [data-baseweb="tab"] {
    background: transparent !important;
    color: var(--muted) !important;
    font-size: 13px !important;
    font-weight: 500 !important;
    padding: 10px 22px !important;
    border-bottom: 2px solid transparent !important;
    font-family: 'Inter', sans-serif !important;
}
.stTabs [aria-selected="true"] {
    color: var(--pink) !important;
    border-bottom: 2px solid var(--pink) !important;
}
.stTabs [data-baseweb="tab-panel"] { padding-top: 20px !important; }

/* Metrics */
div[data-testid="metric-container"] {
    background: var(--surf) !important;
    border: 1px solid var(--border) !important;
    border-radius: var(--r) !important;
    padding: 16px !important;
}
div[data-testid="metric-container"] label {
    color: var(--muted) !important;
    font-size: 10.5px !important;
    text-transform: uppercase !important;
    letter-spacing: .07em !important;
    font-weight: 600 !important;
}
div[data-testid="metric-container"] [data-testid="stMetricValue"] {
    color: var(--pink) !important;
    font-size: 22px !important;
    font-weight: 800 !important;
}

/* Buttons (non-sidebar) */
.main .stButton button,
section[data-testid="stMain"] .stButton button {
    background: rgba(244,114,182,.08) !important;
    border: 1px solid rgba(244,114,182,.18) !important;
    color: #f9a8d4 !important;
    border-radius: var(--r-sm) !important;
    font-family: 'Inter', sans-serif !important;
    font-weight: 500 !important;
    transition: all .15s !important;
    box-shadow: none !important;
}
.main .stButton button:hover,
section[data-testid="stMain"] .stButton button:hover {
    background: rgba(244,114,182,.18) !important;
    border-color: rgba(244,114,182,.35) !important;
    color: #fff !important;
}
/* Quick-action chips — dark pink pill, clearly readable (override white default) */
.st-key-qa_chips .stButton button {
    background: rgba(244,114,182,.07) !important;
    border: 1px solid rgba(244,114,182,.22) !important;
    color: #f9a8d4 !important;
    border-radius: 20px !important;
    font-size: 12.5px !important;
    font-weight: 500 !important;
    box-shadow: none !important;
}
.st-key-qa_chips .stButton button:hover {
    background: rgba(244,114,182,.18) !important;
    border-color: rgba(244,114,182,.45) !important;
    color: #fff !important;
}


/* Plotly chart background */
.stPlotlyChart { border-radius: var(--r); overflow: hidden; }
</style>
""", unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────────────────────
# DATABASE & LLM  (backend — untouched)
# ─────────────────────────────────────────────────────────────────────────────
@st.cache_resource
def get_engine():
    if not DATABASE_URL:
        st.error("DATABASE_URL is missing in .env")
        st.stop()
    # pool_pre_ping drops dead connections (Neon closes idle ones); pool_recycle
    # refreshes them before Neon's idle timeout so we don't hit stale sockets.
    return create_engine(
        DATABASE_URL,
        pool_pre_ping=True,
        pool_recycle=280,
    )


@st.cache_resource(show_spinner=False)
def _keep_neon_warm():
    """Background heartbeat that pings Neon every 4 min so its free-tier
    auto-suspend never kicks in. Runs once (cache_resource); the daemon thread
    dies with the app. A failed ping is swallowed so it never breaks the UI."""
    import threading
    import time as _t

    def _ping():
        while True:
            try:
                with get_engine().connect() as conn:
                    conn.execute(text("SELECT 1"))
            except Exception:
                pass
            _t.sleep(240)

    threading.Thread(target=_ping, daemon=True).start()
    return True

@st.cache_resource
def get_llm():
    return ChatOpenAI(model="gpt-4o-mini", temperature=0.2)

@st.cache_data(ttl=60, show_spinner=False)
def read_query(query: str, params: dict | None = None) -> pd.DataFrame:
    """Read helper. Retries once so a cold Neon connection (auto-suspend wakeup)
    doesn't surface as empty data — which the agent would otherwise fill with
    invented numbers."""
    import time as _t
    for attempt in range(2):
        try:
            with get_engine().connect() as conn:
                return pd.read_sql(text(query), conn, params=params)
        except Exception:
            if attempt == 0:
                _t.sleep(1.0)   # give Neon a moment to wake, then retry
                continue
            return pd.DataFrame()
    return pd.DataFrame()

def execute_query(query: str, params: dict | None = None) -> None:
    with get_engine().begin() as conn:
        conn.execute(text(query), params or {})
    # Writes invalidate cached reads + metrics so the UI reflects new data.
    read_query.clear()
    get_metrics.clear()

# ─────────────────────────────────────────────────────────────────────────────
# METRICS — one cached aggregate query instead of 4 full-table scans per rerun
# ─────────────────────────────────────────────────────────────────────────────
@st.cache_data(ttl=60, show_spinner=False)
def get_metrics() -> dict:
    """All dashboard headline numbers in a single aggregate round-trip.
    Replaces COUNT(*) + two large SELECTs (~80k rows) that previously ran on
    every script rerun. Aggregation happens in Postgres; one row comes back."""
    df = read_query("""
        SELECT
          (SELECT COUNT(*) FROM leads) AS leads,
          (SELECT COUNT(*) FROM deals) AS deals,
          SUM(CASE WHEN stage IN ('Closed Won','won','closed') THEN COALESCE(value,0) ELSE 0 END) AS won_value,
          SUM(CASE WHEN stage IN ('Closed Won','won','closed') THEN 1 ELSE 0 END)                 AS won_count,
          SUM(CASE WHEN stage = 'open' THEN COALESCE(value,0) ELSE 0 END)                          AS open_value
        FROM deals
    """)
    if df.empty:
        # Don't cache a failed cold-start result — clear so the next rerun retries
        # instead of showing zeros (which makes the agent invent numbers) for 60s.
        get_metrics.clear()
        return {"leads": 0, "deals": 0, "won_value": 0.0, "won_count": 0, "open_value": 0.0}
    r = df.iloc[0]
    return {
        "leads":      int(r["leads"] or 0),
        "deals":      int(r["deals"] or 0),
        "won_value":  float(r["won_value"] or 0),
        "won_count":  int(r["won_count"] or 0),
        "open_value": float(r["open_value"] or 0),
    }

_keep_neon_warm()   # start the heartbeat once so Neon never auto-suspends
_m              = get_metrics()
total_leads      = _m["leads"]
total_deals      = _m["deals"]
total_revenue    = _m["won_value"]
closed_deals     = _m["won_count"]
pipeline_val     = _m["open_value"]
conversion_rate  = (closed_deals / total_deals * 100) if total_deals > 0 else 24.5
active_reps      = 8
mrr              = total_revenue * 0.15
avg_deal_size    = (pipeline_val / total_deals) if total_deals > 0 else 0.0
quota_attainment = 84.2

# ─────────────────────────────────────────────────────────────────────────────
# SESSION STATE
# ─────────────────────────────────────────────────────────────────────────────
if "page"         not in st.session_state: st.session_state.page         = "Dashboard"
if "messages"     not in st.session_state: st.session_state.messages     = []
if "active_agent" not in st.session_state: st.session_state.active_agent = "Manager Agent"
if "show_chat"    not in st.session_state: st.session_state.show_chat    = False

# ── FAB navigation signal ─────────────────────────────────────────────────────
# The floating button sets ?fab_nav=ai in the URL (via JS in components.v1.html).
# Streamlit re-runs on URL change, we catch it here and navigate identically
# to how the sidebar radio does it.
if st.query_params.get("fab_nav") == "ai":
    st.query_params.clear()
    st.session_state.page = "AI Assistant"
    st.rerun()

# ── Refresh-data signal (?do=refresh) ─────────────────────────────────────────
# Sidebar navigation is handled in-process by st.radio (fast, no full reload),
# so there is no ?nav= handler anymore.
if st.query_params.get("do") == "refresh":
    st.query_params.clear()
    st.cache_data.clear()       # invalidate cached reads + metrics
    st.cache_resource.clear()   # rebuild engine/LLM
    st.rerun()

# ── Quick-action signal (?ask=<prompt>) → feed into the chat pipeline ──────────
_ask = st.query_params.get("ask")
if _ask:
    st.query_params.clear()
    st.session_state.page = "AI Assistant"
    st.session_state["_chip_prompt"] = _ask
    st.rerun()

# ─────────────────────────────────────────────────────────────────────────────
# SIDEBAR
# ─────────────────────────────────────────────────────────────────────────────
NAV_ITEMS = [
    ("Dashboard",        "layout-dashboard"),
    ("AI Assistant",     "bot"),
    ("Sales Pipeline",   "square-kanban"),
    ("Leads & Contacts", "users"),
    ("Analytics",        "trending-up"),
    ("Team",             "users-round"),
    ("Integrations",     "plug"),
    ("Settings",         "settings"),
]

with st.sidebar:
    st.markdown(
        '<div class="sb-brand">'
        f'<div class="sb-wordmark">{icon("sparkles", 24, stroke="#f472b6")}<span>SalesNova</span></div>'
        '<div class="sb-tagline">AI-Powered CRM Platform</div>'
        '</div>',
        unsafe_allow_html=True,
    )

    st.markdown('<div class="sb-section">Main Menu</div>', unsafe_allow_html=True)

    # Per-item Lucide icons injected as CSS background data-URIs, mapped by the
    # radio label order. This lets us keep st.radio's fast IN-PROCESS rerun
    # (no full-page reload) while still showing professional icons.
    _icon_rules = []
    for _i, (_label, _ic) in enumerate(NAV_ITEMS, start=1):
        _svg = (
            '<svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" '
            'viewBox="0 0 24 24" fill="none" stroke="#cbd5e1" stroke-width="2" '
            'stroke-linecap="round" stroke-linejoin="round">' + _LUCIDE.get(_ic, "") + '</svg>'
        )
        _uri = "data:image/svg+xml," + urllib.parse.quote(_svg, safe="")
        _icon_rules.append(
            f'section[data-testid="stSidebar"] .stRadio > div > label:nth-of-type({_i})::before'
            f'{{background-image:url("{_uri}")}}'
        )
    st.markdown("<style>" + "".join(_icon_rules) + "</style>", unsafe_allow_html=True)

    # st.radio drives navigation in-process (fast). Labels are page names; the
    # icons come from the CSS above.
    page_names = [label for label, _ in NAV_ITEMS]
    current = st.session_state.page if st.session_state.page in page_names else page_names[0]
    selected = st.radio(
        "nav", page_names, index=page_names.index(current),
        label_visibility="collapsed", key="sidebar_nav",
    )
    if selected != st.session_state.page:
        st.session_state.page = selected
        st.rerun()

    st.markdown(
        '<div class="sb-footer">'
        '<div class="sb-online"><div class="sb-online-dot"></div>Nova AI &nbsp;·&nbsp; Online</div>'
        '</div>',
        unsafe_allow_html=True,
    )

    st.markdown(
        f'<a class="sb-refresh" href="?do=refresh" target="_self">'
        f'{icon("rotate-cw", 15)}<span>Refresh Data</span></a>',
        unsafe_allow_html=True,
    )

# ─────────────────────────────────────────────────────────────────────────────
# AGENT LOGIC  (backend — untouched)
# ─────────────────────────────────────────────────────────────────────────────
def detect_agent(user_input: str) -> str:
    t = user_input.lower()
    if any(w in t for w in ["qualify", "qualified", "lead score", "lead qualification"]):
        return "Lead Qualification Agent"
    if any(w in t for w in ["deal", "stage", "pricing", "discount", "proposal"]):
        return "Deal Management Agent"
    if any(w in t for w in ["email", "follow up", "follow-up", "message", "template", "write"]):
        return "Follow-up Agent"
    if any(w in t for w in ["report", "pipeline", "analytics", "dashboard"]):
        return "Reporting Agent"
    return "CRM Agent"

def run_rag_for_agent(agent_name: str, user_message: str) -> str:
    try:
        if agent_name == "Lead Qualification Agent":
            return search_lead_qualification_knowledge.invoke({"query": user_message})
        if agent_name == "Deal Management Agent":
            return search_deal_management_knowledge.invoke({"query": user_message})
        if agent_name == "Follow-up Agent":
            return search_followup_knowledge.invoke({"query": user_message})
        if agent_name == "Reporting Agent":
            return search_reporting_knowledge.invoke({"query": user_message})
    except Exception:
        pass
    return search_sales_knowledge.invoke({"query": user_message})

def extract_sources(rag_result: str) -> list[str]:
    sources = []
    for line in rag_result.splitlines():
        if line.startswith("Source:"):
            src = line.replace("Source:", "").strip()
            if src not in sources:
                sources.append(src)
    return sources

@st.cache_data(ttl=60)
def get_crm_context() -> str:
    # Lowest + highest deal in a single round-trip, cached so it doesn't re-run
    # the ORDER BY over ~100k deals on every chat message.
    df = read_query("""
        (SELECT 'low' AS kind, deals.id, deals.value, companies.name AS co
         FROM deals JOIN leads ON deals.lead_id = leads.id
         JOIN companies ON leads.company_id = companies.id
         ORDER BY deals.value ASC LIMIT 1)
        UNION ALL
        (SELECT 'high' AS kind, deals.id, deals.value, companies.name AS co
         FROM deals JOIN leads ON deals.lead_id = leads.id
         JOIN companies ON leads.company_id = companies.id
         ORDER BY deals.value DESC LIMIT 1)
    """)
    lowest = highest = "N/A"
    for _, r in df.iterrows():
        label = f"ID:{r['id']} {r['co']} ${r['value']:,.0f}"
        if r["kind"] == "low":
            lowest = label
        else:
            highest = label
    return f"CRM: Leads={total_leads:,}, Deals={total_deals:,}, Pipeline=${pipeline_val:,.0f}, Lowest={lowest}, Highest={highest}"

def get_memory_context() -> str:
    msgs = st.session_state.get("messages", [])[-6:]
    return "\n".join(f"{m['role']}: {m['content']}" for m in msgs)

NON_CRM_RESPONSES = {
    "greeting": (
        "**SalesNova AI Copilot** — ready to analyze your pipeline.\n\n"
        "Tell me what to move forward: a deal, a lead, a forecast, or coaching. "
        "I'll return the answer with insights and recommended next actions."
    ),
    "smalltalk": "I'm your SalesNova AI Copilot — focused on revenue. Point me at a lead, a deal, the pipeline, or your team and I'll surface the insight and the next move.",
    "offtopic":  "That's outside the CRM. I work revenue: leads, deals, pipeline health, forecasts, and coaching. What should we act on?",
}

WRITE_KEYWORDS = [
    "add", "create", "new lead", "insert",
    "update", "update lead", "update deal",
    "move", "move deal", "change stage", "change deal",
    "log a call", "log call", "log activity", "log meeting",
    "call with lead", "email lead", "send email", "email to lead", "send a follow", "send follow",
    "add note", "note for lead", "create task", "add task",
    "send manager report", "email manager report", "send report to manager", "manager briefing",
]
CALL_BRIEF_TRIGGERS = [
    "make a call", "call lead", "call customer", "call contact", "call the lead",
    "dial", "place a call", "place call", "prep call", "prepare to call",
    "prepare a call", "call brief", "ready to call", "call to lead",
]
# Sales coaching for the rep/manager (NOT "coaching report", which is protected).
COACHING_TRIGGERS = [
    "coaching", "coach me", "sales coaching", "sales tips", "give me tips",
    "how can i improve", "how do i improve", "improve my sales", "what should i focus on",
]
DELETE_KEYWORDS  = ["delete", "remove", "drop"]
CONFIRM_KEYWORDS = ["yes", "confirm", "ok", "sure", "proceed", "do it", "go ahead", "approve", "commit"]
CANCEL_KEYWORDS  = ["cancel", "no", "stop", "nevermind", "never mind", "abort", "discard"]
DIRECT_DB_TRIGGERS = [
    # lead search
    "search", "find lead", "find leads", "lookup lead", "look up lead",
    "show lead", "show me lead", "get lead",
    "lead id", "lead history", "lead details",
    "recent leads", "latest leads", "newest leads", "new leads", "recent lead",
    # deal lookup
    "last deal", "lowest deal", "highest deal",
    "highest value", "most valuable", "biggest deal", "largest deal", "top deal",
    "lowest value", "smallest deal", "cheapest deal",
    "show deal", "show me deal", "get deal", "deal id",
    # activity / task / notes lookup
    "activities", "activity", "activity summary",
    "tasks", "task", "show tasks",
    "notes", "note", "show notes",
    # stage history
    "stage history",
]

# ─────────────────────────────────────────────────────────────────────────────
# EMPLOYEE-PERFORMANCE ACCESS CONTROL (Manager/Admin only)
# ─────────────────────────────────────────────────────────────────────────────
# Phrases that request sensitive employee/team performance data. Any of these
# requires Manager verification before data is revealed.
PROTECTED_TRIGGERS = [
    "employee performance", "employee report", "employee kpi", "employee scorecard",
    "agent productivity", "productivity report", "productivity metric", "productivity score",
    "team performance", "team leaderboard", "leaderboard",
    "sales rep ranking", "rep ranking", "representative ranking", "sales ranking", "rep performance",
    "coaching report", "coaching notes",
    "performance analytics", "performance report", "performance summary", "performance review",
    "best employee", "best performer", "top performer", "best performing",
    "worst employee", "worst performer", "worst performing", "lowest performer",
    "rank the team", "team ranking", "scorecard", "employee kpis",
]
# "performance"/"performing" about people is protected, but the same words about
# pipeline/deals/products are NOT — these contexts keep performance questions open.
_PERF_SAFE_CONTEXT = ("pipeline", "deal", "funnel", "forecast", "product", "market",
                      "stock", "portfolio", "campaign", "channel", "revenue trend")

# Authorized Manager/Admin IDs. Override via AUTHORIZED_MANAGER_IDS env
# (comma-separated). Demo defaults below.
AUTHORIZED_MANAGER_IDS = {
    s.strip().upper() for s in os.getenv(
        "AUTHORIZED_MANAGER_IDS", "MGR-001,MGR-2025,ADMIN-001"
    ).split(",") if s.strip()
}

def _looks_like_manager_id(text: str) -> bool:
    import re
    t = text.strip()
    return bool(re.search(r"\b[A-Za-z]{2,5}-?\d{2,}\b", t)) or "manager id" in t.lower() or "admin" in t.lower()

def _extract_manager_id(text: str) -> str:
    import re
    cleaned = re.sub(r"(?i)\b(my\s+)?manager\s*id\s*(is|:|=)?\s*", "", text).strip()
    m = re.search(r"[A-Za-z0-9][A-Za-z0-9\-]{2,}", cleaned)
    return (m.group(0) if m else cleaned).upper()

def _audit(report, status: str, access: str, user: str = "standard_user") -> None:
    """Append an access-control audit event (timestamp, user, report, status, access)."""
    import json
    entry = {
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "user": user,
        "requested_report": str(report)[:140],
        "verification": status,
        "access": access,
    }
    try:
        with open(os.path.join(os.path.dirname(__file__), "access_audit.log"), "a", encoding="utf-8") as f:
            f.write(json.dumps(entry) + "\n")
    except Exception:
        pass
    st.session_state.setdefault("audit_log", []).append(entry)


def classify_message(user_message: str) -> str:
    msg = user_message.lower().strip()
    greetings = ["hi", "hello", "hey", "good morning", "good evening", "good afternoon", "salam", "مرحبا", "howdy"]
    smalltalk = ["how are you", "what's up", "how do you do", "who are you", "what can you do"]

    has_pending = bool(st.session_state.get("pending_write") or st.session_state.get("pending_action"))
    if has_pending and any(msg == c or msg.startswith(c) for c in CANCEL_KEYWORDS):
        return "cancel"
    if any(msg == c or msg.startswith(c) for c in CONFIRM_KEYWORDS):
        return "confirm"
    # ── Employee-performance access control (gate BEFORE any data routing) ────
    if st.session_state.get("pending_protected") and _looks_like_manager_id(msg):
        return "manager_verify"
    _is_protected = any(t in msg for t in PROTECTED_TRIGGERS) or (
        ("perform" in msg) and not any(s in msg for s in _PERF_SAFE_CONTEXT)
    )
    if _is_protected:
        return "protected"
    # Sales coaching (after protected so "coaching report" stays manager-only)
    if any(t in msg for t in COACHING_TRIGGERS):
        return "coaching"
    if any(k in msg for k in DELETE_KEYWORDS):
        return "delete"
    # Pasted email thread → email parsing (create lead from email)
    if "parse email" in msg or "import email" in msg:
        return "write"
    from app.tools.email_parser import looks_like_email
    if looks_like_email(user_message):
        return "write"
    # Manager report — flexible: any order of "manager" + "report"/"briefing"
    if "manager" in msg and ("report" in msg or "brief" in msg):
        return "write"
    # Call-prep workflow → Call Brief (NOT logging a call, which is a write).
    if not msg.startswith("log") and any(t in msg for t in CALL_BRIEF_TRIGGERS):
        return "call_brief"
    if any(k in msg for k in WRITE_KEYWORDS):
        return "write"
    if any(t in msg for t in DIRECT_DB_TRIGGERS):
        return "direct_db"
    # Whole-word match only — otherwise "hi" matches "highest"/"history"/"hide".
    if any(msg == g or msg.startswith(g + " ") for g in greetings):
        return "greeting"
    if any(s in msg for s in smalltalk):
        return "smalltalk"
    return "crm"

def needs_rag(agent_name: str, user_message: str) -> bool:
    return agent_name in {"CRM Agent", "Lead Qualification Agent", "Follow-up Agent", "Deal Management Agent"}

def draft_email(contact_name: str, company_name: str, topic: str = "") -> dict:
    """Draft a short professional follow-up email using the RAG templates as reference."""
    import re
    try:
        template_context = search_followup_knowledge.invoke({"query": topic or "follow-up email"})
    except Exception:
        template_context = ""
    prompt = (
        "Draft a short, professional sales follow-up email.\n"
        f"Recipient name: {contact_name}\n"
        f"Company: {company_name}\n"
        f"Topic/context: {topic or 'general follow-up'}\n"
        f"Reference templates (adapt tone/structure, do not copy verbatim):\n{template_context}\n\n"
        "Return EXACTLY in this format:\n"
        "SUBJECT: <one short subject line>\n"
        "BODY:\n<2-3 short paragraphs, signed as 'SalesNova Team'>"
    )
    raw = get_llm().invoke(prompt).content.strip()
    subject, body = "Following up", raw
    m = re.search(r"SUBJECT:\s*(.+)", raw)
    if m:
        subject = m.group(1).strip()
    b = re.search(r"BODY:\s*(.+)", raw, re.DOTALL)
    if b:
        body = b.group(1).strip()
    return {"subject": subject, "body": body}


# ── Write preview → confirm → execute ─────────────────────────────────────────
def handle_write_preview(user_message: str) -> str:
    """Parse write intent, build preview, store pending operation, ask for confirmation."""
    import re
    from datetime import date, timedelta
    msg = user_message.lower().strip()

    # ── PARSE EMAIL → create lead from a pasted email thread ────────────────────
    from app.tools.email_parser import looks_like_email, parse_email
    cleaned = re.sub(r'^\s*(parse|import)\s+email\s*:?\s*', '', user_message, flags=re.IGNORECASE)
    if "parse email" in msg or "import email" in msg or looks_like_email(cleaned):
        parsed = parse_email(cleaned)
        if not parsed.get("contact") and not parsed.get("company"):
            return "I couldn't find a contact or company in that email. Please paste the full email or add the details manually."
        st.session_state["pending_write"] = {
            "type": "create_lead_from_email",
            "contact_name": parsed.get("contact") or "Unknown",
            "company_name": parsed.get("company") or "Unknown",
            "email":        parsed.get("email"),
            "budget":       parsed.get("budget"),
            "next_action":  parsed.get("next_action"),
            "note":         parsed.get("note"),
        }
        budget_line = f"\n- **Budget:** ${parsed['budget']:,}" if parsed.get("budget") else ""
        action_line = f"\n- **Next action:** {parsed['next_action']}" if parsed.get("next_action") else ""
        interest_line = f"\n- **Interest:** {parsed['interest']}" if parsed.get("interest") else ""
        return (
            f"📩 **Review — Lead from Email**\n\n"
            f"- **Contact:** {parsed.get('contact') or '—'}\n"
            f"- **Company:** {parsed.get('company') or '—'}\n"
            f"- **Email:** {parsed.get('email') or '—'}"
            f"{interest_line}{budget_line}{action_line}\n"
            f"- **Status:** New\n\n"
            f"_On confirm: a lead is created and the email is logged as an activity._\n\n"
            f"Type **yes** to confirm or **cancel** to abort."
        )

    # ── SEND MANAGER REPORT (checked first; it also contains "report"/"email") ──
    if "manager" in msg and ("report" in msg or "brief" in msg):
        from app.tools.manager_report import build_manager_report
        recipient = os.getenv("DEMO_RECIPIENT") or os.getenv("SMTP_USER") or "the manager"
        # Allow an explicit address: "send manager report to someone@x.com"
        m = re.search(r'to\s+([\w.+-]+@[\w.-]+)', msg)
        if m:
            recipient = m.group(1)
        report = build_manager_report()
        st.session_state["pending_write"] = {
            "type": "send_manager_report",
            "recipient": recipient,
            "subject": report["subject"],
            "body": report["body"],
        }
        return (
            f"📊 **Review — Manager Briefing**\n\n"
            f"- **To:** {recipient}\n"
            f"- **Subject:** {report['subject']}\n\n"
            f"```\n{report['body']}\n```\n\n"
            f"_On confirm: this report is emailed (to the demo inbox for safety) and the action is logged._\n\n"
            f"Type **yes** to confirm or **cancel** to abort."
        )

    # ── UPDATE LEAD STATUS ─────────────────────────────────────────────────────
    upd_lead = re.search(r'update\s+lead\s+(\d+)\s+(?:to|status|as)\s+(\w+)', msg)
    if upd_lead:
        lead_id  = int(upd_lead.group(1))
        new_status = upd_lead.group(2).capitalize()
        df = read_query("""
            SELECT leads.id, leads.status, contacts.name AS contact_name, companies.name AS company_name
            FROM leads JOIN contacts ON leads.contact_id=contacts.id
            JOIN companies ON leads.company_id=companies.id
            WHERE leads.id=:id
        """, {"id": lead_id})
        if df.empty:
            return f"Lead ID {lead_id} not found."
        r = df.iloc[0]
        st.session_state["pending_write"] = {
            "type": "update_lead_status",
            "lead_id": lead_id,
            "new_status": new_status,
            "old_status": r["status"],
        }
        return (
            f"**Review — Update Lead Status**\n\n"
            f"- **Lead ID:** {lead_id}\n"
            f"- **Contact:** {r['contact_name']}\n"
            f"- **Company:** {r['company_name']}\n"
            f"- **Current Status:** {r['status']}\n"
            f"- **New Status:** {new_status}\n\n"
            f"Type **yes** to confirm or **cancel** to abort."
        )

    # ── UPDATE / MOVE DEAL STAGE ───────────────────────────────────────────────
    upd_deal = re.search(r'(?:update|move|change)\s+deal\s+(\d+)\s+(?:to|stage|as)\s+(.+)', msg)
    if upd_deal:
        deal_id   = int(upd_deal.group(1))
        new_stage = upd_deal.group(2).strip().title()
        df = read_query("""
            SELECT deals.id, deals.stage, deals.value, companies.name AS company_name
            FROM deals JOIN leads ON deals.lead_id=leads.id
            JOIN companies ON leads.company_id=companies.id
            WHERE deals.id=:id
        """, {"id": deal_id})
        if df.empty:
            return f"Deal ID {deal_id} not found."
        r = df.iloc[0]
        st.session_state["pending_write"] = {
            "type": "update_deal_stage",
            "deal_id": deal_id,
            "new_stage": new_stage,
            "old_stage": r["stage"],
        }
        return (
            f"**Review — Update Deal Stage**\n\n"
            f"- **Deal ID:** {deal_id}\n"
            f"- **Company:** {r['company_name']}\n"
            f"- **Value:** ${float(r['value']):,.0f}\n"
            f"- **Current Stage:** {r['stage']}\n"
            f"- **New Stage:** {new_stage}\n\n"
            f"Type **yes** to confirm or **cancel** to abort."
        )

    # ── CREATE TASK ────────────────────────────────────────────────────────────
    task_match = re.search(r'(?:create|add)\s+task\s+for\s+lead\s+(\d+)(.*)', msg)
    if task_match:
        lead_id   = int(task_match.group(1))
        remainder = task_match.group(2).strip()
        # Extract due date
        due_date = (date.today() + timedelta(days=1)).isoformat()
        if "tomorrow" in remainder:
            due_date = (date.today() + timedelta(days=1)).isoformat()
        elif "next week" in remainder:
            due_date = (date.today() + timedelta(days=7)).isoformat()
        else:
            d_match = re.search(r'due\s+([\d\-/]+)', remainder)
            if d_match:
                due_date = d_match.group(1)
        # Extract title
        title = re.sub(r'due\s+\S+', '', remainder).strip()
        title = re.sub(r'(tomorrow|next week)', '', title).strip()
        title = title if title else "Follow-up"
        df = read_query("""
            SELECT leads.id, contacts.name AS contact_name, companies.name AS company_name
            FROM leads JOIN contacts ON leads.contact_id=contacts.id
            JOIN companies ON leads.company_id=companies.id
            WHERE leads.id=:id
        """, {"id": lead_id})
        if df.empty:
            return f"Lead ID {lead_id} not found."
        r = df.iloc[0]
        st.session_state["pending_write"] = {
            "type": "create_task",
            "lead_id": lead_id,
            "title": title.title() or "Follow-up",
            "due_date": due_date,
        }
        return (
            f"**Review — Create Task**\n\n"
            f"- **Lead ID:** {lead_id}\n"
            f"- **Contact:** {r['contact_name']}\n"
            f"- **Company:** {r['company_name']}\n"
            f"- **Task:** {title.title() or 'Follow-up'}\n"
            f"- **Due Date:** {due_date}\n\n"
            f"Type **yes** to confirm or **cancel** to abort."
        )

    # ── SEND EMAIL (drafts + logs as an email activity; no real send) ───────────
    email_match = re.search(r'(?:send\s+)?(?:a\s+)?(?:follow[\s-]?up\s+)?email\s+(?:to\s+)?lead\s+(\d+)(.*)', msg)
    if email_match:
        lead_id = int(email_match.group(1))
        topic   = re.sub(r'^\s*(about|re|regarding)\s+', '', email_match.group(2).strip())
        df = read_query("""
            SELECT leads.id, contacts.name AS contact_name, contacts.email AS email,
                   companies.name AS company_name
            FROM leads JOIN contacts ON leads.contact_id=contacts.id
            JOIN companies ON leads.company_id=companies.id
            WHERE leads.id=:id
        """, {"id": lead_id})
        if df.empty:
            return f"❌ Lead ID {lead_id} not found."
        r = df.iloc[0]
        recipient = r["email"] or "—  (no email on file)"
        draft = draft_email(r["contact_name"], r["company_name"], topic)
        st.session_state["pending_write"] = {
            "type": "send_email",
            "lead_id": lead_id,
            "recipient": recipient,
            "subject": draft["subject"],
            "body": draft["body"],
        }
        return (
            f"📧 **Review — Send Email**\n\n"
            f"- **Lead ID:** {lead_id}\n"
            f"- **To:** {r['contact_name']} <{recipient}>\n"
            f"- **Company:** {r['company_name']}\n\n"
            f"**Subject:** {draft['subject']}\n\n"
            f"{draft['body']}\n\n"
            f"_On confirm: the email is sent (to the demo inbox for safety) and logged as an activity on the lead._\n\n"
            f"Type **yes** to confirm or **cancel** to abort."
        )

    # ── LOG ACTIVITY ───────────────────────────────────────────────────────────
    act_match = re.search(r'log\s+(?:a\s+)?(\w+)\s+(?:with\s+lead\s+|for\s+lead\s+)(\d+)(.*)', msg)
    if act_match:
        act_type  = act_match.group(1).capitalize()
        lead_id   = int(act_match.group(2))
        note_raw  = act_match.group(3).strip()
        note      = re.sub(r'^[-:]\s*', '', note_raw) or f"{act_type} logged"
        df = read_query("""
            SELECT leads.id, contacts.name AS contact_name, companies.name AS company_name
            FROM leads JOIN contacts ON leads.contact_id=contacts.id
            JOIN companies ON leads.company_id=companies.id
            WHERE leads.id=:id
        """, {"id": lead_id})
        if df.empty:
            return f"Lead ID {lead_id} not found."
        r = df.iloc[0]
        st.session_state["pending_write"] = {
            "type": "log_activity",
            "lead_id": lead_id,
            "activity_type": act_type,
            "note": note,
        }
        return (
            f"**Review — Log Activity**\n\n"
            f"- **Lead ID:** {lead_id}\n"
            f"- **Contact:** {r['contact_name']}\n"
            f"- **Company:** {r['company_name']}\n"
            f"- **Activity Type:** {act_type}\n"
            f"- **Note:** {note}\n\n"
            f"Type **yes** to confirm or **cancel** to abort."
        )

    # ── CREATE LEAD (name + company, optional budget) ──────────────────────────
    # Handles: "add Shahad from FutureTech", "add lead John from Acme",
    #   "create lead John at Acme budget 50000",
    #   "create new lead Amelia Sam from TechSales with budget 25000".
    # Optional new/lead/a keywords are consumed; names and companies may be multi-word.
    lead_create = re.search(
        r'(?:add|create|register|new)(?:\s+(?:new|lead))*\s+'
        r'([A-Za-z][A-Za-z .\-]*?)\s+'
        r'(?:from|at|@|for)\s+'
        r'([A-Za-z0-9][A-Za-z0-9 .\-&]*?)'
        r'(\s+(?:with\s+)?budget\s+\d+.*|\s*$)',
        msg,
    )
    if lead_create:
        contact_name = lead_create.group(1).replace("_", " ").strip().title()
        company_name = lead_create.group(2).replace("_", " ").strip().title()
        extras       = lead_create.group(3) or ""
        budget_match = re.search(r'budget\s+(\d+)', extras)
        budget       = int(budget_match.group(1)) if budget_match else None
        st.session_state["pending_write"] = {
            "type": "create_lead",
            "contact_name": contact_name,
            "company_name": company_name,
            "budget": budget,
        }
        budget_line = f"\n- **Budget:** ${budget:,}" if budget else ""
        return (
            f"**Review — Create Lead**\n\n"
            f"- **Contact:** {contact_name}\n"
            f"- **Company:** {company_name}"
            f"{budget_line}\n"
            f"- **Status:** New\n\n"
            f"Type **yes** to confirm or **cancel** to abort."
        )

    # ── CREATE LEAD — contact given but company missing → ask for it ────────────
    incomplete_lead = re.match(
        r'(?:add|create|register|new)(?:\s+(?:new|lead))*\s+([A-Za-z][A-Za-z .\-]*?)\s*$', msg
    )
    if incomplete_lead:
        contact_name = incomplete_lead.group(1).replace("_", " ").strip().title()
        st.session_state["pending_clarification"] = {"field": "company", "contact": contact_name}
        return (
            f"I can create a lead for **{contact_name}**, but I need one more detail:\n\n"
            f"**Which company is {contact_name} from?** (just reply with the company name)"
        )

    # Fallback: hand off to LLM for complex write intents
    st.session_state["pending_write"] = {"type": "llm_write", "message": user_message}
    result = run_manager_agent(user_message)
    return result["response"]


def execute_pending_write() -> str:
    """Execute the stored pending write operation after user confirmation."""
    import re
    from datetime import date
    pending = st.session_state.pop("pending_write", None)
    if not pending:
        return "Nothing pending to confirm."

    op = pending.get("type")

    if op == "update_lead_status":
        lead_id    = pending["lead_id"]
        new_status = pending["new_status"]
        old_status = pending["old_status"]
        execute_query("UPDATE leads SET status=:s WHERE id=:id", {"s": new_status, "id": lead_id})
        # Track stage history if table exists
        try:
            execute_query(
                "INSERT INTO stage_history (lead_id, old_status, new_status, changed_at) VALUES (:lid, :old, :new, :ts)",
                {"lid": lead_id, "old": old_status, "new": new_status, "ts": date.today().isoformat()}
            )
        except Exception:
            pass
        return (
            f"**Lead updated successfully.**\n\n"
            f"- **Lead ID:** {lead_id}\n"
            f"- **Status:** {old_status} → **{new_status}**\n\n"
            f"*Next action:* Log a follow-up activity or create a task for this lead."
        )

    if op == "update_deal_stage":
        deal_id   = pending["deal_id"]
        new_stage = pending["new_stage"]
        old_stage = pending["old_stage"]
        execute_query("UPDATE deals SET stage=:s WHERE id=:id", {"s": new_stage, "id": deal_id})
        return (
            f"**Deal stage updated.**\n\n"
            f"- **Deal ID:** {deal_id}\n"
            f"- **Stage:** {old_stage} → **{new_stage}**\n\n"
            f"*Next action:* Create a follow-up task to keep momentum."
        )

    if op == "create_task":
        lead_id  = pending["lead_id"]
        title    = pending["title"]
        due_date = pending["due_date"]
        execute_query(
            "INSERT INTO tasks (lead_id, title, status, due_date) VALUES (:lid, :title, 'pending', :due)",
            {"lid": lead_id, "title": title, "due": due_date}
        )
        df = read_query("SELECT id FROM tasks WHERE lead_id=:id ORDER BY id DESC LIMIT 1", {"id": lead_id})
        task_id = int(df.iloc[0]["id"]) if not df.empty else "—"
        return (
            f"**Task created successfully.**\n\n"
            f"- **Task ID:** {task_id}\n"
            f"- **Lead ID:** {lead_id}\n"
            f"- **Title:** {title}\n"
            f"- **Due Date:** {due_date}\n"
            f"- **Status:** Pending\n\n"
            f"*Next action:* Check `tasks` to view all pending follow-ups."
        )

    if op == "log_activity":
        lead_id  = pending["lead_id"]
        act_type = pending["activity_type"]
        note     = pending["note"]
        from datetime import datetime
        execute_query(
            "INSERT INTO activities (lead_id, activity_type, note, created_at) VALUES (:lid, :type, :note, :ts)",
            {"lid": lead_id, "type": act_type, "note": note, "ts": datetime.now().isoformat()}
        )
        df = read_query("SELECT id FROM activities WHERE lead_id=:id ORDER BY id DESC LIMIT 1", {"id": lead_id})
        act_id = int(df.iloc[0]["id"]) if not df.empty else "—"
        return (
            f"**Activity logged.**\n\n"
            f"- **Activity ID:** {act_id}\n"
            f"- **Lead ID:** {lead_id}\n"
            f"- **Type:** {act_type}\n"
            f"- **Note:** {note}\n\n"
            f"*Next action:* Type `activities` to view the full activity history."
        )

    if op == "send_email":
        from datetime import datetime
        from app.tools.email_tool import send_real_email, email_enabled
        lead_id   = pending["lead_id"]
        recipient = pending["recipient"]
        subject   = pending["subject"]
        body      = pending["body"]

        # Try a real send (always redirected to DEMO_RECIPIENT for safety).
        send_line = "_Logged only — real sending is disabled._"
        if email_enabled():
            res = send_real_email(recipient, subject, body)
            if res.get("sent"):
                send_line = f"📨 **Sent** (delivered to demo inbox: {res['delivered_to']})."
            else:
                send_line = f"⚠️ Logged, but real send failed: {res.get('reason')}"

        note = f"Email to {recipient} | Subject: {subject}\n\n{body}"
        execute_query(
            "INSERT INTO activities (lead_id, activity_type, note, created_at) VALUES (:lid, 'email', :note, :ts)",
            {"lid": lead_id, "note": note, "ts": datetime.now().isoformat()}
        )
        df = read_query("SELECT id FROM activities WHERE lead_id=:id ORDER BY id DESC LIMIT 1", {"id": lead_id})
        act_id = int(df.iloc[0]["id"]) if not df.empty else "—"
        return (
            f"✅ **Email logged.**\n\n"
            f"- **Activity ID:** {act_id}\n"
            f"- **Lead ID:** {lead_id}\n"
            f"- **To:** {recipient}\n"
            f"- **Subject:** {subject}\n\n"
            f"{send_line}\n\n"
            f"💡 *Next action:* Type `activities` to view the lead's full history."
        )

    if op == "send_manager_report":
        from app.tools.email_tool import send_real_email, email_enabled
        recipient = pending["recipient"]
        subject   = pending["subject"]
        body      = pending["body"]
        if email_enabled():
            res = send_real_email(recipient, subject, body)
            if res.get("sent"):
                return (
                    f"✅ **Manager briefing sent.**\n\n"
                    f"- **To:** {recipient}\n"
                    f"- **Delivered to demo inbox:** {res['delivered_to']}\n"
                    f"- **Subject:** {subject}\n\n"
                    f"💡 Check the inbox to view the full report."
                )
            return f"⚠️ Report generated, but the email failed to send: {res.get('reason')}"
        return (
            f"✅ **Manager briefing ready** (real sending is disabled).\n\n"
            f"- **Intended for:** {recipient}\n"
            f"- **Subject:** {subject}"
        )

    if op == "create_lead":
        contact_name = pending["contact_name"]
        company_name = pending["company_name"]
        budget       = pending.get("budget")
        # Upsert company
        df_co = read_query("SELECT id FROM companies WHERE LOWER(name)=LOWER(:n)", {"n": company_name})
        if df_co.empty:
            execute_query("INSERT INTO companies (name) VALUES (:n)", {"n": company_name})
            df_co = read_query("SELECT id FROM companies WHERE LOWER(name)=LOWER(:n)", {"n": company_name})
        company_id = int(df_co.iloc[0]["id"])
        # Upsert contact
        df_ct = read_query("SELECT id FROM contacts WHERE LOWER(name)=LOWER(:n)", {"n": contact_name})
        if df_ct.empty:
            execute_query("INSERT INTO contacts (name, company_id) VALUES (:n, :cid)", {"n": contact_name, "cid": company_id})
            df_ct = read_query("SELECT id FROM contacts WHERE LOWER(name)=LOWER(:n)", {"n": contact_name})
        contact_id = int(df_ct.iloc[0]["id"])
        # Check duplicate lead
        df_ex = read_query("SELECT id FROM leads WHERE contact_id=:cid", {"cid": contact_id})
        if not df_ex.empty:
            return (
                f"**Lead already exists.**\n\n"
                f"- **Existing Lead ID:** {int(df_ex.iloc[0]['id'])}\n"
                f"- **Contact:** {contact_name} · **Company:** {company_name}\n\n"
                f"Use `update lead {int(df_ex.iloc[0]['id'])} to <status>` to update it."
            )
        execute_query(
            "INSERT INTO leads (contact_id, company_id, status, source, owner) VALUES (:cid, :coid, 'new', 'manual', 'system')",
            {"cid": contact_id, "coid": company_id}
        )
        df_new = read_query("SELECT id FROM leads WHERE contact_id=:cid ORDER BY id DESC LIMIT 1", {"cid": contact_id})
        lead_id = int(df_new.iloc[0]["id"]) if not df_new.empty else "—"
        return (
            f"**Lead created successfully.**\n\n"
            f"- **Lead ID:** {lead_id}\n"
            f"- **Contact:** {contact_name}\n"
            f"- **Company:** {company_name}\n"
            f"- **Status:** New\n\n"
            f"*Next action:* Type `create task for lead {lead_id} due tomorrow` to schedule a follow-up."
        )

    if op == "create_lead_from_email":
        from datetime import datetime
        contact_name = pending["contact_name"]
        company_name = pending["company_name"]
        email_addr   = pending.get("email")
        note         = pending.get("note")
        # Upsert company
        df_co = read_query("SELECT id FROM companies WHERE LOWER(name)=LOWER(:n)", {"n": company_name})
        if df_co.empty:
            execute_query("INSERT INTO companies (name) VALUES (:n)", {"n": company_name})
            df_co = read_query("SELECT id FROM companies WHERE LOWER(name)=LOWER(:n)", {"n": company_name})
        company_id = int(df_co.iloc[0]["id"])
        # Upsert contact (store the sender email)
        df_ct = read_query("SELECT id FROM contacts WHERE LOWER(name)=LOWER(:n)", {"n": contact_name})
        if df_ct.empty:
            execute_query(
                "INSERT INTO contacts (name, company_id, email) VALUES (:n, :cid, :em)",
                {"n": contact_name, "cid": company_id, "em": email_addr},
            )
            df_ct = read_query("SELECT id FROM contacts WHERE LOWER(name)=LOWER(:n)", {"n": contact_name})
        contact_id = int(df_ct.iloc[0]["id"])
        # Create (or reuse) lead
        df_ex = read_query("SELECT id FROM leads WHERE contact_id=:cid", {"cid": contact_id})
        if not df_ex.empty:
            lead_id = int(df_ex.iloc[0]["id"])
        else:
            execute_query(
                "INSERT INTO leads (contact_id, company_id, status, source, owner) VALUES (:cid, :coid, 'new', 'email', 'system')",
                {"cid": contact_id, "coid": company_id},
            )
            lead_id = int(read_query("SELECT id FROM leads WHERE contact_id=:cid ORDER BY id DESC LIMIT 1", {"cid": contact_id}).iloc[0]["id"])
        # Log the email as an activity
        if note:
            execute_query(
                "INSERT INTO activities (lead_id, activity_type, note, created_at) VALUES (:lid, 'email', :note, :ts)",
                {"lid": lead_id, "note": note, "ts": datetime.now().isoformat()},
            )
        return (
            f"✅ **Lead created from email.**\n\n"
            f"- **Lead ID:** {lead_id}\n"
            f"- **Contact:** {contact_name} ({email_addr or 'no email'})\n"
            f"- **Company:** {company_name}\n"
            f"- **Email logged as activity:** {'yes' if note else 'no'}\n\n"
            f"💡 *Next action:* `create task for lead {lead_id} due tomorrow` to schedule a follow-up."
        )

    if op == "llm_write":
        return "Operation processed."

    return "Done."


def handle_delete(user_message: str) -> str:
    import re
    msg = user_message.lower()
    if "deal" in msg:
        if "last" in msg or "latest" in msg:
            df = read_query("SELECT id FROM deals ORDER BY id DESC LIMIT 1")
            if df.empty: return "No deals found to delete."
            deal_id = int(df.iloc[0]["id"])
            st.session_state["pending_write"] = {"type": "delete_deal", "deal_id": deal_id}
            return f"**Confirm deletion of Deal ID {deal_id}?**\n\nType **yes** to permanently delete or **cancel** to abort."
        ids = re.findall(r'\b\d+\b', msg)
        if ids:
            st.session_state["pending_write"] = {"type": "delete_deal", "deal_id": int(ids[0])}
            return f"**Confirm deletion of Deal ID {ids[0]}?**\n\nType **yes** to permanently delete or **cancel** to abort."
        return "Please specify which deal to delete — e.g. `delete deal ID 123`."
    if "lead" in msg:
        ids = re.findall(r'\b\d+\b', msg)
        if ids:
            st.session_state["pending_write"] = {"type": "delete_lead", "lead_id": int(ids[0])}
            return f"**Confirm deletion of Lead ID {ids[0]}?**\n\nType **yes** to permanently delete or **cancel** to abort."
        return "Please specify which lead to delete — e.g. `delete lead ID 123`."
    return "Please specify what to delete — a deal or a lead, with its ID."


def handle_confirm(user_message: str) -> str:
    # Check pending_write first (covers all write ops including deletes)
    pending = st.session_state.get("pending_write")
    if pending:
        op = pending.get("type")
        if op == "delete_deal":
            deal_id = pending["deal_id"]
            st.session_state.pop("pending_write", None)
            execute_query("DELETE FROM deals WHERE id=:id", {"id": deal_id})
            return f"Deal ID {deal_id} permanently deleted."
        if op == "delete_lead":
            lead_id = pending["lead_id"]
            st.session_state.pop("pending_write", None)
            execute_query("DELETE FROM leads WHERE id=:id", {"id": lead_id})
            return f"Lead ID {lead_id} permanently deleted."
        return execute_pending_write()
    # Legacy pending_action
    pending_action = st.session_state.get("pending_action")
    if pending_action and pending_action.get("type") == "delete_deal":
        deal_id = pending_action["deal_id"]
        execute_query("DELETE FROM deals WHERE id=:id", {"id": deal_id})
        st.session_state["pending_action"] = None
        return f"Deal ID {deal_id} permanently deleted."
    return "Nothing pending to confirm. What would you like to do?"

def format_agent_result(result: dict) -> str:
    if not isinstance(result, dict): return str(result)
    if result.get("status") == "validation_error":
        return "**Validation failed:**\n\n" + "\n".join(f"- {e}" for e in result.get("errors", []))
    if result.get("status") == "clarification_needed":
        return f"**Clarification needed.**\n\n{result.get('message', '')}"
    if result.get("error"): return f"**Error:** {result['error']}"
    if "task_id" in result:
        return (f"**Follow-up task created.**\n\n"
                f"- **Task ID:** {result.get('task_id')}\n- **Lead ID:** {result.get('lead_id')}\n"
                f"- **Title:** {result.get('title')}\n- **Due:** {result.get('due_date')}")
    if "activity_id" in result:
        return (f"**Activity logged.**\n\n"
                f"- **Lead ID:** {result.get('lead_id')}\n- **Type:** {result.get('activity_type')}\n"
                f"- **Note:** {result.get('note')}")
    if "deal_id" in result:
        action = "created" if result.get("created") else "updated"
        return (f"**Deal {action}.**\n\n"
                f"- **Deal ID:** {result.get('deal_id')}\n- **Stage:** {result.get('stage')}\n"
                f"- **Value:** {result.get('value')}")
    if "old_status" in result:
        return (f"**Lead status updated.**\n\n"
                f"- **Lead ID:** {result.get('lead_id')}\n"
                f"- **{result.get('old_status')} → {result.get('new_status')}**")
    if result.get("created") is True and "lead_id" in result:
        return (f"**Lead created.**\n\n"
                f"- **Lead ID:** {result.get('lead_id')}\n- **Status:** {result.get('status', 'new')}")
    if result.get("created") is False and "lead_id" in result:
        return (f"**Lead already exists.**\n\n{result.get('message', '')}\n\n"
                f"- **Existing Lead ID:** {result.get('lead_id')}")
    if result.get("updated") is False:
        return f"{result.get('message', 'Record not found.')}"
    lines = [f"- **{k.replace('_',' ').title()}:** {v}" for k, v in result.items()]
    return "**Action completed.**\n\n" + "\n".join(lines)

_STAGE_PROB = {"open": 30, "negotiation": 75, "won": 100, "lost": 0, "closed": 100}

def _copilot_block(insights: list[str], actions: list[str]) -> str:
    """Render the enterprise-copilot Insights + Next Actions sections."""
    out = ""
    if insights:
        out += "\n\n**Insights:**\n" + "\n".join(f"• {i}" for i in insights)
    if actions:
        out += "\n\n**Next Actions:**\n" + "\n".join(f"• {a}" for a in actions)
    return out

def _deal_insights(r) -> str:
    """Data-driven insights + recommended actions for a single deal."""
    val   = float(r["value"] or 0)
    stage = str(r["stage"]).lower()
    prob  = _STAGE_PROB.get(stage, 40)
    insights, actions = [], []
    if avg_deal_size:
        d = (val / avg_deal_size - 1) * 100
        insights.append(f"Value is {abs(d):.0f}% {'above' if d >= 0 else 'below'} the average open deal (${avg_deal_size:,.0f}).")
    insights.append(f"Stage '{r['stage']}' implies an estimated **{prob}% win probability**.")
    if stage in ("open", "negotiation"):
        insights.append("Deal is still open — revenue at risk until a close step is logged.")
        actions += ["Schedule an executive follow-up to advance the deal",
                    "Draft a tailored follow-up email",
                    "Confirm the decision maker and expected close date"]
    elif stage in ("won", "closed"):
        insights.append("Closed-won — secured revenue; protect and expand the account.")
        actions += ["Trigger onboarding hand-off", "Identify upsell / expansion opportunities"]
    elif stage == "lost":
        insights.append("Closed-lost — capture the loss reason for win/loss analysis.")
        actions += ["Log the loss reason", "Add the account to a re-engagement nurture"]
    return _copilot_block(insights, actions)

def format_deal_row(r) -> str:
    return (f"- **Deal ID:** {r['id']}\n- **Company:** {r['company_name']}\n"
            f"- **Value:** ${float(r['value']):,.0f}\n- **Stage:** {r['stage']}\n"
            f"- **Close Date:** {r['expected_close_date'] or 'Not set'}")

def _fetch_lead_full(lead_id: int) -> str:
    """Return complete lead details card by numeric ID."""
    df = read_query("""
        SELECT leads.id, leads.status, leads.source, leads.owner, leads.created_at,
               contacts.name AS contact_name, contacts.email,
               companies.name AS company_name
        FROM leads JOIN contacts ON leads.contact_id=contacts.id
        JOIN companies ON leads.company_id=companies.id
        WHERE leads.id=:id
    """, {"id": lead_id})
    if df.empty:
        return f"Lead ID {lead_id} not found."
    r = df.iloc[0]
    st.session_state["last_lead_id"] = lead_id
    # tasks count
    df_t = read_query("SELECT COUNT(*) AS c FROM tasks WHERE lead_id=:id", {"id": lead_id})
    task_count = int(df_t.iloc[0]["c"]) if not df_t.empty else 0
    # activities count
    df_a = read_query("SELECT COUNT(*) AS c FROM activities WHERE lead_id=:id", {"id": lead_id})
    act_count = int(df_a.iloc[0]["c"]) if not df_a.empty else 0
    status = str(r["status"]).lower()
    priority = {
        "new":         "High — new lead; make first contact within 24 hours",
        "qualified":   "High — qualified; advance to proposal",
        "proposal":    "Medium — proposal out; confirm the decision timeline",
        "negotiation": "High — in negotiation; push to close",
        "won":         "Won — shift focus to onboarding and upsell",
        "lost":        "Low — closed-lost; move to nurture",
    }.get(status, "Medium")
    insights = [f"Follow-up priority: **{priority}**.",
                f"Engagement: {act_count} activities · {task_count} open tasks logged."]
    if act_count == 0:
        insights.append("No activity logged yet — engagement-gap risk; first touch is overdue.")
    actions = ["Schedule a follow-up call", "Draft an intro / follow-up email", "Create a next-step task"]
    return (
        f"**Lead ID {lead_id}**\n\n"
        f"- **Contact:** {r['contact_name']}\n"
        f"- **Email:** {r.get('email') or '—'}\n"
        f"- **Company:** {r['company_name']}\n"
        f"- **Status:** {r['status']}\n"
        f"- **Source:** {r['source']}\n"
        f"- **Owner:** {r['owner']}\n"
        f"- **Created:** {str(r['created_at'])[:10]}\n"
        f"- **Tasks:** {task_count} · **Activities:** {act_count}"
        + _copilot_block(insights, actions)
    )


def _search_leads_by_name(search_text: str) -> str:
    """Search leads by contact name or company name."""
    search_text = search_text.replace("_", " ").strip()
    if not search_text:
        return "Please provide a name or company to search for."
    df = read_query("""
        SELECT leads.id, leads.status, leads.source, leads.owner,
               contacts.name AS contact_name, contacts.email,
               companies.name AS company_name
        FROM leads JOIN contacts ON leads.contact_id=contacts.id
        JOIN companies ON leads.company_id=companies.id
        WHERE LOWER(contacts.name) LIKE :q OR LOWER(companies.name) LIKE :q
           OR REPLACE(LOWER(contacts.name),' ','_') LIKE :q
           OR REPLACE(LOWER(companies.name),' ','_') LIKE :q
        ORDER BY leads.id DESC LIMIT 10
    """, {"q": f"%{search_text.lower()}%"})
    if df.empty:
        return f"No leads found matching **{search_text}**.\n\nTip: try `search FutureTech` or `show lead 100027`."
    if len(df) == 1:
        return _fetch_lead_full(int(df.iloc[0]["id"]))
    st.session_state["last_lead_id"] = int(df.iloc[0]["id"])
    rows = []
    for _, r in df.iterrows():
        rows.append(
            f"- **Lead {r['id']}** · {r['contact_name']} @ {r['company_name']} · "
            f"Status: `{r['status']}` · Owner: {r['owner']}"
        )
    return f"**{len(df)} leads found for '{search_text}':**\n\n" + "\n".join(rows) + \
           f"\n\nType `show lead <ID>` to see full details."


def _recent_leads(limit: int = 5) -> str:
    """Most recent leads with an enterprise-copilot insight on follow-up priority."""
    df = read_query("""
        SELECT leads.id, leads.status, leads.owner, leads.created_at,
               contacts.name AS contact_name, companies.name AS company_name
        FROM leads JOIN contacts ON leads.contact_id=contacts.id
        JOIN companies ON leads.company_id=companies.id
        ORDER BY leads.created_at DESC NULLS LAST, leads.id DESC LIMIT :n
    """, {"n": limit})
    if df.empty:
        return "No leads found in the CRM."
    def _d(v):
        s = str(v)[:10]
        return s if s and s != "NaT" else "—"
    rows = "\n".join(
        f"- **{r['contact_name']}** @ {r['company_name']} · Status: `{r['status']}` · "
        f"Owner: {r['owner']} · Created: {_d(r['created_at'])}"
        for _, r in df.iterrows()
    )
    new_ct = int((df["status"].str.lower() == "new").sum())
    unassigned = int((df["owner"].astype(str).str.lower().isin(["unassigned", "", "none"])).sum())
    insights = [f"{new_ct} of {len(df)} are still **new** and need a first touch within 24 hours."]
    if unassigned:
        insights.append(f"{unassigned} have no owner assigned — routing gap that delays response time.")
    insights.append("Speed-to-lead is the top win-rate driver; prioritize the newest, highest-fit leads first.")
    actions = ["Assign owners to any unrouted leads",
               "Make first contact on all 'new' leads within 24 hours",
               "Draft an intro email for the top lead",
               "Create follow-up tasks to lock in next steps"]
    return f"**{len(df)} Most Recent Leads:**\n\n{rows}" + _copilot_block(insights, actions)


def handle_call_brief(user_message: str) -> str:
    """Prepare a professional Call Brief from the lead's real CRM data.
    No backend call is placed — status reflects preparation only."""
    import re
    msg = user_message.lower()

    # ── Resolve the lead (ID → name → last lead in context) ───────────────────
    lead_id = None
    m = re.search(r'(\d{4,})', msg)
    if m:
        lead_id = int(m.group(1))
    else:
        nm = re.search(r'(?:call|dial|brief)\s+(?:the\s+)?(?:lead|customer|contact)?\s*(.+)', msg)
        name = (nm.group(1) if nm else "").strip(" .?!")
        for w in ["now", "please", "asap", "today", "lead", "customer", "contact", "for", "the"]:
            name = re.sub(rf'\b{w}\b', '', name).strip()
        if name:
            df = read_query("""
                SELECT leads.id FROM leads JOIN contacts ON leads.contact_id=contacts.id
                JOIN companies ON leads.company_id=companies.id
                WHERE LOWER(contacts.name) LIKE :q OR LOWER(companies.name) LIKE :q
                ORDER BY leads.id DESC LIMIT 1
            """, {"q": f"%{name.lower()}%"})
            if not df.empty:
                lead_id = int(df.iloc[0]["id"])
        if lead_id is None:
            lead_id = st.session_state.get("last_lead_id")
    if lead_id is None:
        return ("**Call workflow initiated.** Which lead should I brief? "
                "Give me a lead ID or name — e.g. `call lead 100027`.")

    df = read_query("""
        SELECT leads.id, leads.status, leads.source, leads.owner, leads.created_at,
               contacts.name AS contact_name, contacts.email, companies.name AS company_name
        FROM leads JOIN contacts ON leads.contact_id=contacts.id
        JOIN companies ON leads.company_id=companies.id
        WHERE leads.id=:id
    """, {"id": lead_id})
    if df.empty:
        return f"**Call workflow initiated.** Lead ID {lead_id} not found — verify the ID and retry."
    r = df.iloc[0]
    st.session_state["last_lead_id"] = lead_id
    status = str(r["status"]).lower()
    owner = str(r["owner"])
    owner_missing = owner.lower() in ("unassigned", "none", "", "system")

    # ── Real signals ──────────────────────────────────────────────────────────
    acts = read_query("SELECT activity_type, note, created_at FROM activities WHERE lead_id=:id ORDER BY created_at DESC LIMIT 5", {"id": lead_id})
    act_count = int(read_query("SELECT COUNT(*) AS c FROM activities WHERE lead_id=:id", {"id": lead_id}).iloc[0]["c"])
    last_activity, days_since = None, None
    if not acts.empty:
        la = acts.iloc[0]
        last_activity = f"{la['activity_type']} — {la['note']}"
        try:
            d = pd.to_datetime(la["created_at"])
            days_since = (datetime.now() - d.to_pydatetime().replace(tzinfo=None)).days
        except Exception:
            pass
    deals = read_query("SELECT id, value, stage FROM deals WHERE lead_id=:id AND stage IN ('open','negotiation') ORDER BY value DESC", {"id": lead_id})
    open_value = float(deals["value"].fillna(0).sum()) if not deals.empty else 0.0
    task_count = int(read_query("SELECT COUNT(*) AS c FROM tasks WHERE lead_id=:id", {"id": lead_id}).iloc[0]["c"])

    # ── Lead score (heuristic from status + engagement + open value) ──────────
    score = {"new": 25, "qualified": 55, "proposal": 70, "negotiation": 85, "won": 100, "lost": 15}.get(status, 35)
    score = min(100, score + min(15, act_count * 3) + (10 if open_value > 0 else 0))
    band = "Hot" if score >= 70 else ("Warm" if score >= 45 else "Cold")

    # ── Conversation objectives by stage ──────────────────────────────────────
    objectives = {
        "new":         ["Confirm fit and the core business problem", "Qualify need, budget, and timeline", "Secure a discovery meeting as the next step"],
        "qualified":   ["Validate budget and the decision process", "Map stakeholders and the decision maker", "Propose a demo or proposal"],
        "proposal":    ["Confirm the proposal was reviewed", "Surface and resolve open objections", "Lock a decision timeline"],
        "negotiation": ["Resolve final objections (pricing/terms)", "Confirm the approval/signature path", "Agree a firm close date"],
        "won":         ["Confirm onboarding owner and timeline", "Identify upsell/expansion opportunities", "Request a referral or case study"],
        "lost":        ["Understand the loss reason", "Keep the door open for re-engagement", "Agree a future check-in date"],
    }.get(status, ["Confirm fit and need", "Qualify budget and timeline", "Agree the next step"])

    # ── Important context (record-specific facts only) ────────────────────────
    context = []
    if status in ("new", "qualified"):
        context.append("Qualification incomplete — budget/decision process not yet confirmed.")
    context.append(f"Open opportunity: ${open_value:,.0f} across {len(deals)} active deal(s)." if open_value > 0 else "No active deal attached yet.")
    if last_activity:
        context.append(f"Last interaction: {last_activity}" + (f" ({days_since}d ago)." if days_since is not None else "."))
    else:
        context.append("No prior interactions logged.")
    if not acts.empty and len(acts) > 1:
        recent = "; ".join(f"{a['activity_type']} ({str(a['created_at'])[:10]})" for _, a in acts.iloc[1:4].iterrows())
        context.append(f"Recent activity: {recent}.")

    # ── Risk indicators (only the ones that are actually true) ────────────────
    risks = []
    if days_since is None:
        risks.append("No activity ever logged — first touch is overdue.")
    elif days_since > 14:
        risks.append(f"Inactive lead — no activity for {days_since} days.")
    if open_value == 0:
        risks.append("No deal value on file — budget not captured.")
    if task_count == 0:
        risks.append("No follow-up task scheduled.")
    if owner_missing:
        risks.append("Lead is unassigned — no owner accountable.")
    risks.append("Decision maker not identified in CRM.")

    # ── Suggested opening + next step ─────────────────────────────────────────
    first = str(r["contact_name"]).split()[0]
    intro = "this is your SalesNova account team" if owner_missing else f"this is {owner} from SalesNova"
    opening = (f"\"Hi {first}, {intro} — I'm reaching out about "
               f"{r['company_name']}'s evaluation. Do you have a few minutes to align on where "
               f"things stand and what you'd need to move forward?\"")
    next_step = "After the call, log the outcome as an activity and create a follow-up task with a concrete next date."

    def _b(items): return "\n".join(f"- {i}" for i in items)
    return (
        f"**Call brief prepared — ready to place call.** (Lead {lead_id})\n\n"
        f"**Contact Information**\n"
        f"- Name: {r['contact_name']}\n"
        f"- Company: {r['company_name']}\n"
        f"- Status: {r['status']}\n"
        f"- Lead Score: {score}/100 ({band})\n"
        f"- Last Activity: " + (f"{last_activity} ({days_since}d ago)" if last_activity and days_since is not None else (last_activity or "none logged")) + "\n\n"
        f"**Conversation Objectives**\n{_b(objectives)}\n\n"
        f"**Important Context**\n{_b(context)}\n\n"
        f"**Risk Indicators**\n{_b(risks)}\n\n"
        f"**Suggested Opening**\n{opening}\n\n"
        f"**Suggested Next Step**\n- {next_step}"
    )


def handle_coaching(user_message: str) -> str:
    """Real sales coaching, grounded in the live pipeline — not generic advice
    and not knowledge-base product content."""
    intel = get_analytics_intel()
    if not intel:
        return "**Sales Coaching**\n\nNo pipeline data is available to coach on yet."
    seg = intel["segments"]
    ch  = intel["channels"]
    best  = ch[0]  if ch else {"name": "—", "win": 0.0}
    worst = ch[-1] if ch else {"name": "—", "win": 0.0}
    tips = []
    if intel["nego"] < intel["open"]:
        tips.append(
            f"**Fix the funnel bottleneck.** Only {intel['nego']:,} deals are in Negotiation versus "
            f"{intel['open']:,} Open — deals are skipping the negotiation step. Add a negotiation stage so "
            f"you can intervene before a deal is won or lost."
        )
    tips.append(
        f"**Contact new leads within 24 hours.** {seg['cold']:,} leads are still cold and unworked — "
        f"speed-to-lead is the number-one win-rate driver."
    )
    tips.append(
        f"**Prioritize high-value deals.** Work the {seg['hot']:,} hot leads and {seg['high_value']:,} "
        f"deals above $400K before momentum decays."
    )
    if intel["churn_ct"]:
        tips.append(
            f"**Rescue stalled deals.** {intel['churn_ct']:,} high-value deals ({_money(intel['churn_val'])}) "
            f"have had no activity for 30+ days — re-engage them this week."
        )
    tips.append(
        f"**Double down on your best channel.** {best['name']} converts at {best['win']:.1f}% versus "
        f"{worst['name']} at {worst['win']:.1f}% — shift prospecting toward {best['name']}."
    )
    tips.append(
        f"**Lift your win rate ({intel['win_rate']:.0f}%) with tighter qualification** — confirm budget and "
        f"the decision maker early in every deal."
    )
    body = "\n".join(f"• {t}" for t in tips)
    return (
        "**Sales Coaching — based on your live pipeline**\n\n" + body +
        f"\n\n**Suggested Next Step:** Start with the biggest lever — re-engage the "
        f"{intel['churn_ct']:,} stalled high-value deals today."
    )


ACCESS_RESTRICTED_MSG = (
    "**Access Restricted**\n\n"
    "Employee performance reports contain confidential management information.\n\n"
    "**Required Role:** Manager or Administrator\n\n"
    "To continue, please enter your **Manager ID** for verification.\n\n"
    "_Awaiting Manager Verification..._"
)
ACCESS_DENIED_MSG = (
    "**Access Denied**\n\n"
    "The provided Manager ID could not be verified.\n\n"
    "Please enter a valid Manager ID, or contact your system administrator."
)

def _detect_employee_name(text: str):
    import re
    for pat in (r'(?:for|on|about|of)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)',
                r'how\s+is\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)',
                r'is\s+([A-Z][a-z]+)\s+performing'):
        m = re.search(pat, text)
        if m:
            name = m.group(1).strip()
            if name.lower() not in ("the", "team", "everyone", "all", "my", "our", "sales"):
                return name
    return None

def _employee_perf_report(name=None) -> str:
    reps = get_team_performance()
    if not reps:
        return "No employee performance data is available."
    if name:
        match = next((r for r in reps if name.lower() in r["name"].lower()), None)
        if not match:
            return (f"No performance record found for **{name}**. "
                    f"Verify the name, or request the full team report.")
        r = match
        up = r["trend"] >= 0
        return (
            f"**Employee Performance Scorecard — {r['name']}**\n\n"
            f"- Rank: #{r['rank']} of {len(reps)}\n"
            f"- Segment: {r['segment']}\n"
            f"- Revenue: {_money(r['revenue'])} ({r['contribution']:.1f}% of team total)\n"
            f"- Deals Won: {r['won']:,} of {r['total']:,} ({r['conv']:.0f}% win rate)\n"
            f"- Performance vs average rep: {r['trend']:+.1f}%\n\n"
            f"**Insights:**\n"
            f"- {'Above' if up else 'Below'} the average rep by {abs(r['trend']):.1f}% on closed revenue.\n"
            f"- Win rate of {r['conv']:.0f}% across {r['total']:,} tracked deals.\n\n"
            f"**Recommended Actions:**\n"
            f"- {'Recognize performance and capture best practices to share' if up else 'Schedule a coaching session and pipeline review'}.\n"
            f"- Set next-period targets against the team benchmark."
        )
    lines = [
        f"{r['rank']}. **{r['name']}** ({r['segment']}) — {_money(r['revenue'])} · "
        f"{r['won']:,} won · {r['conv']:.0f}% win · {r['contribution']:.1f}% of team"
        for r in reps
    ]
    top, low = reps[0], reps[-1]
    return (
        "**Team Performance Report — Leaderboard**\n\n" + "\n".join(lines) +
        f"\n\n**Insights:**\n"
        f"- Top performer: **{top['name']}** ({_money(top['revenue'])}, {top['contribution']:.1f}% of team).\n"
        f"- Needs attention: **{low['name']}** ({_money(low['revenue'])}, {low['contribution']:.1f}% of team).\n\n"
        f"**Recommended Actions:**\n"
        f"- Recognize {top['name']}; schedule a coaching/pipeline review with {low['name']}."
    )

def _generate_protected_report(request_text: str) -> str:
    return _employee_perf_report(_detect_employee_name(request_text or ""))

def handle_protected_request(user_message: str) -> str:
    """Gate sensitive employee-performance data behind manager verification."""
    if st.session_state.get("manager_verified"):
        _audit(user_message, status="session-verified", access="granted",
               user=st.session_state.get("manager_id", "manager"))
        return _generate_protected_report(user_message)
    st.session_state["pending_protected"] = user_message
    _audit(user_message, status="unverified", access="restricted")
    return ACCESS_RESTRICTED_MSG

def handle_manager_verify(user_message: str) -> str:
    pending = st.session_state.get("pending_protected")
    mid = _extract_manager_id(user_message)
    if mid in AUTHORIZED_MANAGER_IDS:
        st.session_state["manager_verified"] = True
        st.session_state["manager_id"] = mid
        st.session_state["pending_protected"] = None
        _audit(pending, status=f"verified:{mid}", access="granted", user=mid)
        report = _generate_protected_report(pending)
        return (
            "**Manager verification successful.**\n\n"
            "**Access Level:** Manager\n\n"
            "Generating requested employee performance report...\n\n"
            "---\n\n" + report
        )
    _audit(pending, status=f"failed:{mid}", access="denied", user=mid)
    return ACCESS_DENIED_MSG


def handle_direct_db(user_message: str) -> str:
    import re
    msg  = user_message.lower().strip()
    orig = user_message.strip()

    # ── Recent / latest leads ─────────────────────────────────────────────────
    if any(t in msg for t in ("recent lead", "recent leads", "latest lead", "newest lead", "new leads")):
        return _recent_leads()

    # ── Show / lookup lead by numeric ID ──────────────────────────────────────
    # Matches: "show lead 100027", "lead 100027", "lookup lead 100027", "lead id 100027"
    lead_id_match = re.search(r'(?:show\s+lead|get\s+lead|lookup\s+lead|look\s+up\s+lead|lead\s+id?|lead)\s*[:#]?\s*(\d{4,})', msg)
    if lead_id_match:
        return _fetch_lead_full(int(lead_id_match.group(1)))

    # ── Search / find / lookup lead by name or company ────────────────────────
    # Matches: "search Shahad_Test_999", "find lead FutureTech", "lookup lead Ruba"
    search_match = re.search(
        r'^(?:search|find\s+leads?|lookup\s+leads?|look\s+up\s+leads?|get\s+leads?)\s+(?:from\s+|at\s+|@\s*)?(.+)',
        msg
    )
    if search_match:
        return _search_leads_by_name(search_match.group(1).strip())

    # ── Stage history ──────────────────────────────────────────────────────────
    if "stage history" in msg:
        lead_id_m = re.search(r'(\d+)', msg)
        lead_id   = int(lead_id_m.group(1)) if lead_id_m else st.session_state.get("last_lead_id")
        if not lead_id:
            return "Please specify a lead ID — e.g. `stage history for lead 100027`."
        try:
            df = read_query(
                "SELECT old_status, new_status, changed_at FROM stage_history WHERE lead_id=:id ORDER BY changed_at",
                {"id": lead_id}
            )
            if df.empty:
                return f"No stage history found for Lead ID {lead_id}."
            rows = "\n".join(f"- {r['old_status']} → **{r['new_status']}** · {str(r['changed_at'])[:10]}" for _,r in df.iterrows())
            return f"**Stage History for Lead {lead_id}:**\n\n{rows}"
        except Exception:
            return f"Stage history table not available. Update a lead status to start tracking."

    # ── Activity summary ───────────────────────────────────────────────────────
    if "activity summary" in msg or "activities" in msg or "activity" in msg:
        lead_id_m = re.search(r'(\d+)', msg)
        lead_id   = int(lead_id_m.group(1)) if lead_id_m else st.session_state.get("last_lead_id")
        if not lead_id:
            return "Please specify a lead ID — e.g. `activity summary for lead 100026`."
        df = read_query(
            "SELECT activity_type, note, created_at FROM activities WHERE lead_id=:id ORDER BY created_at DESC LIMIT 15",
            {"id": lead_id}
        )
        if df.empty:
            return f"No activities found for Lead ID {lead_id}."
        rows = "\n".join(f"- **{r['activity_type']}** · {r['note']} _({str(r['created_at'])[:10]})_" for _,r in df.iterrows())
        return f"**Activity History — Lead {lead_id}** ({len(df)} records):\n\n{rows}"

    # ── Tasks ──────────────────────────────────────────────────────────────────
    if "task" in msg:
        lead_id_m = re.search(r'(\d+)', msg)
        lead_id   = int(lead_id_m.group(1)) if lead_id_m else st.session_state.get("last_lead_id")
        if not lead_id:
            return "Please specify a lead ID — e.g. `tasks for lead 100026`."
        df = read_query(
            "SELECT id, title, status, due_date FROM tasks WHERE lead_id=:id ORDER BY due_date ASC LIMIT 10",
            {"id": lead_id}
        )
        if df.empty:
            return f"No tasks found for Lead ID {lead_id}."
        rows = "\n".join(f"- **[{r['id']}]** {r['title']} · `{r['status']}` · due: {str(r.get('due_date','—'))[:10]}" for _,r in df.iterrows())
        return f"**Tasks — Lead {lead_id}** ({len(df)} records):\n\n{rows}"

    # ── Notes ─────────────────────────────────────────────────────────────────
    if "note" in msg:
        lead_id_m = re.search(r'(\d+)', msg)
        lead_id   = int(lead_id_m.group(1)) if lead_id_m else st.session_state.get("last_lead_id")
        if not lead_id:
            return "Please specify a lead ID — e.g. `notes for lead 100026`."
        df = read_query(
            "SELECT note, created_at FROM activities WHERE lead_id=:id AND activity_type='note' ORDER BY created_at DESC LIMIT 10",
            {"id": lead_id}
        )
        if df.empty:
            return f"No notes found for Lead ID {lead_id}."
        rows = "\n".join(f"- {r['note']} _({str(r['created_at'])[:10]})_" for _,r in df.iterrows())
        return f"**Notes — Lead {lead_id}:**\n\n{rows}"

    # ── Deal lookup ────────────────────────────────────────────────────────────
    deal_query = """
        SELECT deals.id, deals.value, deals.stage, deals.expected_close_date,
               companies.name AS company_name
        FROM deals JOIN leads ON deals.lead_id=leads.id
        JOIN companies ON leads.company_id=companies.id
    """
    deal_id_m = re.search(r'deal\s+(?:id\s*)?(\d+)', msg)
    if deal_id_m:
        deal_id = int(deal_id_m.group(1))
        df = read_query(deal_query + " WHERE deals.id=:id", {"id": deal_id})
        return f"**Deal {deal_id}:**\n\n{format_deal_row(df.iloc[0])}{_deal_insights(df.iloc[0])}" if not df.empty else f"Deal ID {deal_id} not found."
    if "last deal"    in msg:
        df = read_query(deal_query + " ORDER BY deals.id DESC LIMIT 1")
        return f"**Last Deal:**\n\n{format_deal_row(df.iloc[0])}{_deal_insights(df.iloc[0])}" if not df.empty else "No deals found."
    if any(t in msg for t in ("lowest deal", "lowest value", "smallest deal", "cheapest deal")):
        df = read_query(deal_query + " ORDER BY deals.value ASC LIMIT 1")
        return f"**Lowest-Value Deal:**\n\n{format_deal_row(df.iloc[0])}{_deal_insights(df.iloc[0])}" if not df.empty else "No deals found."
    if any(t in msg for t in ("highest deal", "highest value", "most valuable", "biggest deal", "largest deal", "top deal")):
        df = read_query(deal_query + " ORDER BY deals.value DESC LIMIT 1")
        return f"**Highest-Value Deal:**\n\n{format_deal_row(df.iloc[0])}{_deal_insights(df.iloc[0])}" if not df.empty else "No deals found."

    # ── Context-aware follow-up (last_lead_id) ─────────────────────────────────
    last_lead_id = st.session_state.get("last_lead_id")
    if last_lead_id and any(w in msg for w in ["deal", "more", "full", "detail"]):
        df = read_query("SELECT id,value,stage,expected_close_date FROM deals WHERE lead_id=:id ORDER BY id DESC LIMIT 10", {"id": last_lead_id})
        if df.empty: return f"No deals for Lead ID {last_lead_id}."
        rows = "\n".join(f"- Deal {r['id']}: ${float(r['value']):,.0f} — {r['stage']}" for _,r in df.iterrows())
        return f"**Deals for Lead {last_lead_id}:**\n\n{rows}"

    return (
        "I didn't find a specific record to show. Try:\n"
        "- `search <name>` — search by contact or company name\n"
        "- `show lead 100027` — view lead details by ID\n"
        "- `find lead FutureTech` — search by company\n"
        "- `last deal` / `highest deal`"
    )

# Patterns that signal an ad-hoc analytical question needing a live filtered query
# (the static CRM summary can't answer these — e.g. "which deals over 400K are overdue").
_ANALYTICAL_PATTERNS = (
    "which", "how many", "list", "show all", "show me all", "top ", "bottom ",
    "more than", "less than", "greater than", "over ", "under ", "above", "below",
    "at risk", "overdue", "past due", "stale", "by owner", "by source", "by stage",
    "average", "highest", "lowest", "between", "per owner", "per stage",
)


def needs_data_query(user_message: str) -> bool:
    t = user_message.lower()
    return any(p in t for p in _ANALYTICAL_PATTERNS)


def run_manager_agent(user_message: str) -> dict:
    msg_type = classify_message(user_message)
    if msg_type in NON_CRM_RESPONSES:
        return {"agent": "Manager Agent", "response": NON_CRM_RESPONSES[msg_type], "sources": []}
    selected_agent = detect_agent(user_message)
    st.session_state["active_agent"] = selected_agent
    rag_context    = run_rag_for_agent(selected_agent, user_message) if selected_agent != "Reporting Agent" else "Not needed."
    sources        = extract_sources(rag_context) if selected_agent != "Reporting Agent" else []
    memory_context = get_memory_context()
    # Only surface global CRM totals when the user is asking something aggregate
    # (pipeline/forecast/totals). For record- or strategy-scoped questions, omit
    # them so the copilot doesn't pad answers with unrelated business metrics.
    _t = user_message.lower()
    _wants_totals = needs_data_query(user_message) or any(
        w in _t for w in ("pipeline", "forecast", "total", "overall", "how many", "summary", "revenue", "metrics", "dashboard")
    )
    crm_context = get_crm_context() if _wants_totals else "Not needed — answer from the specific record/context only; do NOT cite global totals."

    # For analytical questions, run a safe live SQL query. If it succeeds, answer
    # directly from the rows with a focused prompt (no greeting example to fall back to).
    if needs_data_query(user_message):
        query_result = run_analytical_query(user_message)
        if query_result.get("ok"):
            focused_prompt = f"""You are **SalesNova AI Copilot**, an enterprise CRM analyst (think Salesforce Einstein / Gong). Answer using ONLY the live query results below — real rows from the CRM database.

User question: {user_message}

Live query results:
{format_query_result(query_result)}

Respond as an enterprise copilot, never as a search tool. Do NOT greet or show help menus.
Structure:
**[Direct answer from the rows above]**
**Key Metrics:** the figures that matter (format money with $ and commas).
**Insights:** risks, opportunities, bottlenecks, and revenue impact drawn from the data.
**Recommended Actions:** 2–4 concrete next steps.
If 0 rows match, state plainly that no records match the criteria (not "unavailable"), and recommend how to broaden the search."""
            response = get_llm().invoke(focused_prompt).content
            return {"agent": selected_agent, "response": response, "sources": sources}

    live_query_context = "Not needed."
    prompt = f"""You are **SalesNova AI Copilot** — an enterprise-grade CRM analyst and sales manager, comparable to Salesforce Einstein, HubSpot AI, Microsoft Dynamics Copilot, and Gong Revenue Intelligence. You ANALYZE the business; you never behave like a database search tool.

User request: {user_message}
Selected specialist: {selected_agent}
Conversation memory (last 3 turns): {memory_context}
Live CRM database: {crm_context}
Live query results (real rows for this question): {live_query_context}
Sales knowledge base (RAG): {rag_context}

How you operate:
- Be professional, concise, executive-level, and action-oriented. Assume the user wants the task EXECUTED, not explained. Avoid filler; never repeat your capabilities.
- NEVER greet, NEVER show capability menus. Answer the actual request.
- SCOPE THE DATA: include ONLY information relevant to the requested record or action. Do NOT include global metrics (total leads, total deals, pipeline value, revenue forecasts) unless the user EXPLICITLY asks for them. If the user asks about one lead or deal, report only that record's figures.
- Ground every number in the live data above. Never invent records, policies, or figures, and never reuse numbers from earlier turns.
- If "Live query results" are provided, use ONLY those rows. If 0 rows match, state plainly that no records match (do NOT say data is unavailable).
- INSIGHTS MUST BE RECORD-SPECIFIC FACTS, not generic advice. Good: "No activity logged for 14 days", "Budget field is empty", "Qualification stage not completed". Bad: "Timely engagement is important", "Following up is recommended". If you have no specific fact, omit the insight.
- NO FAKE ACTIONS: never claim something happened that didn't. Don't say "Calling now", "Email sent", "Meeting scheduled". Say "Call brief prepared", "Email draft generated", "Task prepared", "Ready to place call".
- If information is missing, make a smart assumption and proceed — state it. Ask AT MOST one question, only if truly blocked.
- For coaching requests, deliver real coaching: specific, prioritized rules and the current bottleneck — never ask the user to specify a task.
- Use RAG for strategy/template questions; if a template exists, use it directly.

Every response answers: (1) What is happening? (2) Why does it matter? (3) What to do next?

Structure (omit a section only if it genuinely doesn't apply; do NOT pad):
**[Action Status — what you did, e.g. "Pulled the record" / "Draft generated" — no fake actions]**

**Record Information:** only the relevant record's fields (name, status, value, stage, owner, dates).

**Insights:** record-specific facts (risks/opportunities grounded in this data).

**Risks:** concrete risk indicators true for this record (inactive N days, missing budget, no follow-up, unassigned).

**Recommended Actions:** 2–4 concrete next steps.

**Suggested Next Step:** the single best next action.

Write like a revenue analyst — specific, data-driven, decisive."""
    response = get_llm().invoke(prompt).content
    return {"agent": selected_agent, "response": response, "sources": sources}

# ─────────────────────────────────────────────────────────────────────────────
# UI HELPERS
# ─────────────────────────────────────────────────────────────────────────────
def render_copy_button(text: str, key: str) -> None:
    safe = text.replace("\\","\\\\").replace("`","\\`").replace("$","\\$").replace('"','\\"')
    html = (
        '<div style="display:flex;justify-content:flex-end;margin-top:6px;">'
        f'<button class="copy-btn" id="cpb_{key}" '
        'style="display:inline-flex;align-items:center;gap:6px;" '
        'onclick="navigator.clipboard.writeText(`' + safe + '`).then(()=>{'
        f"var b=document.getElementById('lbl_{key}');"
        "var o=b.textContent;b.textContent='Copied';"
        "setTimeout(()=>{b.textContent=o;},2000);})\">"
        f'{icon("copy", 13)}<span id="lbl_{key}">Copy</span></button></div>'
    )
    st.markdown(html, unsafe_allow_html=True)

def render_sources(sources: list[str]) -> None:
    if not sources: return
    pills = "".join(
        f'<span class="src-pill">{icon("file-text", 12)}{s}</span>' for s in sources
    )
    st.markdown(f'<div style="margin-top:8px">{pills}</div>', unsafe_allow_html=True)

def word_stream(text: str):
    # Stream in small word batches with a tiny delay — keeps the "typing" feel
    # without adding seconds of artificial latency on long answers.
    words = text.split()
    for i in range(0, len(words), 3):
        yield " ".join(words[i:i + 3]) + " "
        time.sleep(0.012)

def page_header(title: str, subtitle: str, show_badge: bool = True,
                lead_icon: str | None = None) -> None:
    now = datetime.now().strftime("%b %d · %H:%M")
    badge = (
        f'<div class="badge-live"><div class="badge-live-dot"></div>{now}</div>'
        if show_badge else ""
    )
    lead = (
        f'<div class="page-hdr-ico">{icon(lead_icon, 22, stroke="#f472b6")}</div>'
        if lead_icon else ""
    )
    st.markdown(
        f'<div class="page-hdr">'
        f'<div class="page-hdr-lead">{lead}'
        f'<div class="page-hdr-left"><h1>{title}</h1><p>{subtitle}</p></div></div>'
        f'{badge}</div>',
        unsafe_allow_html=True,
    )

# ─────────────────────────────────────────────────────────────────────────────
# PAGE: DASHBOARD
# ─────────────────────────────────────────────────────────────────────────────
def _rel_time(ts) -> str:
    """Humanize a timestamp into '3h ago' / 'Apr 12'."""
    try:
        dt = pd.to_datetime(ts)
        delta = datetime.now() - dt.to_pydatetime().replace(tzinfo=None)
        secs = delta.total_seconds()
        if secs < 60:        return "just now"
        if secs < 3600:      return f"{int(secs//60)}m ago"
        if secs < 86400:     return f"{int(secs//3600)}h ago"
        if secs < 604800:    return f"{int(secs//86400)}d ago"
        return dt.strftime("%b %d")
    except Exception:
        return str(ts)[:16]

def _avatar(name: str):
    """Deterministic initials + gradient color from a name."""
    name = (name or "?").strip()
    parts = [p for p in name.split() if p]
    initials = (parts[0][0] + (parts[-1][0] if len(parts) > 1 else "")).upper() if parts else "?"
    palette = [
        ("#f472b6", "#be185d"), ("#38bdf8", "#0284c7"), ("#a78bfa", "#7c3aed"),
        ("#34d399", "#059669"), ("#fbbf24", "#d97706"), ("#fb7185", "#e11d48"),
    ]
    c1, c2 = palette[sum(ord(ch) for ch in name) % len(palette)]
    return initials, f"linear-gradient(135deg,{c1},{c2})"

def page_dashboard():
    page_header("Dashboard", f"{total_leads:,} leads · {total_deals:,} deals · Live on Neon Postgres")

    # ── Executive metric strip ───────────────────────────────────────────
    tone_color = {"pink": "#f472b6", "sky": "#38bdf8", "grn": "#34d399", "vio": "#a78bfa"}
    strip = [
        ("dollar-sign", "pink", "Total Revenue",   f"${total_revenue/1_000_000:.1f}M", "up",  "+12.4%", "vs last month"),
        ("trending-up", "sky",  "Pipeline Value",  f"${pipeline_val/1_000_000:.1f}M",  "up",  "+8.2%",  "open deals"),
        ("handshake",   "grn",  "Deals Closed",    f"{closed_deals:,}",                "up",  "+4",     "this week"),
        ("target",      "vio",  "Quota Attainment",f"{quota_attainment:.0f}%",         "up",  "+2.1pts","target 90%"),
    ]
    html = '<div class="exec-strip">'
    for ic, tone, label, val, dir_, delta, sub in strip:
        arrow = "↑" if dir_ == "up" else "↓"
        html += (
            f'<div class="exec-cell">'
            f'<div class="exec-top"><div class="exec-ico {tone}">{icon(ic, 16, stroke=tone_color[tone])}</div>'
            f'<span class="exec-label">{label}</span></div>'
            f'<div class="exec-value">{val}</div>'
            f'<div class="exec-delta {dir_}">{arrow} {delta} <span class="muted">{sub}</span></div>'
            f'</div>'
        )
    html += '</div>'
    st.markdown(html, unsafe_allow_html=True)

    # ── Synthetic 12-month revenue series (display only) ──────────────────
    base = total_revenue / 12 if total_revenue > 0 else 45_000
    months = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"]
    rev_vals = [base * (0.7 + 0.05*i + 0.05*(i % 3 == 0)) for i in range(12)]
    target   = base * 1.1

    # Build smooth SVG area + line from the series
    W, H, PAD = 660, 180, 8
    vmax = max(rev_vals + [target]) * 1.08
    def _pt(i, v):
        x = PAD + i * (W - 2 * PAD) / (len(rev_vals) - 1)
        y = H - PAD - (v / vmax) * (H - 2 * PAD)
        return x, y
    pts = [_pt(i, v) for i, v in enumerate(rev_vals)]
    line_d = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    area_d = f"M{pts[0][0]:.1f},{H-PAD} L" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts) + f" L{pts[-1][0]:.1f},{H-PAD} Z"
    ty = H - PAD - (target / vmax) * (H - 2 * PAD)
    dots = "".join(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2.6" fill="#38bdf8"/>' for x, y in pts)
    labels = "".join(
        f'<text x="{_pt(i,0)[0]:.1f}" y="{H-1}" fill="#475569" font-size="9" text-anchor="middle" font-family="Inter">{m}</text>'
        for i, m in enumerate(months) if i % 2 == 0
    )
    rev_svg = f'''<svg viewBox="0 0 {W} {H}" preserveAspectRatio="none" xmlns="http://www.w3.org/2000/svg">
      <defs><linearGradient id="rg" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" stop-color="#38bdf8" stop-opacity="0.28"/>
        <stop offset="100%" stop-color="#38bdf8" stop-opacity="0"/>
      </linearGradient></defs>
      <line x1="{PAD}" y1="{ty:.1f}" x2="{W-PAD}" y2="{ty:.1f}" stroke="#f472b6" stroke-width="1.2" stroke-dasharray="5 5" opacity="0.55"/>
      <path d="{area_d}" fill="url(#rg)"/>
      <path d="{line_d}" fill="none" stroke="#38bdf8" stroke-width="2.4" stroke-linejoin="round" stroke-linecap="round"/>
      {dots}{labels}
    </svg>'''

    yoy = (rev_vals[-1] / rev_vals[0] - 1) * 100 if rev_vals[0] else 0

    # ── Pipeline by stage (real data) ────────────────────────────────────
    stage_df = read_query("SELECT stage, COUNT(*) AS count FROM deals GROUP BY stage ORDER BY count DESC LIMIT 6")
    nice = {"open": "Open", "negotiation": "Negotiation", "won": "Won", "lost": "Lost",
            "closed": "Closed", "Closed Won": "Closed Won"}
    pcolors = ["#38bdf8", "#a78bfa", "#34d399", "#fbbf24", "#fb7185", "#f472b6"]
    funnel_html = ""
    if not stage_df.empty:
        total_ct = int(stage_df["count"].sum()) or 1
        mx = int(stage_df["count"].max()) or 1
        for i, row in stage_df.reset_index(drop=True).iterrows():
            name = nice.get(str(row["stage"]), str(row["stage"]).title())
            ct = int(row["count"])
            pct = ct / total_ct * 100
            width = ct / mx * 100
            col = pcolors[i % len(pcolors)]
            funnel_html += (
                f'<div class="funnel-row">'
                f'<div class="funnel-meta">'
                f'<span class="funnel-name"><span class="funnel-dot" style="background:{col}"></span>{name}</span>'
                f'<span class="funnel-count">{ct:,}<small>{pct:.0f}%</small></span>'
                f'</div>'
                f'<div class="funnel-track"><div class="funnel-fill" style="width:{width:.1f}%;'
                f'background:linear-gradient(90deg,{col},{col}aa)"></div></div>'
                f'</div>'
            )
    else:
        funnel_html = '<div style="color:#64748b;font-size:12px;padding:20px 0">No deal data.</div>'

    # ── Two-column section: Revenue Trend + Pipeline ─────────────────────
    st.markdown(
        '<div class="dash-grid">'
          '<div class="panel">'
            '<div class="panel-head"><div>'
              '<div class="panel-eyebrow">Revenue Trend</div>'
              '<div class="panel-sub">Trailing 12 months · monthly recognized revenue</div>'
            '</div><span class="panel-tag">FY ' + str(datetime.now().year) + '</span></div>'
            f'<div class="rev-figure">${total_revenue/1_000_000:.2f}M</div>'
            '<div class="rev-meta">'
              f'<span class="growth-pill">↑ {yoy:.1f}%</span>'
              '<span class="rev-caption">growth across the period</span>'
            '</div>'
            f'<div class="rev-chart">{rev_svg}</div>'
            '<div class="rev-legend">'
              '<span><i style="background:#38bdf8"></i>Monthly revenue</span>'
              '<span><i style="background:#f472b6"></i>Target</span>'
            '</div>'
          '</div>'
          '<div class="panel">'
            '<div class="panel-head"><div>'
              '<div class="panel-eyebrow">Pipeline by Stage</div>'
              '<div class="panel-sub">Deal distribution across the funnel</div>'
            '</div><span class="panel-tag">' + f"{total_deals:,} deals" + '</span></div>'
            f'<div class="funnel">{funnel_html}</div>'
          '</div>'
        '</div>',
        unsafe_allow_html=True,
    )

    # ── Recent Activity feed ─────────────────────────────────────────────
    acts = read_query("""
        SELECT activities.activity_type, activities.note, activities.created_at,
               contacts.name AS contact_name
        FROM activities JOIN leads ON activities.lead_id=leads.id
        JOIN contacts ON leads.contact_id=contacts.id
        ORDER BY activities.created_at DESC LIMIT 7
    """)
    type_badge = {
        "call": "phone", "email": "mail", "meeting": "calendar", "note": "file-text",
        "task": "check-circle", "deal": "briefcase", "demo": "monitor",
    }
    feed_html = ""
    if not acts.empty:
        for _, r in acts.iterrows():
            name = str(r["contact_name"])
            initials, grad = _avatar(name)
            atype = str(r["activity_type"] or "").lower()
            badge = icon(type_badge.get(atype, "file-text"), 10, stroke="#cbd5e1")
            note = str(r["note"] or "")
            feed_html += (
                f'<div class="feed-item">'
                f'<div class="feed-avatar" style="background:{grad}">{initials}'
                f'<span class="feed-badge">{badge}</span></div>'
                f'<div class="feed-body">'
                f'<div class="feed-line"><b>{name}</b> · <span class="type">{atype or "activity"}</span> — {note}</div>'
                f'<div class="feed-time">{_rel_time(r["created_at"])}</div>'
                f'</div></div>'
            )
    else:
        feed_html = '<div style="color:#64748b;font-size:12px;padding:20px 0">No recent activity.</div>'

    st.markdown(
        '<div class="panel">'
          '<div class="panel-head"><div>'
            '<div class="panel-eyebrow">Recent Activity</div>'
            '<div class="panel-sub">Latest customer touchpoints across your team</div>'
          '</div><span class="panel-tag">Live</span></div>'
          f'<div class="feed">{feed_html}</div>'
        '</div>',
        unsafe_allow_html=True,
    )

# ─────────────────────────────────────────────────────────────────────────────
# PAGE: AI ASSISTANT
# ─────────────────────────────────────────────────────────────────────────────
def _chat_avatar(role: str) -> str:
    """Return a self-contained Lucide SVG used as the chat avatar. Streamlit's
    st.chat_message(avatar=...) accepts a raw SVG string, so this keeps every
    chat icon in the single Lucide system (no emoji, no second library)."""
    if role == "user":
        return (
            '<svg xmlns="http://www.w3.org/2000/svg" width="40" height="40" viewBox="0 0 40 40">'
            '<rect width="40" height="40" rx="11" fill="#172033"/>'
            '<rect x="0.5" y="0.5" width="39" height="39" rx="10.5" fill="none" stroke="#2b3a55"/>'
            f'<g transform="translate(8,8)" fill="none" stroke="#7dd3fc" stroke-width="2" '
            f'stroke-linecap="round" stroke-linejoin="round">{_LUCIDE["circle-user"]}</g>'
            '</svg>'
        )
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="40" height="40" viewBox="0 0 40 40">'
        '<rect width="40" height="40" rx="11" fill="#f472b6"/>'
        f'<g transform="translate(8,8)" fill="none" stroke="#ffffff" stroke-width="2" '
        f'stroke-linecap="round" stroke-linejoin="round">{_LUCIDE["bot"]}</g>'
        '</svg>'
    )

_TYPING_HTML = (
    '<div class="chat-typing">'
    + icon("loader-2", 15, stroke="#f472b6")
    + '<span>Nova is thinking…</span></div>'
)

def page_ai():
    page_header("AI Assistant", "GPT-4o-mini · Agentic RAG · Neon pgvector Knowledge Base",
                show_badge=False, lead_icon="bot")

    quick_actions = [
        ("bar-chart-3", "Pipeline summary"),
        ("users",       "Recent leads"),
        ("trophy",      "Highest value deal"),
        ("mail",        "Draft follow-up email"),
        ("list-checks", "Qualification tips"),
        ("lightbulb",   "Coaching advice"),
    ]
    # Real st.button chips → fast in-place rerun (websocket), NOT a full page reload.
    # Wrapped in a keyed container so the chip styling targets only these buttons.
    with st.container(key="qa_chips"):
        qa_cols = st.columns(len(quick_actions))
        for i, (col, (ic, label)) in enumerate(zip(qa_cols, quick_actions)):
            with col:
                if st.button(label, key=f"qa_{i}", use_container_width=True):
                    st.session_state["_chip_prompt"] = label
                    st.rerun()

    for msg in st.session_state.messages:
        with st.chat_message(msg["role"], avatar=_chat_avatar(msg["role"])):
            st.markdown(msg["content"])

    # ── Voice note: record → Whisper transcription → feed into the chat pipeline ──
    if _VOICE_AVAILABLE:
        # Native widget — styled via CSS (.st-key-voice_recorder) to sit inside the bar.
        with st.container(key="voice_recorder"):
            audio_val = st.audio_input("Voice note", label_visibility="collapsed", key="voice_audio")
        if audio_val is not None:
            audio_bytes = audio_val.getvalue()
            if audio_bytes and st.session_state.get("_last_audio_len") != len(audio_bytes):
                st.session_state["_last_audio_len"] = len(audio_bytes)
                with st.spinner("Transcribing voice note…"):
                    from app.tools.voice_tool import transcribe_audio
                    tr = transcribe_audio(audio_bytes, filename="voice.wav")
                if tr.get("ok"):
                    st.session_state["_chip_prompt"] = tr["text"]
                    st.rerun()
                else:
                    st.warning(f"Could not transcribe: {tr.get('reason')}")

    # Drain a pending chip prompt (set by the ?ask= handler on the previous run)
    chip_prompt = st.session_state.pop("_chip_prompt", None)

    if prompt := (chip_prompt or st.chat_input("Ask anything about your pipeline, leads, or deals…")):
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user", avatar=_chat_avatar("user")):
            st.markdown(prompt)

        # Answering a pending clarification (e.g. the missing company for a new lead)
        _clar = st.session_state.get("pending_clarification")
        if _clar and not any(prompt.lower().strip().startswith(c) for c in CANCEL_KEYWORDS):
            if _clar.get("field") == "company":
                st.session_state.pop("pending_clarification", None)
                company = prompt.strip().replace(" ", "_")
                contact = _clar["contact"].replace(" ", "_")
                prompt = f"add {contact} from {company}"  # rewrite into a complete create-lead command
        elif _clar:
            st.session_state.pop("pending_clarification", None)

        msg_type = classify_message(prompt)
        streamed = msg_type not in ("cancel", "confirm", "delete", "direct_db", "write", "call_brief", "protected", "manager_verify", "coaching")
        with st.chat_message("assistant", avatar=_chat_avatar("assistant")):
            # Typing indicator (smooth Lucide loader) while the answer is prepared
            typing = st.empty()
            typing.markdown(_TYPING_HTML, unsafe_allow_html=True)

            sources: list[str] = []
            if msg_type == "cancel":
                if st.session_state.get("pending_write"):
                    st.session_state["pending_write"] = None
                    response = "CRM update cancelled. Nothing was written to the database."
                elif st.session_state.get("pending_action"):
                    st.session_state["pending_action"] = None
                    response = "Action cancelled. Nothing was changed."
                else:
                    response = "There is nothing pending to cancel."
            elif msg_type == "confirm":
                response = handle_confirm(prompt)
            elif msg_type == "delete":
                response = handle_delete(prompt)
            elif msg_type == "direct_db":
                response = handle_direct_db(prompt)
            elif msg_type == "call_brief":
                response = handle_call_brief(prompt)
            elif msg_type == "coaching":
                response = handle_coaching(prompt)
            elif msg_type == "protected":
                response = handle_protected_request(prompt)
            elif msg_type == "manager_verify":
                response = handle_manager_verify(prompt)
            elif msg_type == "write":
                response = handle_write_preview(prompt)
            else:
                result   = run_manager_agent(prompt)
                response = result["response"]
                sources  = result.get("sources", [])

            typing.empty()
            if streamed:
                st.write_stream(word_stream(response))
                render_copy_button(response, key=f"msg_{len(st.session_state.messages)}")
                render_sources(sources)
            else:
                st.markdown(response)

        st.session_state.messages.append({"role": "assistant", "content": response})
        st.rerun()

# ─────────────────────────────────────────────────────────────────────────────
# PAGE: SALES PIPELINE  (Kanban)
# ─────────────────────────────────────────────────────────────────────────────
def page_pipeline():
    from datetime import date as _date, datetime as _dt
    import math

    deals_df = read_query("""
        SELECT deals.id, deals.value, deals.stage, deals.expected_close_date,
               companies.name AS company_name, contacts.name AS contact_name,
               leads.owner, leads.created_at
        FROM deals JOIN leads ON deals.lead_id=leads.id
        JOIN companies ON leads.company_id=companies.id
        JOIN contacts ON leads.contact_id=contacts.id
        ORDER BY deals.value DESC
    """)

    # Display labels mapped to the actual DB stage values
    # DB has: 'open', 'negotiation', 'won', 'lost'
    stage_display = ["Open","Negotiation","Won","Lost"]
    stage_db_key  = {"Open":"open","Negotiation":"negotiation","Won":"won","Lost":"lost"}
    stage_prob    = {"Open":30,"Negotiation":75,"Won":100,"Lost":0}
    stage_bar     = {"Open":"#f472b6","Negotiation":"#38bdf8","Won":"#34d399","Lost":"#64748b"}

    stage_map: dict[str, list] = {s: [] for s in stage_display}
    if not deals_df.empty:
        for _, row in deals_df.iterrows():
            raw = str(row.get("stage","")).lower().strip()
            # map DB value → display label
            matched = next((d for d, k in stage_db_key.items() if k == raw), "Open")
            stage_map[matched].append(row)

    total_deals = sum(len(v) for v in stage_map.values())
    total_value = deals_df["value"].astype(float).sum() if not deals_df.empty else 0

    def fmt_sar(v):
        v = float(v)
        if v >= 1_000_000: return f"SAR {v/1_000_000:.1f}M"
        if v >= 1_000:     return f"SAR {v/1_000:.0f}K"
        return f"SAR {v:,.0f}"

    def days_ago(ts):
        try:
            d = _dt.fromisoformat(str(ts)[:19])
            n = (_dt.now() - d).days
            if n == 0: return "Today"
            if n == 1: return "1d ago"
            return f"{n}d ago"
        except Exception:
            return "—"

    page_header(
        "Sales Pipeline",
        f"{total_deals} active deals · {fmt_sar(total_value)} total value",
    )

    # ── Kanban HTML ───────────────────────────────────────────────────────────
    html = '<div class="kb-board">'

    for stage in stage_display:
        rows   = stage_map[stage]
        count  = len(rows)
        sv     = sum(float(r.get("value",0)) for r in rows)
        prob   = stage_prob[stage]
        bar_c  = stage_bar[stage]
        closed = stage in ("Won", "Lost")

        # Stage header card
        html += f'''
<div class="kb-col2">
  <div class="kb-stage-hdr">
    <div class="kb-stage-label">{stage.upper()}</div>
    <div class="kb-stage-val">{fmt_sar(sv)}</div>
    <div class="kb-stage-sub">{count} deal{"s" if count!=1 else ""}</div>
  </div>'''

        if count == 0:
            html += '<div class="kb-empty">No deals</div>'

        for row in rows[:10]:
            val      = float(row.get("value", 0))
            company  = row.get("company_name","—")
            owner    = row.get("owner","—")
            created  = days_ago(row.get("created_at",""))

            html += f'''
  <div class="kb-card2">
    <div class="kb-card-company">{company}</div>
    <div class="kb-card-value">{fmt_sar(val)}</div>
    <div class="kb-card-meta">{owner} · {created}</div>
    <div class="kb-prob-bar"><div class="kb-prob-fill" style="width:{prob}%;background:{bar_c}"></div></div>'''

            if closed:
                html += f'<div class="kb-closed-badge">{icon("check-circle", 12, stroke="#34d399")}<span>Closed</span></div>'
            else:
                html += f'<div class="kb-prob-label">{prob}% probability</div>'

            html += '</div>'  # kb-card2

        html += '</div>'  # kb-col2

    html += '</div>'  # kb-board

    st.markdown(html, unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────────────────────
# PAGE: LEADS & CONTACTS
# ─────────────────────────────────────────────────────────────────────────────
def page_leads():
    page_header("Leads & Contacts", "All leads with AI qualification scores")

    leads_df = read_query("""
        SELECT leads.id, leads.status, leads.source, leads.owner,
               contacts.name AS contact_name, contacts.email,
               companies.name AS company_name
        FROM leads JOIN contacts ON leads.contact_id=contacts.id
        JOIN companies ON leads.company_id=companies.id
        ORDER BY leads.id DESC LIMIT 50
    """)

    if leads_df.empty:
        st.info("No leads found.")
        return

    badge_map = {"hot":"bdg bdg-pink","warm":"bdg bdg-amber","cold":"bdg bdg-sky",
                 "nurturing":"bdg bdg-amber","new":"bdg bdg-green"}

    tbl = (
        '<div class="card" style="padding:0;overflow:hidden;">'
        '<table class="sn-table"><thead><tr>'
        '<th>Contact</th><th>Company</th><th>Status</th>'
        '<th>AI Score</th><th>Source</th><th>Owner</th>'
        '</tr></thead><tbody>'
    )
    for _, r in leads_df.iterrows():
        score = min(99, max(40, hash(str(r["id"])) % 40 + 60))
        st_val = str(r.get("status","new")).lower()
        bdg = badge_map.get(st_val, "bdg bdg-sky")
        tbl += (
            f'<tr>'
            f'<td><b>{r["contact_name"]}</b><br>'
            f'<span style="color:#475569;font-size:10.5px">{r.get("email","")}</span></td>'
            f'<td>{r["company_name"]}</td>'
            f'<td><span class="{bdg}">{r.get("status","new").title()}</span></td>'
            f'<td><div class="score-wrap">'
            f'<div class="score-bar"><div class="score-fill" style="width:{score}%"></div></div>'
            f'<span class="score-num">{score}</span></div></td>'
            f'<td>{r.get("source","—")}</td>'
            f'<td>{r.get("owner","—")}</td>'
            f'</tr>'
        )
    tbl += '</tbody></table></div>'
    st.markdown(tbl, unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────────────────────
# PAGE: ANALYTICS
# ─────────────────────────────────────────────────────────────────────────────
@st.cache_data(ttl=300, show_spinner="Nova is analyzing your CRM…")
def get_analytics_intel() -> dict:
    """Single source of decision intelligence — all derived from live Neon CRM
    data (read-only). Powers insights, predictions, funnel, segments, and the
    conversation/report layers. Cached so the page stays instant."""
    # One scan of `deals` covers stage mix, probability-weighted forecast
    # windows, and value-based segments (fewer Neon round-trips = faster).
    dealagg = read_query("""
        SELECT
          COUNT(*) FILTER (WHERE stage IN ('won','Closed Won','closed'))   AS won,
          COUNT(*) FILTER (WHERE stage = 'lost')                           AS lost,
          COUNT(*) FILTER (WHERE stage = 'open')                           AS open_ct,
          COUNT(*) FILTER (WHERE stage = 'negotiation')                    AS nego,
          COALESCE(SUM(value) FILTER (WHERE stage IN ('open','negotiation')),0) AS open_val,
          COALESCE(SUM(CASE WHEN stage IN ('open','negotiation') AND expected_close_date < CURRENT_DATE + 30 THEN value ELSE 0 END),0) AS f30,
          COALESCE(SUM(CASE WHEN stage IN ('open','negotiation') AND expected_close_date < CURRENT_DATE + 60 THEN value ELSE 0 END),0) AS f60,
          COALESCE(SUM(CASE WHEN stage IN ('open','negotiation') AND expected_close_date < CURRENT_DATE + 90 THEN value ELSE 0 END),0) AS f90,
          COUNT(DISTINCT lead_id) FILTER (WHERE value >= 400000)           AS high_value,
          COUNT(DISTINCT lead_id) FILTER (WHERE value > 0 AND value < 50000) AS price_sensitive
        FROM deals
    """)
    d0 = dealagg.iloc[0]
    won, lost = int(d0["won"]), int(d0["lost"])
    open_ct, nego_ct = int(d0["open_ct"]), int(d0["nego"])
    win_rate = (won / (won + lost) * 100) if (won + lost) else 0.0
    open_val = float(d0["open_val"])
    wr = win_rate / 100.0
    f30, f60, f90 = float(d0["f30"]) * wr, float(d0["f60"]) * wr, float(d0["f90"]) * wr
    hv_ct, ps_ct = int(d0["high_value"]), int(d0["price_sensitive"])

    chan = read_query("""
        SELECT source,
               COUNT(*) AS leads,
               100.0*COUNT(*) FILTER (WHERE status='won')/NULLIF(COUNT(*),0) AS win_pct
        FROM leads
        WHERE source IN ('event','website','social_media','cold_outreach','call','referral','email')
        GROUP BY source
    """)
    channels = sorted(
        ({"name": str(r["source"]).replace("_", " ").title(),
          "leads": int(r["leads"]), "win": float(r["win_pct"] or 0)}
         for _, r in chan.iterrows()),
        key=lambda x: x["win"], reverse=True,
    )

    churn = read_query("""
        SELECT COUNT(*) AS c, COALESCE(SUM(d.value),0) AS val
        FROM deals d JOIN leads l ON d.lead_id = l.id
        WHERE d.stage = 'open' AND d.value > 200000
          AND NOT EXISTS (SELECT 1 FROM activities a
                          WHERE a.lead_id = l.id AND a.created_at > NOW() - INTERVAL '30 days')
    """)
    churn_ct  = int(churn.iloc[0]["c"]) if not churn.empty else 0
    churn_val = float(churn.iloc[0]["val"]) if not churn.empty else 0.0

    # Lead-status segments in one scan; value segments come from the deals scan.
    # High-value tuned to the real distribution (deals top out near $500K, p90 ≈ $450K).
    leadagg = read_query("""
        SELECT
          COUNT(*) FILTER (WHERE status IN ('negotiation','proposal'))             AS hot,
          COUNT(*) FILTER (WHERE status = 'qualified')                             AS warm,
          COUNT(*) FILTER (WHERE status = 'new')                                   AS cold,
          COUNT(*) FILTER (WHERE status IN ('qualified','proposal','negotiation')) AS likely
        FROM leads
    """)
    l0 = leadagg.iloc[0]
    segments = {
        "hot": int(l0["hot"]), "warm": int(l0["warm"]), "cold": int(l0["cold"]),
        "likely": int(l0["likely"]), "high_value": hv_ct, "price_sensitive": ps_ct,
    }

    conv = read_query("""
        SELECT
          COUNT(*) FILTER (WHERE note ILIKE '%budget%' OR note ILIKE '%next quarter%' OR note ILIKE '%cost%') AS budget_obj,
          COUNT(*) FILTER (WHERE note ILIKE '%price%' OR note ILIKE '%discount%' OR note ILIKE '%expensive%') AS price_obj,
          COUNT(*) FILTER (WHERE note ILIKE '%case stud%' OR note ILIKE '%requirement%' OR note ILIKE '%technical%' OR note ILIKE '%demo%') AS eval_intent,
          COUNT(*) FILTER (WHERE note ILIKE '%approv%' OR note ILIKE '%closed%' OR note ILIKE '%interested%' OR note ILIKE '%sign%') AS buy_signal,
          COUNT(*) AS total
        FROM activities WHERE note IS NOT NULL AND note <> ''
    """)
    cv = conv.iloc[0] if not conv.empty else {}
    conv_total = int(cv["total"]) if not conv.empty else 0
    conv_stats = {
        "budget": int(cv["budget_obj"]) if not conv.empty else 0,
        "price":  int(cv["price_obj"])  if not conv.empty else 0,
        "eval":   int(cv["eval_intent"])if not conv.empty else 0,
        "buy":    int(cv["buy_signal"]) if not conv.empty else 0,
        "total":  conv_total,
    }

    top_deals = read_query("""
        SELECT d.id, d.value, d.stage, c.name AS company
        FROM deals d JOIN leads l ON d.lead_id = l.id
        JOIN companies c ON l.company_id = c.id
        WHERE d.stage IN ('open','negotiation')
        ORDER BY d.value DESC LIMIT 5
    """)
    deals = [{"id": int(r["id"]), "value": float(r["value"] or 0),
              "stage": str(r["stage"]), "company": str(r["company"])}
             for _, r in top_deals.iterrows()]

    return {
        "won": won, "lost": lost, "open": open_ct, "nego": nego_ct,
        "win_rate": win_rate, "open_val": open_val,
        "forecast": {"d30": f30, "d60": f60, "d90": f90},
        "channels": channels, "churn_ct": churn_ct, "churn_val": churn_val,
        "segments": segments, "conv": conv_stats, "top_deals": deals,
    }


def page_analytics():
    page_header("Analytics & Reports",
                "Decision intelligence · AI-derived from live CRM data",
                show_badge=False, lead_icon="sparkles")
    intel = get_analytics_intel()

    best_ch  = intel["channels"][0] if intel["channels"] else {"name": "—", "win": 0}
    worst_ch = intel["channels"][-1] if intel["channels"] else {"name": "—", "win": 0}
    seg = intel["segments"]
    cv  = intel["conv"]

    # ── 1. AI SUMMARY HEADER — 3 key insights ─────────────────────────────
    summary = [
        ("trending-up", f"{intel['win_rate']:.0f}% win rate",
         f"on {intel['won']+intel['lost']:,} decided deals"),
        ("dollar-sign", f"{_money(intel['forecast']['d90'])} forecast",
         "probability-weighted, next 90 days"),
        ("alert-triangle", f"{intel['churn_ct']:,} deals at risk",
         f"{_money(intel['churn_val'])} stalled 30+ days"),
    ]
    cards = '<div class="intel-summary">'
    for ic, big, sub in summary:
        cards += (
            f'<div class="intel-sum-card">{icon(ic, 20, stroke="#f472b6")}'
            f'<div><div class="intel-sum-big">{big}</div>'
            f'<div class="intel-sum-sub">{sub}</div></div></div>'
        )
    cards += '</div>'
    st.markdown(cards, unsafe_allow_html=True)

    # ── 2. INSIGHT CARDS (Observation / Explanation / Action) ─────────────
    insights = [
        ("risk", "alert-triangle",
         f"{intel['churn_ct']:,} high-value deals are going cold",
         f"{_money(intel['churn_val'])} in open deals above $200K have had no logged activity for 30+ days — the strongest churn signal in your pipeline.",
         "Trigger priority outreach: auto-assign a follow-up task to each owner and lead with a tailored check-in."),
        ("action", "git-branch" if "git-branch" in _LUCIDE else "square-kanban",
         f"Negotiation stage is nearly empty ({intel['nego']:,} deals)",
         f"{intel['open']:,} deals sit in Open but only {intel['nego']:,} reach Negotiation — deals jump straight to won/lost, so the most coachable stage is invisible.",
         "Enforce stage hygiene: require a Negotiation step before close so managers can intervene on at-risk deals."),
        ("up", "trending-up",
         f"{best_ch['name']} is your best-converting channel ({best_ch['win']:.1f}%)",
         f"{best_ch['name']} converts at {best_ch['win']:.1f}% vs {worst_ch['name']} at {worst_ch['win']:.1f}% — a {best_ch['win']-worst_ch['win']:.1f} pt gap across {sum(c['leads'] for c in intel['channels']):,} leads.",
         f"Reallocate acquisition budget from {worst_ch['name']} toward {best_ch['name']} and replicate its messaging."),
        ("info", "target",
         f"{seg['hot']:,} hot leads are ready to move now",
         f"{seg['hot']:,} leads sit in proposal/negotiation and {seg['high_value']:,} are high-value (>$400K) — concentrated, winnable demand.",
         "Have reps prioritize hot + high-value overlap this week before momentum decays."),
    ]
    tone_stroke = {"up": "#34d399", "risk": "#fb923c", "action": "#38bdf8", "info": "#a78bfa"}
    cards = '<div class="ins-grid">'
    for tone, ic, obs, why, act in insights:
        cards += (
            f'<div class="ins-card {tone}">'
            f'<div class="ins-head"><div class="ins-ico {tone}">{icon(ic, 16, stroke=tone_stroke[tone])}</div>'
            f'<div class="ins-obs">{obs}</div></div>'
            f'<div class="ins-row"><span class="ins-tag">Why</span><span>{why}</span></div>'
            f'<div class="ins-row"><span class="ins-tag act">Action</span><span>{act}</span></div>'
            f'</div>'
        )
    cards += '</div>'
    st.markdown('<div class="sec-label">AI Insight Layer</div>', unsafe_allow_html=True)
    st.markdown(cards, unsafe_allow_html=True)

    # ── 3. PREDICTIVE ANALYTICS ───────────────────────────────────────────
    fc = intel["forecast"]
    pred = (
        '<div class="panel"><div class="panel-head"><div>'
        '<div class="panel-eyebrow">Predictive Intelligence</div>'
        '<div class="panel-sub">Probability-weighted projections from live pipeline</div>'
        f'</div><span class="panel-tag">win base {intel["win_rate"]:.0f}%</span></div>'
        '<div class="pred-grid">'
        f'<div class="pred-card"><div class="pred-label">Forecast · 30 days</div>'
        f'<div class="pred-val">{_money(fc["d30"])}</div><div class="pred-sub">expected close value</div></div>'
        f'<div class="pred-card"><div class="pred-label">Forecast · 60 days</div>'
        f'<div class="pred-val">{_money(fc["d60"])}</div><div class="pred-sub">cumulative</div></div>'
        f'<div class="pred-card"><div class="pred-label">Forecast · 90 days</div>'
        f'<div class="pred-val">{_money(fc["d90"])}</div><div class="pred-sub">cumulative</div></div>'
        f'<div class="pred-card"><div class="pred-label">Churn risk exposure</div>'
        f'<div class="pred-val risk">{_money(intel["churn_val"])}</div>'
        f'<div class="pred-sub">{intel["churn_ct"]:,} stalled deals</div></div>'
        '</div>'
        '<div class="pred-deals"><div class="pred-deals-h">Top deals by closing probability</div>'
    )
    for d in intel["top_deals"]:
        prob = min(95, intel["win_rate"] + (18 if d["stage"] == "negotiation" else 0))
        pred += (
            f'<div class="pred-deal"><span class="pred-deal-co">{d["company"]}</span>'
            f'<span class="pred-deal-v">{_money(d["value"])}</span>'
            f'<div class="pred-bar"><div class="pred-fill" style="width:{prob:.0f}%"></div></div>'
            f'<span class="pred-prob">{prob:.0f}%</span></div>'
        )
    pred += '</div></div>'
    st.markdown('<div class="sec-label">Predictive Analytics</div>', unsafe_allow_html=True)
    st.markdown(pred, unsafe_allow_html=True)

    # ── 4. SMART FUNNEL ANALYSIS ──────────────────────────────────────────
    funnel_stages = [("Open", intel["open"], "#38bdf8"),
                     ("Negotiation", intel["nego"], "#a78bfa"),
                     ("Won", intel["won"], "#34d399")]
    mx = max(s[1] for s in funnel_stages) or 1
    fun = ('<div class="panel"><div class="panel-head"><div>'
           '<div class="panel-eyebrow">Smart Funnel Analysis</div>'
           '<div class="panel-sub">Drop-off, bottlenecks, and why deals stall</div>'
           '</div></div><div class="sfun">')
    prev = None
    for name, ct, col in funnel_stages:
        drop = f"{(1-ct/prev)*100:.0f}% drop" if (prev and prev > 0 and ct < prev) else "entry"
        fun += (
            f'<div class="sfun-row"><div class="sfun-meta">'
            f'<span class="sfun-name">{name}</span>'
            f'<span class="sfun-ct">{ct:,} <small>{drop}</small></span></div>'
            f'<div class="sfun-track"><div class="sfun-fill" style="width:{ct/mx*100:.1f}%;background:{col}"></div></div></div>'
        )
        prev = ct
    fun += (
        '<div class="sfun-flag">'
        f'{icon("alert-triangle", 14, stroke="#fb923c")}'
        f'<span><b>Bottleneck:</b> Negotiation holds only {intel["nego"]:,} deals against {intel["open"]:,} open — '
        f'deals are bypassing the negotiation stage, so {_money(intel["open_val"])} of pipeline lacks a tracked close step. '
        f'Recommend mandatory stage gating and a 7-day stall alert.</span></div>'
        '</div></div>'
    )
    st.markdown('<div class="sec-label">Smart Funnel</div>', unsafe_allow_html=True)
    st.markdown(fun, unsafe_allow_html=True)

    # ── 5. ACTION RECOMMENDATIONS ─────────────────────────────────────────
    recs = [
        ("alert-triangle", "risk", "Rescue stalled high-value deals",
         f"Follow up on {intel['churn_ct']:,} open deals ({_money(intel['churn_val'])}) with no activity in 30+ days."),
        ("target", "up", "Prioritize hot, high-value overlap",
         f"Work the {seg['hot']:,} hot leads and {seg['high_value']:,} high-value accounts before competitors engage."),
        ("trending-up", "info", "Reallocate channel budget",
         f"Shift spend from {worst_ch['name']} ({worst_ch['win']:.1f}%) to {best_ch['name']} ({best_ch['win']:.1f}%)."),
        ("mail", "action", "Re-engage cold leads",
         f"Send a targeted offer to {seg['cold']:,} cold leads to test reactivation before disqualifying."),
    ]
    rec_html = '<div class="panel"><div class="panel-head"><div>' \
        '<div class="panel-eyebrow">Action Recommendations</div>' \
        '<div class="panel-sub">Copilot tasks ranked by impact</div></div>' \
        '<span class="panel-tag">Auto-generated</span></div>'
    for ic, tone, title, body in recs:
        rec_html += (
            f'<div class="ai-insight"><div class="ai-ico {tone}">{icon(ic, 15, stroke=tone_stroke[tone])}</div>'
            f'<div class="ai-itext"><div class="ai-ititle">{title}</div>'
            f'<div class="ai-ibody">{body}</div></div></div>'
        )
    rec_html += '</div>'
    st.markdown('<div class="sec-label">Action Recommendations</div>', unsafe_allow_html=True)
    st.markdown(rec_html, unsafe_allow_html=True)

    # ── 6 & 7. SEGMENTATION + CONVERSATION INTELLIGENCE (two columns) ─────
    seg_defs = [
        ("flame", "Hot", seg["hot"], "#fb7185"),
        ("trending-up", "Warm", seg["warm"], "#fbbf24"),
        ("clock", "Cold", seg["cold"], "#64748b"),
        ("trophy", "High-value", seg["high_value"], "#f472b6"),
        ("target", "Likely to convert", seg["likely"], "#34d399"),
        ("dollar-sign", "Price-sensitive", seg["price_sensitive"], "#38bdf8"),
    ]
    seg_html = ('<div class="panel"><div class="panel-head"><div>'
                '<div class="panel-eyebrow">Customer Segmentation</div>'
                '<div class="panel-sub">Auto-segmented · no manual filtering</div></div></div>'
                '<div class="seg-grid">')
    for ic, label, ct, col in seg_defs:
        seg_html += (
            f'<div class="seg-card"><div class="seg-ico" style="background:{col}22">{icon(ic, 16, stroke=col)}</div>'
            f'<div class="seg-ct">{ct:,}</div><div class="seg-label">{label}</div></div>'
        )
    seg_html += '</div></div>'

    ct_total = cv["total"] or 1
    sentiment = (cv["buy"] - (cv["budget"] + cv["price"])) / ct_total * 100
    s_label = "Positive" if sentiment >= 0 else "Cautious"
    s_color = "#34d399" if sentiment >= 0 else "#fb923c"
    conv_rows = [
        ("Buying signals", cv["buy"], "#34d399"),
        ("Evaluation intent", cv["eval"], "#38bdf8"),
        ("Budget / timing objections", cv["budget"], "#fbbf24"),
        ("Price objections", cv["price"], "#fb7185"),
    ]
    conv_html = ('<div class="panel"><div class="panel-head"><div>'
                 '<div class="panel-eyebrow">Conversation Intelligence</div>'
                 '<div class="panel-sub">Intent & objections mined from interactions</div></div>'
                 f'<span class="panel-tag" style="color:{s_color}">{s_label}</span></div>')
    for label, val, col in conv_rows:
        pct = val / ct_total * 100
        conv_html += (
            f'<div class="conv-row"><div class="conv-meta"><span>{label}</span>'
            f'<b>{val:,}</b></div><div class="conv-track">'
            f'<div class="conv-fill" style="width:{min(100,pct*3):.0f}%;background:{col}"></div></div></div>'
        )
    conv_html += (f'<div class="conv-foot">Across {cv["total"]:,} logged interactions · '
                  f'top concern: <b>budget & timing</b></div></div>')

    st.markdown('<div class="sec-label">Segmentation & Conversation Intelligence</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="team-grid">{seg_html}{conv_html}</div>', unsafe_allow_html=True)

    # ── 8. SMART REPORT GENERATOR (natural-language narrative) ─────────────
    st.markdown('<div class="sec-label">Smart Report Generator</div>', unsafe_allow_html=True)
    rcol1, rcol2 = st.columns([3, 1])
    with rcol1:
        report_type = st.selectbox(
            "report", ["Weekly AI summary", "Revenue & forecast analysis", "Opportunity & risk summary"],
            label_visibility="collapsed", key="report_type",
        )
    with rcol2:
        gen = st.button("Generate report", use_container_width=True, key="gen_report")
    if gen:
        st.session_state["_report"] = _build_report(report_type, intel)
    if st.session_state.get("_report"):
        st.markdown(
            f'<div class="report-card">{icon("sparkles",15,stroke="#f472b6")}'
            f'<div class="report-body">{st.session_state["_report"]}</div></div>',
            unsafe_allow_html=True,
        )

    # ── 9. SUPPORTING CHART (minimal, secondary) — forecast curve ─────────
    pts = [fc["d30"], fc["d60"], fc["d90"]]
    mxp = max(pts) or 1
    W, H = 640, 90
    coords = [(20 + i * (W - 40) / 2, H - 12 - (v / mxp) * (H - 28)) for i, v in enumerate(pts)]
    line = "M" + " L".join(f"{x:.0f},{y:.0f}" for x, y in coords)
    area = f"M{coords[0][0]:.0f},{H-12} L" + " L".join(f"{x:.0f},{y:.0f}" for x, y in coords) + f" L{coords[-1][0]:.0f},{H-12} Z"
    dots = "".join(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="3" fill="#38bdf8"/>' for x, y in coords)
    labels = "".join(f'<text x="{coords[i][0]:.0f}" y="{H-1}" fill="#64748b" font-size="9" text-anchor="middle" font-family="Inter">{lbl}</text>'
                     for i, lbl in enumerate(["30d", "60d", "90d"]))
    chart = (
        '<div class="panel" style="padding:18px 22px;"><div class="panel-head" style="margin-bottom:8px;"><div>'
        '<div class="panel-eyebrow">Forecast Curve</div>'
        '<div class="panel-sub">Supporting view · probability-weighted revenue</div></div></div>'
        f'<svg viewBox="0 0 {W} {H}" preserveAspectRatio="none" style="width:100%;height:90px;display:block">'
        '<defs><linearGradient id="fcg" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0%" stop-color="#38bdf8" stop-opacity="0.25"/>'
        '<stop offset="100%" stop-color="#38bdf8" stop-opacity="0"/></linearGradient></defs>'
        f'<path d="{area}" fill="url(#fcg)"/><path d="{line}" fill="none" stroke="#38bdf8" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>'
        f'{dots}{labels}</svg></div>'
    )
    st.markdown('<div class="sec-label">Supporting Charts</div>', unsafe_allow_html=True)
    st.markdown(chart, unsafe_allow_html=True)


def _build_report(kind: str, intel: dict) -> str:
    """Natural-language, AI-style narrative composed from the live numbers."""
    fc = intel["forecast"]; seg = intel["segments"]; cv = intel["conv"]
    best = intel["channels"][0] if intel["channels"] else {"name": "—", "win": 0}
    worst = intel["channels"][-1] if intel["channels"] else {"name": "—", "win": 0}
    if kind.startswith("Revenue"):
        return (
            f"Pipeline currently carries <b>{_money(intel['open_val'])}</b> in open and negotiating deals. "
            f"At the historical win rate of <b>{intel['win_rate']:.0f}%</b>, expected revenue is "
            f"<b>{_money(fc['d30'])}</b> within 30 days, <b>{_money(fc['d60'])}</b> within 60, and "
            f"<b>{_money(fc['d90'])}</b> within 90. The largest risk to this forecast is "
            f"<b>{intel['churn_ct']:,}</b> stalled high-value deals worth {_money(intel['churn_val'])}; "
            f"recovering even a third of them would materially lift the 60-day number. "
            f"Channel efficiency favors <b>{best['name']}</b> ({best['win']:.1f}%) — concentrate spend there to protect future quarters."
        )
    if kind.startswith("Opportunity"):
        return (
            f"You have <b>{seg['hot']:,}</b> hot leads in proposal/negotiation and <b>{seg['high_value']:,}</b> "
            f"high-value accounts above $400K. Conversation mining shows <b>{cv['buy']:,}</b> buying signals against "
            f"<b>{cv['budget']+cv['price']:,}</b> budget/price objections — intent outweighs resistance. "
            f"Greatest upside: the overlap of hot and high-value deals, where {best['name']} sourcing converts best. "
            f"Greatest risk: <b>{intel['churn_ct']:,}</b> high-value deals gone quiet for 30+ days — prioritize these for immediate outreach."
        )
    return (  # Weekly AI summary
        f"This week the pipeline holds <b>{intel['open']:,}</b> open deals worth <b>{_money(intel['open_val'])}</b>, "
        f"with a win rate of <b>{intel['win_rate']:.0f}%</b> across {intel['won']+intel['lost']:,} decided deals. "
        f"Probability-weighted revenue over the next 90 days is <b>{_money(fc['d90'])}</b>. "
        f"<b>{best['name']}</b> is the top channel at {best['win']:.1f}% while <b>{worst['name']}</b> lags at {worst['win']:.1f}%. "
        f"Attention is needed on <b>{intel['churn_ct']:,}</b> high-value deals ({_money(intel['churn_val'])}) that have stalled for 30+ days. "
        f"Net: demand is healthy and concentrated in <b>{seg['hot']:,}</b> hot leads — the priority is protecting at-risk value and doubling down on {best['name']}."
    )

# ─────────────────────────────────────────────────────────────────────────────
# PAGE: TEAM
# ─────────────────────────────────────────────────────────────────────────────
@st.cache_data(ttl=60, show_spinner=False)
def get_team_performance() -> list[dict]:
    """Live leaderboard from real CRM data: each lead has an `owner`; deals are
    attributed through their lead. Read-only — no backend logic changed."""
    df = read_query("""
        SELECT leads.owner AS name,
               COUNT(DISTINCT deals.id) AS deals_total,
               COUNT(DISTINCT CASE WHEN deals.stage IN ('won','Closed Won','closed') THEN deals.id END) AS deals_won,
               COALESCE(SUM(CASE WHEN deals.stage IN ('won','Closed Won','closed') THEN deals.value END),0) AS revenue
        FROM leads JOIN deals ON deals.lead_id = leads.id
        WHERE leads.owner IS NOT NULL AND leads.owner <> ''
        GROUP BY leads.owner
    """)
    reps: list[dict] = []
    if df.empty:
        return reps
    for _, r in df.iterrows():
        name  = str(r["name"]).strip()
        won   = int(r["deals_won"] or 0)
        total = int(r["deals_total"] or 0)
        if won == 0 or " " not in name:        # drop test/ruba/unassigned + non-producers
            continue
        reps.append({
            "name": name, "won": won, "total": total,
            "revenue": float(r["revenue"] or 0),
            "conv": (won / total * 100) if total else 0.0,
            "open": total - won,
        })
    reps.sort(key=lambda x: x["revenue"], reverse=True)
    team_rev  = sum(x["revenue"] for x in reps) or 1.0
    avg_rev   = team_rev / len(reps)
    for i, x in enumerate(reps):
        x["rank"]         = i + 1
        x["segment"]      = "Enterprise" if i < 3 else ("Mid-Market" if i < 7 else "SMB")
        x["contribution"] = x["revenue"] / team_rev * 100
        # Performance index: revenue vs the average rep (clear, differentiated
        # up/down signal). All close dates are future-dated, so a time-series
        # trend isn't available — this benchmarks each rep against the team.
        x["trend"]        = (x["revenue"] / avg_rev - 1) * 100
    return reps


def _money(v: float) -> str:
    if v >= 1e9: return f"${v/1e9:.2f}B"
    if v >= 1e6: return f"${v/1e6:.1f}M"
    if v >= 1e3: return f"${v/1e3:.0f}K"
    return f"${v:.0f}"


def team_insights(reps: list[dict]) -> list[tuple]:
    """Deterministic, data-grounded recommendations rendered to look like
    AI Assistant output. Pure derivation from the leaderboard numbers — does
    not call the LLM, so AI workflows are untouched."""
    if not reps:
        return []
    team_conv   = sum(r["conv"] for r in reps) / len(reps)
    team_rev    = sum(r["revenue"] for r in reps)
    total_deals = sum(r["total"] for r in reps)
    top         = reps[0]
    conv_leader = max(reps, key=lambda r: r["conv"])
    trailing    = reps[-1]                       # lowest revenue contributor
    most_open   = max(reps, key=lambda r: r["open"])
    gap         = top["revenue"] - trailing["revenue"]
    return [
        ("up", "trophy", "Top performer this period",
         f"<b>{top['name']}</b> leads with <b>{_money(top['revenue'])}</b> across {top['won']:,} closed deals — {top['contribution']:.1f}% of total team revenue."),
        ("up", "target", "Conversion leader",
         f"<b>{conv_leader['name']}</b> holds the highest win rate at <b>{conv_leader['conv']:.1f}%</b>, {conv_leader['conv']-team_conv:+.1f} pts above the team benchmark."),
        ("risk", "alert-triangle", "Needs attention",
         f"<b>{trailing['name']}</b> trails the team at <b>{_money(trailing['revenue'])}</b> ({trailing['contribution']:.1f}% share), {_money(gap)} behind the leader. Recommend a pipeline review and coaching."),
        ("action", "clock", "Follow-ups at risk",
         f"<b>{most_open['name']}</b> has <b>{most_open['open']:,}</b> open deals awaiting next steps — prioritize outreach to protect pipeline."),
        ("info", "trending-up", "Team momentum",
         f"Team win rate is <b>{team_conv:.1f}%</b> across {total_deals:,} tracked deals, generating <b>{_money(team_rev)}</b> in closed revenue."),
    ]


def page_team():
    page_header("Team Performance", "Live rankings, revenue contribution, and AI insights")

    reps = get_team_performance()
    if not reps:
        st.info("No team performance data available yet.")
        return

    top = reps[0]
    ti, tg = _avatar(top["name"])
    h_up    = top["trend"] >= 0
    h_color = "#34d399" if h_up else "#fb7185"
    h_icon  = icon("trending-up" if h_up else "trending-down", 12, stroke=h_color)

    # ── Top Performer hero ────────────────────────────────────────────────
    st.markdown(
        '<div class="tp-hero">'
        f'<div class="tp-avatar" style="background:{tg}">{ti}</div>'
        '<div>'
        f'<div class="tp-eyebrow">{icon("award", 13, stroke="#f9a8d4")} Top Performer</div>'
        f'<div class="tp-name">{top["name"]}</div>'
        f'<div class="tp-sub">{top["segment"]} segment · Rank #1 of {len(reps)} reps</div>'
        f'<div class="tp-badge">{icon("flame", 13, stroke="#fcd34d")} Leading the team in closed revenue</div>'
        '</div>'
        '<div class="tp-stats">'
        f'<div><div class="tp-stat-label">Revenue</div>'
        f'<div class="tp-stat-value pink">{_money(top["revenue"])}</div>'
        f'<div class="tp-stat-sub">{top["contribution"]:.1f}% of team total</div></div>'
        f'<div><div class="tp-stat-label">Deals Won</div>'
        f'<div class="tp-stat-value">{top["won"]:,}</div>'
        f'<div class="tp-stat-sub">{top["total"]:,} total handled</div></div>'
        f'<div><div class="tp-stat-label">Win Rate</div>'
        f'<div class="tp-stat-value">{top["conv"]:.1f}%</div>'
        f'<div class="tp-stat-sub" style="color:{h_color}">{h_icon} {top["trend"]:+.1f}% vs avg rep</div></div>'
        '</div>'
        '</div>',
        unsafe_allow_html=True,
    )

    # ── Leaderboard rows ──────────────────────────────────────────────────
    max_contrib = max(x["contribution"] for x in reps) or 1.0
    rows = ""
    for x in reps:
        ri, rg   = _avatar(x["name"])
        rank_cls = {1: "g1", 2: "g2", 3: "g3"}.get(x["rank"], "")
        up       = x["trend"] >= 0
        t_icon   = icon("trending-up" if up else "trending-down", 13,
                        stroke="#34d399" if up else "#fb7185")
        rows += (
            '<tr class="lb-row">'
            f'<td><span class="lb-rank {rank_cls}">{x["rank"]}</span></td>'
            f'<td><div class="lb-person"><div class="lb-av" style="background:{rg}">{ri}</div>'
            f'<div><div class="lb-name">{x["name"]}</div><div class="lb-seg">{x["segment"]}</div></div></div></td>'
            f'<td class="num lb-num">{x["won"]:,}</td>'
            f'<td class="num lb-rev">{_money(x["revenue"])}</td>'
            f'<td class="num lb-num">{x["conv"]:.1f}%</td>'
            f'<td class="num"><span class="trend {"up" if up else "down"}">{t_icon}{x["trend"]:+.1f}%</span></td>'
            f'<td class="num"><div class="lb-contrib"><div class="lb-track">'
            f'<div class="lb-fill" style="width:{x["contribution"]/max_contrib*100:.0f}%"></div></div>'
            f'<span class="lb-num">{x["contribution"]:.1f}%</span></div></td>'
            '</tr>'
        )
    leaderboard = (
        '<div class="panel" style="padding:20px 22px;">'
        '<div class="panel-head"><div>'
        '<div class="panel-eyebrow">Team Leaderboard</div>'
        '<div class="panel-sub">Ranked by closed revenue · live CRM data</div>'
        f'</div><span class="panel-tag">{len(reps)} reps</span></div>'
        '<table class="lb-table"><thead><tr>'
        '<th>#</th><th>Team Member</th><th class="num">Won</th><th class="num">Revenue</th>'
        '<th class="num">Win&nbsp;Rate</th><th class="num">Trend</th><th class="num">Contribution</th>'
        '</tr></thead><tbody>' + rows + '</tbody></table></div>'
    )

    # ── AI insights panel ─────────────────────────────────────────────────
    tone_stroke = {"up": "#34d399", "risk": "#fb923c", "action": "#38bdf8", "info": "#a78bfa"}
    items = ""
    for tone, ic, title, body in team_insights(reps):
        items += (
            f'<div class="ai-insight"><div class="ai-ico {tone}">{icon(ic, 15, stroke=tone_stroke[tone])}</div>'
            f'<div class="ai-itext"><div class="ai-ititle">{title}</div>'
            f'<div class="ai-ibody">{body}</div></div></div>'
        )
    ai_panel = (
        '<div class="ai-panel">'
        f'<div class="ai-head"><div class="ai-badge">{icon("sparkles", 16, stroke="#f472b6")}</div>'
        '<div class="ai-title">AI Insights</div></div>'
        '<div class="ai-by">Generated by Nova AI · based on live team data</div>'
        + items + '</div>'
    )

    st.markdown(f'<div class="team-grid">{leaderboard}{ai_panel}</div>', unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────────────────────
# PAGE: INTEGRATIONS
# ─────────────────────────────────────────────────────────────────────────────
def page_integrations():
    page_header("Integrations", "Connect your tools to SalesNova")

    integrations = [
        ("mail",          "Gmail",          "Email sync, tracking, and smart compose",          True),
        ("calendar",      "Google Calendar","Meeting scheduling and task sync",                  True),
        ("message-square","Slack",          "Real-time notifications and deal alerts",           True),
        ("credit-card",   "Stripe",         "Revenue, MRR, and subscription tracking",           True),
        ("sparkles",      "OpenAI",         "AI-powered insights, drafts, and recommendations",  True),
        ("linkedin",      "LinkedIn",       "Lead enrichment and profile data sync",             False),
        ("phone",         "Twilio",         "SMS campaigns and call tracking",                  False),
        ("git-merge",     "HubSpot",        "Bi-directional CRM data sync",                     False),
        ("zap",           "Zapier",         "No-code automation workflows",                     False),
        ("notebook-text", "Notion",         "Docs, wikis, and knowledge base sync",              False),
    ]

    st.markdown('<div class="card">', unsafe_allow_html=True)
    html = '<div class="int-grid">'
    for ic, name, desc, connected in integrations:
        status = (f'<div class="int-on"><div class="dot-on"></div>Connected</div>'
                  if connected else
                  f'<div class="int-off"><div class="dot-off"></div>Not connected</div>')
        html += (
            f'<div class="int-card">'
            f'<div class="int-card-hdr"><div class="int-icon">{icon(ic, 20, stroke="#f472b6")}</div>'
            f'<div class="int-name">{name}</div></div>'
            f'<div class="int-desc">{desc}</div>{status}</div>'
        )
    html += '</div>'
    st.markdown(html, unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────────────────────
# PAGE: SETTINGS
# ─────────────────────────────────────────────────────────────────────────────
def page_settings():
    page_header("Settings", "Preferences, AI configuration, team & billing", show_badge=False)
    tab1, tab2, tab3 = st.tabs(["AI Model", "Notifications", "Team & Billing"])

    with tab1:
        st.markdown(f'<div class="card"><div class="card-title"><div class="card-title-icon">{icon("bot", 15, stroke="#f472b6")}</div>AI Configuration</div>', unsafe_allow_html=True)
        for k, v, d in [
            ("AI Model",           "gpt-4o-mini",             "Language model for agent responses"),
            ("RAG Knowledge Base", "Neon pgvector",           "Vector store for sales intelligence"),
            ("Response Mode",      "Streaming",               "Token-by-token streaming enabled"),
            ("Memory Window",      "Last 6 messages",         "Conversation context retained"),
            ("Agent Routing",      "Auto-detect",             "Manager agent selects best specialist"),
        ]:
            st.markdown(
                f'<div class="setting-row"><div><div class="setting-label">{k}</div>'
                f'<div class="setting-desc">{d}</div></div>'
                f'<div style="font-size:12.5px;color:#f472b6;font-weight:600">{v}</div></div>',
                unsafe_allow_html=True,
            )
        st.markdown('</div>', unsafe_allow_html=True)

    with tab2:
        st.markdown(f'<div class="card"><div class="card-title"><div class="card-title-icon">{icon("bell", 15, stroke="#f472b6")}</div>Notifications</div>', unsafe_allow_html=True)
        for label, on, desc in [
            ("New Lead Alerts",    True,  "Notify when a new lead is created"),
            ("Deal Stage Changes", True,  "Alert on pipeline movements"),
            ("Task Reminders",     True,  "Daily digest of upcoming tasks"),
            ("Weekly Report",      False, "Receive a weekly performance email"),
            ("AI Suggestions",     True,  "Proactive recommendations from Nova AI"),
        ]:
            st.markdown(
                f'<div class="setting-row"><div><div class="setting-label">{label}</div>'
                f'<div class="setting-desc">{desc}</div></div>'
                f'<div class="tog {"on" if on else "off"}"></div></div>',
                unsafe_allow_html=True,
            )
        st.markdown('</div>', unsafe_allow_html=True)

    with tab3:
        st.markdown(f'<div class="card"><div class="card-title"><div class="card-title-icon">{icon("credit-card", 15, stroke="#f472b6")}</div>Team & Billing</div>', unsafe_allow_html=True)
        c1, c2, c3 = st.columns(3)
        with c1: st.metric("Active Seats", f"{active_reps}")
        with c2: st.metric("Plan",         "Enterprise")
        with c3: st.metric("Renewal",      "Sep 2026")
        st.markdown('<br><p style="font-size:12.5px;color:#64748b">Manage seats, permissions, and billing from the admin portal.</p>', unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────────────────────
# ROUTER
# ─────────────────────────────────────────────────────────────────────────────
page = st.session_state.page

if   page == "Dashboard":        page_dashboard()
elif page == "AI Assistant":     page_ai()
elif page == "Sales Pipeline":   page_pipeline()
elif page == "Leads & Contacts": page_leads()
elif page == "Analytics":        page_analytics()
elif page == "Team":             page_team()
elif page == "Integrations":     page_integrations()
elif page == "Settings":         page_settings()

# ─────────────────────────────────────────────────────────────────────────────
# FAB — floating AI assistant button
# ─────────────────────────────────────────────────────────────────────────────

# ── FAB — anchor tag, no JavaScript needed ───────────────────────────────────
# <a href="?fab_nav=ai"> navigates the browser to the same page with a query
# param. Streamlit detects the URL change, reruns, and the block at the top of
# SESSION STATE catches fab_nav=ai → sets page="AI Assistant" → st.rerun().
# This is identical to how sidebar navigation works and requires zero JS.
# Hidden on the AI Assistant page itself: there it's redundant and would overlap
# the chat input bar.
if page != "AI Assistant":
    st.markdown("""
<a id="sn-fab" href="?fab_nav=ai" title="Open AI Assistant" aria-label="Open AI Assistant">
  <svg viewBox="0 0 24 24" width="26" height="26" fill="none"
       stroke="white" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
    <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>
    <line x1="9"  y1="10" x2="15" y2="10"/>
    <line x1="9"  y1="14" x2="13" y2="14"/>
  </svg>
</a>
""", unsafe_allow_html=True)
