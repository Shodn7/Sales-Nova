from __future__ import annotations

import os
import time
import pandas as pd
import streamlit as st
from datetime import datetime

from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from langchain_openai import ChatOpenAI

from app.tools.rag_tools import (
    search_sales_knowledge,
    search_lead_qualification_knowledge,
    search_deal_management_knowledge,
    search_followup_knowledge,
    search_reporting_knowledge,
)

# ═══════════════════════════════════════════════════════════════════════════════
# INIT
# ═══════════════════════════════════════════════════════════════════════════════
load_dotenv()
DATABASE_URL = os.getenv("DATABASE_URL")

st.set_page_config(
    page_title="SalesNova · AI CRM",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ═══════════════════════════════════════════════════════════════════════════════
# DESIGN SYSTEM — CSS (from SalesNova Dashboard.html handoff)
# ═══════════════════════════════════════════════════════════════════════════════
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800;900&display=swap');

:root {
  --a: #f472b6;
  --ag: rgba(244,114,182,.22);
  --ad: rgba(244,114,182,.1);
  --bg: #04091c;
  --sb: #030817;
  --card: #071020;
  --card2: #050d1a;
  --t: #f1f5f9;
  --tm: #64748b;
  --td: #2e4455;
  --b: rgba(244,114,182,.1);
  --pk: #f43f8e;
  --in: #38bdf8;
  --or: #fb923c;
  --sky: #38bdf8;
}

*, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }

.stApp {
    background: #04091c !important;
    color: #f1f5f9;
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif !important;
}

#MainMenu, footer, header { visibility: hidden; }

.block-container {
    padding-top: 0 !important;
    padding-bottom: 1rem !important;
    max-width: 100% !important;
    padding-left: 1.5rem !important;
    padding-right: 1.5rem !important;
}

/* ── Sidebar — fixed ──────────────────────────────────── */
section[data-testid="stSidebar"] {
    background: #030817 !important;
    border-right: 1px solid rgba(244,114,182,.12) !important;
    width: 248px !important;
    position: fixed !important;
    top: 0 !important;
    left: 0 !important;
    height: 100vh !important;
    z-index: 100 !important;
    overflow-y: auto !important;
}
section[data-testid="stSidebar"] > div {
    padding-top: 0 !important;
    height: 100% !important;
}

.sb-logo {
    padding: 22px 20px 16px;
    border-bottom: 1px solid rgba(244,114,182,.08);
    margin-bottom: 8px;
}
.sb-logo-title {
    font-size: 20px;
    font-weight: 800;
    background: linear-gradient(135deg, #f472b6, #38bdf8);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    letter-spacing: -0.5px;
}
.sb-logo-sub {
    font-size: 10px;
    color: #4a6580;
    margin-top: 2px;
    letter-spacing: 0.05em;
}

.sb-section {
    font-size: 9px;
    font-weight: 700;
    color: #4a6580;
    text-transform: uppercase;
    letter-spacing: 0.13em;
    padding: 12px 20px 6px;
}

.nav-btn {
    display: flex;
    align-items: center;
    gap: 10px;
    width: 100%;
    padding: 9px 20px;
    background: transparent;
    border: none;
    border-left: 3px solid transparent;
    color: #64748b;
    font-size: 13px;
    font-weight: 500;
    cursor: pointer;
    transition: all 0.15s;
    text-align: left;
    font-family: 'Inter', sans-serif;
}
.nav-btn:hover {
    background: rgba(244,114,182,.06);
    color: #f9a8d4;
    border-left-color: rgba(244,114,182,.3);
}
.nav-btn.active {
    background: rgba(244,114,182,.1);
    border-left-color: #f472b6;
    color: #f1f5f9;
    font-weight: 600;
}
.nav-icon { font-size: 15px; width: 20px; }

.sb-footer {
    padding: 14px 20px;
    border-top: 1px solid rgba(244,114,182,.08);
    margin-top: 16px;
}
.sb-status {
    display: flex;
    align-items: center;
    gap: 8px;
    font-size: 11px;
    color: #4a6580;
}
.sb-status-dot {
    width: 7px; height: 7px;
    border-radius: 50%;
    background: #22c55e;
    box-shadow: 0 0 6px rgba(34,197,94,.6);
    animation: pulse-dot 2s infinite;
}
.sb-agent-pill {
    margin-top: 10px;
    padding: 8px 12px;
    background: rgba(244,114,182,.06);
    border: 1px solid rgba(244,114,182,.15);
    border-radius: 8px;
    font-size: 11px;
    color: #64748b;
}
.sb-agent-name {
    color: #f472b6;
    font-weight: 600;
    font-size: 12px;
    margin-top: 2px;
}

@keyframes pulse-dot {
    0%, 100% { opacity: 1; }
    50% { opacity: 0.4; }
}

/* ── Page header ──────────────────────────────────────── */
.page-hdr {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 20px 0 18px;
    border-bottom: 1px solid rgba(244,114,182,.08);
    margin-bottom: 24px;
}
.page-hdr-title {
    font-size: 22px;
    font-weight: 800;
    color: #f1f5f9;
    letter-spacing: -0.5px;
}
.page-hdr-sub {
    font-size: 13px;
    color: #64748b;
    margin-top: 3px;
}
.live-badge {
    display: flex;
    align-items: center;
    gap: 7px;
    background: rgba(34,197,94,.1);
    border: 1px solid rgba(34,197,94,.2);
    border-radius: 20px;
    padding: 6px 14px;
    font-size: 12px;
    font-weight: 600;
    color: #22c55e;
}
.live-dot {
    width: 7px; height: 7px;
    border-radius: 50%;
    background: #22c55e;
    box-shadow: 0 0 6px rgba(34,197,94,.6);
    animation: pulse-dot 2s infinite;
}

/* ── KPI Cards ────────────────────────────────────────── */
.kpi-grid {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 16px;
    margin-bottom: 24px;
}
.kpi {
    position: relative;
    background: linear-gradient(135deg, #071020, #050d1a);
    border: 1px solid rgba(244,114,182,.1);
    border-radius: 16px;
    padding: 20px;
    overflow: hidden;
    transition: transform .2s, box-shadow .2s;
}
.kpi::before {
    content: '';
    position: absolute;
    top: 0; left: 0; right: 0;
    height: 2px;
    background: linear-gradient(90deg, #f472b6, #38bdf8);
    opacity: 0.7;
}
.kpi:hover { transform: translateY(-2px); box-shadow: 0 8px 24px rgba(244,114,182,.12); }
.kpi-icon {
    font-size: 22px;
    margin-bottom: 10px;
    display: block;
}
.kpi-label {
    font-size: 11px;
    color: #64748b;
    font-weight: 500;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    margin-bottom: 6px;
}
.kpi-v {
    font-size: 28px;
    font-weight: 800;
    color: #f472b6;
    letter-spacing: -1px;
    line-height: 1;
}
.kpi-delta {
    font-size: 11px;
    color: #38bdf8;
    margin-top: 6px;
    font-weight: 500;
}

/* ── Cards ────────────────────────────────────────────── */
.sn-card {
    position: relative;
    background: linear-gradient(135deg, #071020, #050d1a);
    border: 1px solid rgba(244,114,182,.1);
    border-radius: 16px;
    padding: 20px;
    margin-bottom: 20px;
    overflow: hidden;
}
.sn-card::before {
    content: '';
    position: absolute;
    top: 0; left: 0; right: 0;
    height: 2px;
    background: linear-gradient(90deg, #f472b6, #38bdf8);
    opacity: 0.5;
}
.sn-card-title {
    font-size: 14px;
    font-weight: 700;
    color: #f1f5f9;
    margin-bottom: 16px;
    display: flex;
    align-items: center;
    gap: 8px;
}
.sn-card-title span { color: #f472b6; }

/* ── Kanban ───────────────────────────────────────────── */
.kanban-grid {
    display: grid;
    grid-template-columns: repeat(5, 1fr);
    gap: 12px;
    margin-bottom: 20px;
}
.kanban-col {
    background: #050d1a;
    border: 1px solid rgba(244,114,182,.07);
    border-radius: 12px;
    padding: 12px;
    min-height: 300px;
}
.kanban-col-hdr {
    font-size: 11px;
    font-weight: 700;
    color: #64748b;
    text-transform: uppercase;
    letter-spacing: 0.1em;
    margin-bottom: 10px;
    display: flex;
    justify-content: space-between;
    align-items: center;
}
.kanban-col-count {
    background: rgba(244,114,182,.15);
    color: #f472b6;
    border-radius: 10px;
    padding: 1px 7px;
    font-size: 10px;
}
.deal-card {
    background: #071020;
    border: 1px solid rgba(244,114,182,.07);
    border-radius: 8px;
    padding: 10px;
    margin-bottom: 8px;
    transition: border-color .15s;
}
.deal-card:hover { border-color: rgba(244,114,182,.25); }
.deal-co {
    font-size: 12px;
    font-weight: 600;
    color: #f1f5f9;
    margin-bottom: 3px;
}
.deal-val {
    font-size: 11px;
    color: #f472b6;
    font-weight: 700;
    margin-bottom: 6px;
}
.deal-prob-bar {
    height: 3px;
    border-radius: 2px;
    background: rgba(255,255,255,.07);
    overflow: hidden;
    margin-top: 4px;
}
.deal-prob-fill-green { height: 100%; background: #22c55e; }
.deal-prob-fill-orange { height: 100%; background: #fb923c; }
.deal-prob-fill-pink { height: 100%; background: #f472b6; }

/* ── Leads Table ──────────────────────────────────────── */
.dtable { width: 100%; border-collapse: collapse; }
.dtable th {
    font-size: 10px;
    font-weight: 700;
    color: #64748b;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    padding: 8px 12px;
    border-bottom: 1px solid rgba(244,114,182,.1);
    text-align: left;
}
.dtable td {
    padding: 10px 12px;
    font-size: 12px;
    color: #cbd5e1;
    border-bottom: 1px solid rgba(244,114,182,.05);
}
.dtable tr:hover td { background: rgba(244,114,182,.04); }
.score-bar {
    height: 4px;
    background: rgba(255,255,255,.07);
    border-radius: 3px;
    overflow: hidden;
    width: 80px;
    display: inline-block;
    vertical-align: middle;
    margin-right: 6px;
}
.score-fill { height: 100%; background: linear-gradient(90deg, #38bdf8, #f472b6); border-radius: 3px; }
.bdg {
    display: inline-block;
    padding: 2px 10px;
    border-radius: 20px;
    font-size: 10px;
    font-weight: 700;
    letter-spacing: 0.04em;
}
.bdg.bg { background: rgba(244,114,182,.15); color: #f472b6; border: 1px solid rgba(244,114,182,.25); }
.bdg.bp { background: rgba(244,63,142,.1); color: #f43f8e; border: 1px solid rgba(244,63,142,.2); }
.bdg.bo { background: rgba(251,146,60,.1); color: #fb923c; border: 1px solid rgba(251,146,60,.2); }
.bdg.bb { background: rgba(56,189,248,.1); color: #38bdf8; border: 1px solid rgba(56,189,248,.2); }
.bdg.bg2 { background: rgba(34,197,94,.1); color: #22c55e; border: 1px solid rgba(34,197,94,.2); }

/* ── Team Table ───────────────────────────────────────── */
.team-tbl { width: 100%; border-collapse: collapse; }
.team-tbl th {
    font-size: 10px; font-weight: 700; color: #64748b;
    text-transform: uppercase; letter-spacing: 0.08em;
    padding: 8px 12px; border-bottom: 1px solid rgba(244,114,182,.1);
    text-align: left;
}
.team-tbl td {
    padding: 11px 12px; font-size: 12px; color: #cbd5e1;
    border-bottom: 1px solid rgba(244,114,182,.05);
}
.team-tbl tr:hover td { background: rgba(244,114,182,.03); }
.quota-bar { height: 5px; background: rgba(255,255,255,.07); border-radius: 3px; overflow: hidden; width: 100px; }
.quota-fill { height: 100%; background: linear-gradient(90deg, #38bdf8, #f472b6); border-radius: 3px; }
.avatar {
    width: 28px; height: 28px;
    border-radius: 50%;
    background: linear-gradient(135deg, #f472b6, #38bdf8);
    display: inline-flex; align-items: center; justify-content: center;
    font-size: 11px; font-weight: 700; color: #fff;
    margin-right: 8px; vertical-align: middle;
}

/* ── Integration Cards ────────────────────────────────── */
.int-grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 14px;
}
.int-card {
    background: #050d1a;
    border: 1px solid rgba(244,114,182,.08);
    border-radius: 12px;
    padding: 16px;
    transition: border-color .15s;
}
.int-card:hover { border-color: rgba(244,114,182,.2); }
.int-card-hdr {
    display: flex;
    align-items: center;
    gap: 10px;
    margin-bottom: 8px;
}
.int-icon {
    width: 36px; height: 36px;
    border-radius: 8px;
    display: flex; align-items: center; justify-content: center;
    font-size: 18px;
    background: rgba(244,114,182,.08);
    flex-shrink: 0;
}
.int-name { font-size: 13px; font-weight: 700; color: #f1f5f9; }
.int-desc { font-size: 11px; color: #64748b; margin-bottom: 10px; line-height: 1.5; }
.int-status-on {
    display: inline-flex; align-items: center; gap: 5px;
    font-size: 10px; font-weight: 600; color: #22c55e;
}
.int-status-off {
    display: inline-flex; align-items: center; gap: 5px;
    font-size: 10px; font-weight: 600; color: #64748b;
}
.dot-on { width: 6px; height: 6px; border-radius: 50%; background: #22c55e; }
.dot-off { width: 6px; height: 6px; border-radius: 50%; background: #64748b; }

/* ── Settings ─────────────────────────────────────────── */
.settings-section { margin-bottom: 20px; }
.settings-row {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 14px 0;
    border-bottom: 1px solid rgba(244,114,182,.06);
}
.settings-label { font-size: 13px; font-weight: 500; color: #f1f5f9; }
.settings-desc { font-size: 11px; color: #64748b; margin-top: 2px; }
.tog {
    width: 40px; height: 22px;
    border-radius: 11px;
    display: inline-block;
    cursor: pointer;
    position: relative;
    transition: background .2s;
    flex-shrink: 0;
}
.tog.on { background: #f472b6; }
.tog.off { background: #2e4455; }
.tog::after {
    content: '';
    position: absolute;
    top: 3px;
    width: 16px; height: 16px;
    border-radius: 50%;
    background: #fff;
    transition: left .2s;
}
.tog.on::after { left: 21px; }
.tog.off::after { left: 3px; }

/* ── AI Chat page ─────────────────────────────────────── */
.chat-wrap {
    display: flex;
    flex-direction: column;
    height: calc(100vh - 200px);
    min-height: 400px;
}
.chat-msgs {
    flex: 1;
    overflow-y: auto;
    padding-right: 4px;
    margin-bottom: 12px;
}
.fbub {
    display: flex;
    gap: 10px;
    margin-bottom: 14px;
    align-items: flex-start;
}
.fbub.ai .bub-body {
    background: #071020;
    border: 1px solid rgba(244,114,182,.12);
    border-radius: 4px 14px 14px 14px;
    color: #cbd5e1;
    font-size: 13px;
    line-height: 1.6;
    padding: 12px 14px;
    max-width: 85%;
}
.fbub.usr {
    flex-direction: row-reverse;
}
.fbub.usr .bub-body {
    background: linear-gradient(135deg, #f472b6, #be185d);
    border-radius: 14px 4px 14px 14px;
    color: #fff;
    font-size: 13px;
    line-height: 1.6;
    padding: 12px 14px;
    max-width: 75%;
}
.bub-ava {
    width: 30px; height: 30px;
    border-radius: 50%;
    background: linear-gradient(135deg, #f472b6, #38bdf8);
    display: flex; align-items: center; justify-content: center;
    font-size: 14px;
    flex-shrink: 0;
}
.chips {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    margin-bottom: 14px;
}
.chip {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    background: rgba(244,114,182,.08);
    border: 1px solid rgba(244,114,182,.2);
    border-radius: 20px;
    padding: 6px 14px;
    font-size: 12px;
    color: #f9a8d4;
    cursor: pointer;
    transition: all .15s;
    font-family: 'Inter', sans-serif;
    font-weight: 500;
}
.chip:hover {
    background: rgba(244,114,182,.18);
    border-color: rgba(244,114,182,.4);
    color: #fff;
}

/* ── Copy button / sources ───────────────────────────── */
.copy-btn {
    background: rgba(244,114,182,.08);
    border: 1px solid rgba(244,114,182,.2);
    border-radius: 6px;
    padding: 4px 10px;
    font-size: 11px;
    color: #f9a8d4;
    cursor: pointer;
    transition: all .15s;
    font-family: 'Inter', sans-serif;
}
.copy-btn:hover { background: rgba(244,114,182,.18); }
.src-pill {
    display: inline-block;
    background: rgba(56,189,248,.08);
    border: 1px solid rgba(56,189,248,.2);
    border-radius: 12px;
    padding: 2px 10px;
    font-size: 10px;
    color: #38bdf8;
    margin-right: 5px;
    margin-top: 5px;
}
.source-wrap { margin-top: 8px; }

/* ── FAB ──────────────────────────────────────────────── */
#fab {
    position: fixed;
    bottom: 24px;
    right: 24px;
    width: 56px; height: 56px;
    border-radius: 50%;
    background: linear-gradient(135deg, #f472b6, #be185d);
    border: none;
    cursor: pointer;
    display: flex; align-items: center; justify-content: center;
    font-size: 22px;
    box-shadow: 0 6px 24px rgba(244,114,182,.4);
    z-index: 9999;
    transition: transform .2s, box-shadow .2s;
}
#fab:hover {
    transform: scale(1.08);
    box-shadow: 0 8px 32px rgba(244,114,182,.55);
}

/* ── Streamlit tweaks ─────────────────────────────────── */
div[data-testid="stChatInput"] textarea,
div[data-testid="stChatInput"] > div,
div[data-testid="stChatInput"] {
    background: #071020 !important;
    border: 1px solid rgba(244,114,182,.2) !important;
    border-radius: 12px !important;
    color: #f1f5f9 !important;
}
div[data-testid="stChatMessage"] {
    background: rgba(0,0,0,0) !important;
}

/* Sidebar nav buttons */
section[data-testid="stSidebar"] .stButton button {
    background: rgba(0,0,0,0) !important;
    border: none !important;
    border-left: 3px solid rgba(0,0,0,0) !important;
    border-radius: 0 !important;
    color: #64748b !important;
    font-size: 13px !important;
    font-weight: 500 !important;
    text-align: left !important;
    padding: 9px 20px !important;
    width: 100% !important;
    transition: all .15s !important;
    font-family: 'Inter', sans-serif !important;
    box-shadow: none !important;
}
section[data-testid="stSidebar"] .stButton button:hover {
    background: rgba(244,114,182,.06) !important;
    color: #f9a8d4 !important;
    border-left-color: rgba(244,114,182,.3) !important;
}
section[data-testid="stSidebar"] .stButton.nav-active button {
    background: rgba(244,114,182,.1) !important;
    border-left-color: #f472b6 !important;
    color: #f1f5f9 !important;
    font-weight: 600 !important;
}
section[data-testid="stSidebar"] [data-testid="stButton"] {
    margin: 0 !important;
    padding: 0 !important;
}

/* Non-nav sidebar buttons (Refresh) */
section[data-testid="stSidebar"] .refresh-btn button {
    background: rgba(244,114,182,.08) !important;
    border: 1px solid rgba(244,114,182,.2) !important;
    border-radius: 8px !important;
    color: #f9a8d4 !important;
    margin: 0 12px !important;
    width: calc(100% - 24px) !important;
}

/* Main content buttons */
.main .stButton button,
section[data-testid="stMain"] .stButton button {
    background: rgba(244,114,182,.1) !important;
    border: 1px solid rgba(244,114,182,.2) !important;
    color: #f9a8d4 !important;
    border-radius: 8px !important;
    font-family: 'Inter', sans-serif !important;
    font-weight: 500 !important;
    transition: all .15s !important;
}
.main .stButton button:hover,
section[data-testid="stMain"] .stButton button:hover {
    background: rgba(244,114,182,.2) !important;
    border-color: rgba(244,114,182,.4) !important;
    color: #fff !important;
}
.stTabs [data-baseweb="tab-list"] {
    background: transparent !important;
    border-bottom: 1px solid rgba(244,114,182,.1) !important;
    gap: 0;
}
.stTabs [data-baseweb="tab"] {
    background: transparent !important;
    color: #64748b !important;
    font-size: 13px !important;
    font-weight: 500 !important;
    padding: 10px 20px !important;
    border-bottom: 2px solid transparent !important;
}
.stTabs [aria-selected="true"] {
    color: #f472b6 !important;
    border-bottom: 2px solid #f472b6 !important;
}
.stTabs [data-baseweb="tab-panel"] {
    padding-top: 20px !important;
}
.stPlotlyChart { border-radius: 12px; overflow: hidden; }
div[data-testid="metric-container"] {
    background: linear-gradient(135deg, #071020, #050d1a) !important;
    border: 1px solid rgba(244,114,182,.1) !important;
    border-radius: 12px !important;
    padding: 14px !important;
}
div[data-testid="metric-container"] label {
    color: #64748b !important;
    font-size: 11px !important;
    text-transform: uppercase !important;
    letter-spacing: 0.08em !important;
}
div[data-testid="metric-container"] [data-testid="stMetricValue"] {
    color: #f472b6 !important;
    font-size: 24px !important;
    font-weight: 800 !important;
}
/* Sidebar radio hidden */
div[data-testid="stSidebar"] .stRadio { display: none; }
</style>
""", unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════════════════════════
# DATABASE & LLM
# ═══════════════════════════════════════════════════════════════════════════════
@st.cache_resource
def get_engine():
    if not DATABASE_URL:
        st.error("DATABASE_URL is missing in .env")
        st.stop()
    return create_engine(DATABASE_URL)

@st.cache_resource
def get_llm():
    return ChatOpenAI(model="gpt-4o-mini", temperature=0.2)

def read_query(query: str, params: dict | None = None) -> pd.DataFrame:
    try:
        with get_engine().connect() as conn:
            return pd.read_sql(text(query), conn, params=params)
    except Exception:
        return pd.DataFrame()

def execute_query(query: str, params: dict | None = None) -> None:
    with get_engine().begin() as conn:
        conn.execute(text(query), params or {})

def get_count(table_name: str) -> int:
    df = read_query(f"SELECT COUNT(*) AS count FROM {table_name}")
    if df.empty:
        return 0
    return int(df.iloc[0]["count"])

# ═══════════════════════════════════════════════════════════════════════════════
# METRICS
# ═══════════════════════════════════════════════════════════════════════════════
def get_pipeline_value() -> float:
    deals_df = read_query("SELECT * FROM deals WHERE stage = 'open'")
    if deals_df.empty:
        return 0.0
    for col in ["value", "amount", "deal_value", "estimated_value"]:
        if col in deals_df.columns:
            return float(deals_df[col].fillna(0).sum())
    return 0.0

def get_closed_deals_value_and_count():
    df = read_query("SELECT value, stage FROM deals WHERE stage IN ('Closed Won','won','closed')")
    if df.empty:
        return 0.0, 0
    return float(df["value"].fillna(0).sum()), len(df)

total_leads      = get_count("leads")
total_deals      = get_count("deals")
total_revenue, closed_deals = get_closed_deals_value_and_count()
pipeline_val     = get_pipeline_value()
conversion_rate  = (closed_deals / total_deals * 100) if total_deals > 0 else 24.5
active_reps      = 8
mrr              = total_revenue * 0.15
avg_deal_size    = (pipeline_val / total_deals) if total_deals > 0 else 0.0
quota_attainment = 84.2

# ═══════════════════════════════════════════════════════════════════════════════
# SESSION STATE
# ═══════════════════════════════════════════════════════════════════════════════
if "page" not in st.session_state:
    st.session_state.page = "Dashboard"
if "messages" not in st.session_state:
    st.session_state.messages = []
if "active_agent" not in st.session_state:
    st.session_state.active_agent = "Manager Agent"

# ═══════════════════════════════════════════════════════════════════════════════
# SIDEBAR
# ═══════════════════════════════════════════════════════════════════════════════
NAV_ITEMS = [
    ("Dashboard",        "📊"),
    ("AI Assistant",     "🤖"),
    ("Sales Pipeline",   "📈"),
    ("Leads & Contacts", "👤"),
    ("Analytics",        "📉"),
    ("Team",             "👥"),
    ("Integrations",     "🔌"),
    ("Settings",         "⚙️"),
]

with st.sidebar:
    st.markdown(
        '<div class="sb-logo">'
        '<div class="sb-logo-title">⚡ SalesNova</div>'
        '<div class="sb-logo-sub">AI-Powered CRM Platform</div>'
        '</div>',
        unsafe_allow_html=True,
    )
    st.markdown('<div class="sb-section">Navigation</div>', unsafe_allow_html=True)

    for label, icon in NAV_ITEMS:
        is_active = st.session_state.page == label
        # Inject per-button active style via a wrapping div with a unique key
        if is_active:
            st.markdown(
                f'<style>'
                f'div[data-testid="stSidebar"] [data-testid="stButton"]:has(button[kind="secondary"][id="nav_{label}"]) button,'
                f'section[data-testid="stSidebar"] div:has(> button#nav_{label}) button'
                f'{{ background: rgba(244,114,182,.1) !important; border-left: 3px solid #f472b6 !important;'
                f'color: #f1f5f9 !important; font-weight: 600 !important; }}</style>',
                unsafe_allow_html=True,
            )
        if st.button(f"{icon}  {label}", key=f"nav_{label}", use_container_width=True):
            st.session_state.page = label
            st.rerun()

    current_agent = st.session_state.active_agent
    st.markdown(
        f'<div class="sb-footer">'
        f'<div class="sb-status"><div class="sb-status-dot"></div> Nova AI · Online</div>'
        f'<div class="sb-agent-pill">Routing to<div class="sb-agent-name">{current_agent}</div></div>'
        f'</div>',
        unsafe_allow_html=True,
    )

    st.markdown("<br>", unsafe_allow_html=True)
    if st.button("🔄 Refresh Data", use_container_width=True, key="refresh_btn"):
        st.cache_resource.clear()
        st.rerun()

# ═══════════════════════════════════════════════════════════════════════════════
# AGENT LOGIC
# ═══════════════════════════════════════════════════════════════════════════════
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

def get_crm_context() -> str:
    low_df = read_query("""
        SELECT deals.id, deals.value, deals.stage, companies.name AS co
        FROM deals JOIN leads ON deals.lead_id = leads.id
        JOIN companies ON leads.company_id = companies.id
        ORDER BY deals.value ASC LIMIT 1
    """)
    high_df = read_query("""
        SELECT deals.id, deals.value, deals.stage, companies.name AS co
        FROM deals JOIN leads ON deals.lead_id = leads.id
        JOIN companies ON leads.company_id = companies.id
        ORDER BY deals.value DESC LIMIT 1
    """)
    lowest  = f"ID:{low_df.iloc[0]['id']} {low_df.iloc[0]['co']} ${low_df.iloc[0]['value']:,.0f}" if not low_df.empty else "N/A"
    highest = f"ID:{high_df.iloc[0]['id']} {high_df.iloc[0]['co']} ${high_df.iloc[0]['value']:,.0f}" if not high_df.empty else "N/A"
    return f"CRM: Leads={total_leads}, Deals={total_deals}, Pipeline=${pipeline_val:,.0f}, Lowest={lowest}, Highest={highest}"

def get_memory_context() -> str:
    msgs = st.session_state.get("messages", [])[-6:]
    return "\n".join(f"{m['role']}: {m['content']}" for m in msgs)

NON_CRM_RESPONSES = {
    "greeting": "Welcome to SalesNova! I can help you with leads, deals, pipeline analytics, and follow-ups. What would you like to explore?",
    "smalltalk": "I'm your SalesNova CRM assistant — specialising in leads, deals, pipeline analytics, and sales follow-ups.",
    "offtopic": "I focus on CRM tasks — leads, deals, pipeline, and follow-ups. Try asking about your sales pipeline or a specific lead.",
}

WRITE_KEYWORDS = [
    "add", "create", "new lead", "insert", "update", "move", "change stage",
    "log a call", "log call", "call with lead", "email lead", "log activity", "add note", "note for lead"]
DELETE_KEYWORDS  = ["delete", "remove", "drop"]
CONFIRM_KEYWORDS = ["yes", "confirm", "ok", "sure", "proceed", "do it", "go ahead"]
CANCEL_KEYWORDS  = ["cancel", "no", "stop", "nevermind", "never mind", "abort"]
DIRECT_DB_TRIGGERS = [
    "last deal", "lowest deal", "highest deal", "show deal", "show me deal",
    "deal", "deals", "last lead", "lowest lead", "highest lead",
    "show lead", "show me lead", "lead id", "deal id", "lead history",
    "find lead", "find leads", "activities", "activity",
    "tasks", "task", "notes", "note", "show tasks", "show notes",
]


def classify_message(user_message: str) -> str:
    msg = user_message.lower().strip()
    greetings = ["hi", "hello", "hey", "good morning", "good evening", "good afternoon", "salam", "مرحبا"]
    smalltalk = ["how are you", "what's up", "how do you do", "who are you", "what can you do"]

    has_pending = bool(st.session_state.get("pending_write") or st.session_state.get("pending_action"))
    if has_pending and any(msg == c or msg.startswith(c) for c in CANCEL_KEYWORDS):
        return "cancel"
    if any(msg == c or msg.startswith(c) for c in CONFIRM_KEYWORDS):
        return "confirm"
    if any(k in msg for k in DELETE_KEYWORDS):
        return "delete"
    if any(k in msg for k in WRITE_KEYWORDS):
        return "write"
    if any(t in msg for t in DIRECT_DB_TRIGGERS):
        return "direct_db"
    if any(msg == g or msg.startswith(g) for g in greetings):
        return "greeting"
    if any(s in msg for s in smalltalk):
        return "smalltalk"
    return "crm"


def needs_rag(agent_name: str, user_message: str) -> bool:
    always_rag = {"CRM Agent", "Lead Qualification Agent", "Follow-up Agent", "Deal Management Agent"}
    return agent_name in always_rag


def handle_delete(user_message: str) -> str:
    import re
    msg = user_message.lower()
    if "deal" in msg:
        if "last" in msg or "latest" in msg:
            df = read_query("SELECT id FROM deals ORDER BY id DESC LIMIT 1")
            if df.empty:
                return "No deals found to delete."
            deal_id = int(df.iloc[0]["id"])
            execute_query("DELETE FROM deals WHERE id = :id", {"id": deal_id})
            return f"✅ Deal ID {deal_id} has been deleted from the database."
        ids = re.findall(r'\b\d+\b', msg)
        if ids:
            deal_id = int(ids[0])
            execute_query("DELETE FROM deals WHERE id = :id", {"id": deal_id})
            return f"✅ Deal ID {deal_id} has been deleted from the database."
        return "Please specify which deal to delete — say 'delete deal ID 123' or 'delete the last deal'."
    if "lead" in msg:
        ids = re.findall(r'\b\d+\b', msg)
        if ids:
            lead_id = int(ids[0])
            execute_query("DELETE FROM leads WHERE id = :id", {"id": lead_id})
            return f"✅ Lead ID {lead_id} has been deleted from the database."
        return "Please specify which lead to delete — say 'delete lead ID 123'."
    return "Please specify what to delete — a deal or a lead, with its ID."


def handle_confirm(user_message: str) -> str:
    pending = st.session_state.get("pending_action")
    if pending and pending.get("type") == "delete_deal":
        deal_id = pending["deal_id"]
        execute_query("DELETE FROM deals WHERE id = :id", {"id": deal_id})
        st.session_state["pending_action"] = None
        return f"✅ Deal ID {deal_id} has been permanently deleted from the database."
    last = st.session_state.get("last_db_result")
    if last:
        return last
    return "What would you like to do? You can show deals, leads, reports, or add/delete records."


def format_agent_result(result: dict) -> str:
    if not isinstance(result, dict):
        return str(result)
    if result.get("status") == "validation_error":
        errors = "\n".join(f"- {e}" for e in result.get("errors", []))
        return f"⚠️ **Validation failed:**\n\n{errors}"
    if result.get("status") == "clarification_needed":
        return f"🤔 **Clarification needed.**\n\n{result.get('message', '')}"
    if result.get("error"):
        return f"❌ **Error:** {result['error']}"
    if "task_id" in result:
        return (f"✅ **Follow-up task created.**\n\n"
                f"- **Task ID:** {result.get('task_id')}\n"
                f"- **Lead ID:** {result.get('lead_id')}\n"
                f"- **Title:** {result.get('title')}\n"
                f"- **Due:** {result.get('due_date')}")
    if "activity_id" in result:
        return (f"✅ **Activity logged.**\n\n"
                f"- **Lead ID:** {result.get('lead_id')}\n"
                f"- **Type:** {result.get('activity_type')}\n"
                f"- **Note:** {result.get('note')}")
    if "deal_id" in result:
        action = "created" if result.get("created") else "updated"
        return (f"✅ **Deal {action}.**\n\n"
                f"- **Deal ID:** {result.get('deal_id')}\n"
                f"- **Stage:** {result.get('stage')}\n"
                f"- **Value:** {result.get('value')}")
    if "old_status" in result:
        return (f"✅ **Lead status updated.**\n\n"
                f"- **Lead ID:** {result.get('lead_id')}\n"
                f"- **{result.get('old_status')} → {result.get('new_status')}**")
    if result.get("created") is True and "lead_id" in result:
        return (f"✅ **Lead created successfully.**\n\n"
                f"- **Lead ID:** {result.get('lead_id')}\n"
                f"- **Status:** {result.get('status', 'new')}")
    if result.get("created") is False and "lead_id" in result:
        return (f"⚠️ **Lead already exists.**\n\n"
                f"{result.get('message', '')}\n\n"
                f"- **Existing Lead ID:** {result.get('lead_id')}")
    if result.get("updated") is False:
        return f"❌ {result.get('message', 'Record not found.')}"
    lines = [f"- **{k.replace('_', ' ').title()}:** {v}" for k, v in result.items()]
    return "✅ **Action completed.**\n\n" + "\n".join(lines)


def format_deal_row(r) -> str:
    return (f"- **Deal ID:** {r['id']}\n"
            f"- **Company:** {r['company_name']}\n"
            f"- **Value:** ${float(r['value']):,.0f}\n"
            f"- **Stage:** {r['stage']}\n"
            f"- **Close Date:** {r['expected_close_date'] or 'Not set'}")


def handle_direct_db(user_message: str) -> str:
    import re
    msg = user_message.lower()

    if "find lead" in msg or "find leads" in msg or "lead history" in msg:
        search_text = msg
        for phrase in ("find leads from", "find lead from", "find leads", "find lead",
                       "show lead history for", "lead history for"):
            search_text = search_text.replace(phrase, "")
        search_text = re.sub(r"\b(for|at)\b", "", search_text)
        search_text = re.sub(r"\s+", " ", search_text).strip()
        df = read_query("""
            SELECT leads.id, leads.status, leads.source, leads.owner, leads.created_at,
                   contacts.name AS contact_name, companies.name AS company_name
            FROM leads
            JOIN contacts ON leads.contact_id = contacts.id
            JOIN companies ON leads.company_id = companies.id
            WHERE LOWER(contacts.name) LIKE :q OR LOWER(companies.name) LIKE :q
            ORDER BY leads.id DESC LIMIT 10
        """, {"q": f"%{search_text.lower()}%"})
        if df.empty:
            return f"❌ No leads found for: {search_text}"
        st.session_state["last_lead_id"] = int(df.iloc[0]["id"])
        rows = [f"- **Lead ID:** {r['id']} | **Contact:** {r['contact_name']} | "
                f"**Company:** {r['company_name']} | **Status:** {r['status']} | **Owner:** {r['owner']}"
                for _, r in df.iterrows()]
        return "👤 **Lead Search Results:**\n\n" + "\n".join(rows)

    deal_query = """
        SELECT deals.id, deals.value, deals.stage, deals.expected_close_date,
               companies.name AS company_name
        FROM deals
        JOIN leads ON deals.lead_id = leads.id
        JOIN companies ON leads.company_id = companies.id
    """

    id_match = re.search(r'deal\s+id\s+(\d+)', msg)
    if id_match:
        deal_id = int(id_match.group(1))
        df = read_query(deal_query + " WHERE deals.id = :id", {"id": deal_id})
        if df.empty:
            return f"❌ Deal ID {deal_id} not found."
        return f"📋 **Deal ID {deal_id}:**\n\n{format_deal_row(df.iloc[0])}"

    if "last deal" in msg:
        df = read_query(deal_query + " ORDER BY deals.id DESC LIMIT 1")
        if df.empty: return "No deals found."
        return f"📋 **Last Deal:**\n\n{format_deal_row(df.iloc[0])}"
    if "lowest deal" in msg:
        df = read_query(deal_query + " ORDER BY deals.value ASC LIMIT 1")
        if df.empty: return "No deals found."
        return f"📋 **Lowest Deal by Value:**\n\n{format_deal_row(df.iloc[0])}"
    if "highest deal" in msg:
        df = read_query(deal_query + " ORDER BY deals.value DESC LIMIT 1")
        if df.empty: return "No deals found."
        return f"📋 **Highest Deal by Value:**\n\n{format_deal_row(df.iloc[0])}"

    lead_id_match = re.search(r'lead\s+id\s*[:#]?\s*(\d+)', msg)
    if lead_id_match:
        lead_id = int(lead_id_match.group(1))
        df = read_query("""
            SELECT leads.id, leads.status, leads.source, leads.owner, leads.created_at,
                   contacts.name AS contact_name, companies.name AS company_name
            FROM leads
            JOIN contacts  ON leads.contact_id  = contacts.id
            JOIN companies ON leads.company_id = companies.id
            WHERE leads.id = :id
        """, {"id": lead_id})
        if df.empty:
            return f"❌ Lead ID {lead_id} not found."
        r = df.iloc[0]
        st.session_state["last_lead_id"] = lead_id
        return (f"👤 **Lead ID {lead_id} Details:**\n\n"
                f"- **Contact:** {r['contact_name']}\n"
                f"- **Company:** {r['company_name']}\n"
                f"- **Status:** {r['status']}\n"
                f"- **Source:** {r['source']}\n"
                f"- **Owner:** {r['owner']}\n"
                f"- **Created At:** {r['created_at']}\n\n"
                f"Type **activities**, **tasks**, or **deals** to see more details.")

    last_lead_id = st.session_state.get("last_lead_id")
    if any(w in msg for w in ["activit", "task", "note", "deal"]) and last_lead_id:
        if "activit" in msg or "note" in msg:
            df = read_query("""
                SELECT activity_type, note, created_at FROM activities
                WHERE lead_id = :id ORDER BY created_at DESC LIMIT 10
            """, {"id": last_lead_id})
            if df.empty: return f"No activities found for Lead ID {last_lead_id}."
            rows = "\n".join(f"- **{r['activity_type']}**: {r['note']} _({r['created_at']})_" for _, r in df.iterrows())
            return f"📋 **Activities for Lead ID {last_lead_id}:**\n\n{rows}"
        if "task" in msg:
            df = read_query("""
                SELECT title, status, due_date FROM tasks
                WHERE lead_id = :id ORDER BY due_date ASC LIMIT 10
            """, {"id": last_lead_id})
            if df.empty: return f"No tasks found for Lead ID {last_lead_id}."
            rows = "\n".join(f"- **{r['title']}** — {r['status']} (due: {r['due_date']})" for _, r in df.iterrows())
            return f"✅ **Tasks for Lead ID {last_lead_id}:**\n\n{rows}"
        if "deal" in msg:
            df = read_query("""
                SELECT id, value, stage, expected_close_date FROM deals
                WHERE lead_id = :id ORDER BY id DESC LIMIT 10
            """, {"id": last_lead_id})
            if df.empty: return f"No deals found for Lead ID {last_lead_id}."
            rows = "\n".join(f"- Deal ID {r['id']}: ${float(r['value']):,.0f} — {r['stage']}" for _, r in df.iterrows())
            return f"💼 **Deals for Lead ID {last_lead_id}:**\n\n{rows}"

    return "Please specify what to show — last deal, lowest/highest deal, deal ID, lead ID, or 'activities'/'tasks' after viewing a lead."


def run_manager_agent(user_message: str) -> dict:
    msg_type = classify_message(user_message)
    if msg_type in NON_CRM_RESPONSES:
        return {"agent": "Manager Agent", "response": NON_CRM_RESPONSES[msg_type], "sources": []}

    selected_agent = detect_agent(user_message)
    st.session_state["active_agent"] = selected_agent

    rag_context = run_rag_for_agent(selected_agent, user_message) if selected_agent != "Reporting Agent" else "Not needed."
    sources     = extract_sources(rag_context) if selected_agent != "Reporting Agent" else []

    memory_context = get_memory_context()
    crm_context    = get_crm_context()

    prompt = f"""You are SalesNova CRM Assistant — a professional sales operations AI. Respond only about CRM tasks.
If the user sends a greeting or casual message, respond in one sentence and redirect to CRM tasks.

User request: {user_message}
Selected specialist agent: {selected_agent}
Conversation memory (last 3 turns): {memory_context}
Live CRM database: {crm_context}
Sales knowledge base (RAG): {rag_context}

Response rules:
- Always respond as a professional CRM assistant, not a general chatbot.
- Keep responses structured: use bullet points or short paragraphs.
- For CRM questions: reference the live database numbers above — never reuse numbers from prior turns.
- For sales strategy questions: use the RAG knowledge base above.
- Never invent leads, deals, or policies not in the context.
- If an email or follow-up template is available in RAG, use it directly.
- If something critical is missing, ask for only that one thing.
- End every response with a clear next action or question to move the sales process forward."""

    response = get_llm().invoke(prompt).content
    return {"agent": selected_agent, "response": response, "sources": sources}

# ═══════════════════════════════════════════════════════════════════════════════
# UI HELPERS
# ═══════════════════════════════════════════════════════════════════════════════
def render_copy_button(text: str, key: str) -> None:
    safe = text.replace("\\", "\\\\").replace("`", "\\`").replace("$", "\\$").replace('"', '\\"')
    html = (
        '<div style="display:flex;justify-content:flex-end;margin-top:5px;">'
        '<button class="copy-btn" id="cpb_' + key + '" onclick="navigator.clipboard.writeText(`' + safe + '`).then(()=>{'
        'var b=document.getElementById(\'cpb_' + key + '\');var orig=b.textContent;b.textContent=\'✓ Copied\';'
        'b.style.color=\'#10B981\';setTimeout(()=>{b.textContent=orig;b.style.color=\'\';},2000);})">📋 Copy</button>'
        '</div>'
    )
    st.markdown(html, unsafe_allow_html=True)

def render_sources(sources: list[str]) -> None:
    if not sources:
        return
    pills = "".join(f'<span class="src-pill">📄 {s}</span>' for s in sources)
    st.markdown(f'<div class="source-wrap">{pills}</div>', unsafe_allow_html=True)

def word_stream(text: str):
    for word in text.split():
        yield word + " "
        time.sleep(0.020)

# ═══════════════════════════════════════════════════════════════════════════════
# PAGE: DASHBOARD
# ═══════════════════════════════════════════════════════════════════════════════
def page_dashboard():
    import plotly.graph_objects as go

    now_str = datetime.now().strftime("%a, %b %d · %H:%M")
    st.markdown(
        '<div class="page-hdr">'
        '<div><div class="page-hdr-title">📊 Dashboard</div>'
        '<div class="page-hdr-sub">Welcome back — here\'s your sales overview</div></div>'
        f'<div class="live-badge"><div class="live-dot"></div> Live · {now_str}</div>'
        '</div>',
        unsafe_allow_html=True,
    )

    # KPI Cards
    kpi_data = [
        ("💰", "Total Revenue",     f"${total_revenue/1_000_000:.1f}M",    "+12.4% MoM"),
        ("📈", "Pipeline Value",    f"${pipeline_val/1_000_000:.1f}M",      "+8.2%"),
        ("👤", "Total Leads",       f"{total_leads:,}",                     "+34 this week"),
        ("🤝", "Deals Closed",      f"{closed_deals:,}",                    "+4 this week"),
        ("💹", "MRR",               f"${mrr/1_000:.0f}K",                   "+15.3%"),
        ("📊", "Conversion Rate",   f"{conversion_rate:.1f}%",              "+2.1%"),
        ("💼", "Avg Deal Size",     f"${avg_deal_size:,.0f}",               "Active deals"),
        ("🎯", "Quota Attainment",  f"{quota_attainment}%",                 "Target: 90%"),
    ]

    html = '<div class="kpi-grid">'
    for icon, label, val, delta in kpi_data:
        html += (
            f'<div class="kpi">'
            f'<span class="kpi-icon">{icon}</span>'
            f'<div class="kpi-label">{label}</div>'
            f'<div class="kpi-v">{val}</div>'
            f'<div class="kpi-delta">{delta}</div>'
            f'</div>'
        )
    html += '</div>'
    st.markdown(html, unsafe_allow_html=True)

    # Charts row
    col1, col2 = st.columns(2, gap="medium")

    with col1:
        st.markdown('<div class="sn-card"><div class="sn-card-title"><span>📈</span> Revenue Trend</div>', unsafe_allow_html=True)
        months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
        base = total_revenue / 12 if total_revenue > 0 else 45000
        revenue_vals = [base * (0.7 + 0.05 * i + 0.05 * (i % 3 == 0)) for i in range(12)]
        target_vals  = [base * 1.1] * 12
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=months, y=revenue_vals, name="Revenue",
            line=dict(color="#38bdf8", width=2.5),
            fill="tozeroy", fillcolor="rgba(56,189,248,.08)",
            mode="lines+markers", marker=dict(size=5, color="#38bdf8"),
        ))
        fig.add_trace(go.Scatter(
            x=months, y=target_vals, name="Target",
            line=dict(color="#f472b6", width=1.5, dash="dash"),
            mode="lines",
        ))
        fig.update_layout(
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            font=dict(color="#64748b", family="Inter", size=11),
            legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(color="#64748b")),
            margin=dict(l=0, r=0, t=10, b=0),
            height=220,
            xaxis=dict(showgrid=False, color="#2e4455"),
            yaxis=dict(showgrid=True, gridcolor="rgba(244,114,182,.06)", color="#2e4455"),
        )
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
        st.markdown('</div>', unsafe_allow_html=True)

    with col2:
        st.markdown('<div class="sn-card"><div class="sn-card-title"><span>📊</span> Pipeline by Stage</div>', unsafe_allow_html=True)
        stage_df = read_query("SELECT stage, COUNT(*) AS count FROM deals GROUP BY stage ORDER BY count DESC LIMIT 6")
        if not stage_df.empty:
            stages  = stage_df["stage"].tolist()
            counts  = stage_df["count"].tolist()
            colors  = ["#1e3a5f", "#1e4a6e", "#1a5c82", "#156ea0", "#0e7bbf", "#f472b6"][:len(stages)]
            fig2 = go.Figure(go.Bar(
                y=stages, x=counts, orientation="h",
                marker=dict(color=colors, line=dict(width=0)),
                text=counts, textposition="outside",
                textfont=dict(color="#64748b", size=11),
            ))
            fig2.update_layout(
                paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                font=dict(color="#64748b", family="Inter", size=11),
                margin=dict(l=0, r=30, t=10, b=0),
                height=220,
                xaxis=dict(showgrid=True, gridcolor="rgba(244,114,182,.06)", color="#2e4455"),
                yaxis=dict(showgrid=False, color="#64748b"),
            )
            st.plotly_chart(fig2, use_container_width=True, config={"displayModeBar": False})
        else:
            st.info("No deal data available.")
        st.markdown('</div>', unsafe_allow_html=True)

    # Recent activity
    st.markdown('<div class="sn-card"><div class="sn-card-title"><span>⚡</span> Recent Activity</div>', unsafe_allow_html=True)
    acts_df = read_query("""
        SELECT activities.activity_type, activities.note, activities.created_at,
               contacts.name AS contact_name
        FROM activities
        JOIN leads ON activities.lead_id = leads.id
        JOIN contacts ON leads.contact_id = contacts.id
        ORDER BY activities.created_at DESC LIMIT 6
    """)
    if not acts_df.empty:
        act_html = ""
        for _, r in acts_df.iterrows():
            act_html += (
                f'<div style="display:flex;gap:10px;align-items:flex-start;padding:8px 0;border-bottom:1px solid rgba(244,114,182,.05);">'
                f'<div style="width:7px;height:7px;border-radius:50%;background:#f472b6;box-shadow:0 0 6px rgba(244,114,182,.5);margin-top:5px;flex-shrink:0;"></div>'
                f'<div><div style="font-size:12px;color:#cbd5e1;">{r["activity_type"]} · <b style=\'color:#f9a8d4\'>{r["contact_name"]}</b> — {r["note"]}</div>'
                f'<div style="font-size:10px;color:#2e4455;margin-top:2px;">{str(r["created_at"])[:16]}</div></div>'
                f'</div>'
            )
        st.markdown(act_html, unsafe_allow_html=True)
    else:
        st.info("No recent activity.")
    st.markdown('</div>', unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════════════════════════
# PAGE: AI ASSISTANT
# ═══════════════════════════════════════════════════════════════════════════════
def page_ai():
    st.markdown(
        '<div class="page-hdr">'
        '<div><div class="page-hdr-title">🤖 AI Assistant</div>'
        '<div class="page-hdr-sub">Powered by GPT-4o-mini · Agentic RAG · FAISS Knowledge Base</div></div>'
        f'<div class="live-badge"><div class="live-dot"></div> {st.session_state.active_agent}</div>'
        '</div>',
        unsafe_allow_html=True,
    )

    # Quick action chips
    quick_actions = [
        ("📊", "Pipeline summary"),
        ("👤", "Show recent leads"),
        ("💼", "Highest value deal"),
        ("📧", "Draft follow-up email"),
        ("📈", "Qualification tips"),
        ("🎯", "Coaching advice"),
    ]
    chips_html = '<div class="chips">'
    for icon, label in quick_actions:
        chips_html += f'<button class="chip" onclick="parent.postMessage({{type:\'streamlit:setComponentValue\', value:\'{label}\'}}, \'*\')">{icon} {label}</button>'
    chips_html += '</div>'
    st.markdown(chips_html, unsafe_allow_html=True)

    # Chat history
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    # Input
    if prompt := st.chat_input("Ask anything about your CRM…"):
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        msg_type = classify_message(prompt)

        with st.chat_message("assistant"):
            if msg_type == "cancel":
                st.session_state["pending_write"] = None
                st.session_state["pending_action"] = None
                response = "Cancelled. What else can I help you with?"
                st.markdown(response)

            elif msg_type == "confirm":
                response = handle_confirm(prompt)
                st.markdown(response)

            elif msg_type == "delete":
                response = handle_delete(prompt)
                st.markdown(response)

            elif msg_type == "direct_db":
                response = handle_direct_db(prompt)
                st.markdown(response)

            else:
                result = run_manager_agent(prompt)
                response = result["response"]
                sources  = result.get("sources", [])
                st.write_stream(word_stream(response))
                render_copy_button(response, key=f"msg_{len(st.session_state.messages)}")
                render_sources(sources)

        st.session_state.messages.append({"role": "assistant", "content": response})
        st.rerun()

# ═══════════════════════════════════════════════════════════════════════════════
# PAGE: SALES PIPELINE (Kanban)
# ═══════════════════════════════════════════════════════════════════════════════
def page_pipeline():
    st.markdown(
        '<div class="page-hdr">'
        '<div><div class="page-hdr-title">📈 Sales Pipeline</div>'
        '<div class="page-hdr-sub">Kanban view of all active deals</div></div>'
        '</div>',
        unsafe_allow_html=True,
    )

    deals_df = read_query("""
        SELECT deals.id, deals.value, deals.stage, deals.expected_close_date,
               companies.name AS company_name,
               contacts.name AS contact_name
        FROM deals
        JOIN leads ON deals.lead_id = leads.id
        JOIN companies ON leads.company_id = companies.id
        JOIN contacts ON leads.contact_id = contacts.id
        ORDER BY deals.value DESC
    """)

    stages = ["Prospecting", "Qualification", "Proposal", "Negotiation", "Closed Won"]
    stage_map: dict[str, list] = {s: [] for s in stages}

    if not deals_df.empty:
        for _, row in deals_df.iterrows():
            stage = str(row.get("stage", "Prospecting"))
            if stage not in stage_map:
                stage = "Prospecting"
            stage_map[stage].append(row)

    cols = st.columns(5, gap="small")
    for i, (stage, col) in enumerate(zip(stages, cols)):
        with col:
            count = len(stage_map[stage])
            st.markdown(
                f'<div class="kanban-col">'
                f'<div class="kanban-col-hdr">{stage}<span class="kanban-col-count">{count}</span></div>',
                unsafe_allow_html=True,
            )
            if count == 0:
                st.markdown('<div style="font-size:11px;color:#2e4455;text-align:center;padding:20px 0;">No deals</div>', unsafe_allow_html=True)
            else:
                for row in stage_map[stage][:8]:
                    val = float(row.get("value", 0))
                    prob = min(100, max(0, (i + 1) * 20))
                    fill_cls = "deal-prob-fill-green" if prob > 60 else ("deal-prob-fill-orange" if prob > 30 else "deal-prob-fill-pink")
                    st.markdown(
                        f'<div class="deal-card">'
                        f'<div class="deal-co">{row["company_name"]}</div>'
                        f'<div class="deal-val">${val:,.0f}</div>'
                        f'<div style="font-size:10px;color:#2e4455;">{str(row.get("expected_close_date",""))[:10] or "—"}</div>'
                        f'<div class="deal-prob-bar"><div class="{fill_cls}" style="width:{prob}%"></div></div>'
                        f'</div>',
                        unsafe_allow_html=True,
                    )
            st.markdown('</div>', unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════════════════════════
# PAGE: LEADS & CONTACTS
# ═══════════════════════════════════════════════════════════════════════════════
def page_leads():
    st.markdown(
        '<div class="page-hdr">'
        '<div><div class="page-hdr-title">👤 Leads & Contacts</div>'
        '<div class="page-hdr-sub">All leads with AI qualification scores</div></div>'
        '</div>',
        unsafe_allow_html=True,
    )

    leads_df = read_query("""
        SELECT leads.id, leads.status, leads.source, leads.owner, leads.created_at,
               contacts.name AS contact_name, contacts.email,
               companies.name AS company_name
        FROM leads
        JOIN contacts ON leads.contact_id = contacts.id
        JOIN companies ON leads.company_id = companies.id
        ORDER BY leads.id DESC LIMIT 50
    """)

    if leads_df.empty:
        st.info("No leads found.")
        return

    status_badge = {
        "hot":      "bdg bg",
        "warm":     "bdg bp",
        "cold":     "bdg bb",
        "nurturing":"bdg bo",
        "new":      "bdg bg2",
    }

    tbl = (
        '<div class="sn-card" style="padding:0;overflow:hidden;">'
        '<table class="dtable">'
        '<thead><tr>'
        '<th>Contact</th><th>Company</th><th>Status</th>'
        '<th>AI Score</th><th>Source</th><th>Owner</th>'
        '</tr></thead><tbody>'
    )
    for _, r in leads_df.iterrows():
        score = hash(str(r["id"])) % 40 + 60
        score = min(99, max(40, score))
        st_val = str(r.get("status", "new")).lower()
        badge_cls = status_badge.get(st_val, "bdg bb")
        tbl += (
            f'<tr>'
            f'<td><b style="color:#f1f5f9">{r["contact_name"]}</b><br>'
            f'<span style="color:#64748b;font-size:10px">{r.get("email","")}</span></td>'
            f'<td>{r["company_name"]}</td>'
            f'<td><span class="{badge_cls}">{r.get("status","new").title()}</span></td>'
            f'<td><div class="score-bar"><div class="score-fill" style="width:{score}%"></div></div>'
            f'<span style="font-size:11px;color:#f472b6;font-weight:700">{score}</span></td>'
            f'<td style="color:#64748b">{r.get("source","—")}</td>'
            f'<td style="color:#64748b">{r.get("owner","—")}</td>'
            f'</tr>'
        )
    tbl += '</tbody></table></div>'
    st.markdown(tbl, unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════════════════════════
# PAGE: ANALYTICS
# ═══════════════════════════════════════════════════════════════════════════════
def page_analytics():
    import plotly.graph_objects as go

    st.markdown(
        '<div class="page-hdr">'
        '<div><div class="page-hdr-title">📉 Analytics & Reports</div>'
        '<div class="page-hdr-sub">Revenue, pipeline funnel, win-loss analysis</div></div>'
        '</div>',
        unsafe_allow_html=True,
    )

    tab1, tab2, tab3 = st.tabs(["Revenue", "Pipeline Funnel", "Win / Loss"])

    with tab1:
        st.markdown('<div class="sn-card"><div class="sn-card-title"><span>💹</span> Monthly Revenue</div>', unsafe_allow_html=True)
        months = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"]
        base = total_revenue / 12 if total_revenue > 0 else 42000
        vals = [base * (0.65 + 0.04 * i + 0.06 * (i % 4 == 0)) for i in range(12)]
        fig = go.Figure(go.Bar(
            x=months, y=vals,
            marker=dict(
                color=vals,
                colorscale=[[0, "#1e3a5f"], [0.5, "#38bdf8"], [1, "#f472b6"]],
                line=dict(width=0),
            ),
            text=[f"${v/1000:.0f}K" for v in vals],
            textposition="outside",
            textfont=dict(color="#64748b", size=10),
        ))
        fig.update_layout(
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            font=dict(color="#64748b", family="Inter", size=11),
            margin=dict(l=0, r=0, t=10, b=0), height=300,
            xaxis=dict(showgrid=False, color="#2e4455"),
            yaxis=dict(showgrid=True, gridcolor="rgba(244,114,182,.06)", color="#2e4455"),
        )
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
        st.markdown('</div>', unsafe_allow_html=True)

    with tab2:
        st.markdown('<div class="sn-card"><div class="sn-card-title"><span>📊</span> Pipeline Funnel</div>', unsafe_allow_html=True)
        stages = ["Prospecting", "Qualification", "Proposal", "Negotiation", "Closed Won"]
        counts_raw = []
        for s in stages:
            df = read_query("SELECT COUNT(*) AS c FROM deals WHERE stage = :s", {"s": s})
            counts_raw.append(int(df.iloc[0]["c"]) if not df.empty else 0)
        if sum(counts_raw) == 0:
            counts_raw = [120, 85, 52, 31, 18]
        fig2 = go.Figure(go.Funnel(
            y=stages, x=counts_raw,
            textinfo="value+percent initial",
            marker=dict(color=["#1e3a5f","#1a5c82","#0e7bbf","#38bdf8","#f472b6"]),
            textfont=dict(color="#f1f5f9"),
        ))
        fig2.update_layout(
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            font=dict(color="#64748b", family="Inter", size=12),
            margin=dict(l=0, r=0, t=10, b=0), height=300,
        )
        st.plotly_chart(fig2, use_container_width=True, config={"displayModeBar": False})
        st.markdown('</div>', unsafe_allow_html=True)

    with tab3:
        st.markdown('<div class="sn-card"><div class="sn-card-title"><span>🎯</span> Win / Loss Analysis</div>', unsafe_allow_html=True)
        win_count  = closed_deals or 18
        loss_count = max(5, int(win_count * 0.4))
        open_count = max(10, total_deals - win_count - loss_count)
        fig3 = go.Figure(go.Pie(
            labels=["Won", "Lost", "Open"],
            values=[win_count, loss_count, open_count],
            hole=0.55,
            marker=dict(colors=["#f472b6","#2e4455","#38bdf8"]),
            textfont=dict(color="#f1f5f9", size=12),
        ))
        fig3.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            font=dict(color="#64748b", family="Inter"),
            legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(color="#64748b")),
            margin=dict(l=0, r=0, t=10, b=0), height=300,
        )
        st.plotly_chart(fig3, use_container_width=True, config={"displayModeBar": False})
        st.markdown('</div>', unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════════════════════════
# PAGE: TEAM
# ═══════════════════════════════════════════════════════════════════════════════
def page_team():
    st.markdown(
        '<div class="page-hdr">'
        '<div><div class="page-hdr-title">👥 Team Performance</div>'
        '<div class="page-hdr-sub">Rep quotas, deals closed, and pipeline contribution</div></div>'
        '</div>',
        unsafe_allow_html=True,
    )

    reps = [
        ("Sarah Chen",   "Enterprise",  "$284K", "$320K",  89),
        ("Marcus Hill",  "Mid-Market",  "$196K", "$240K",  82),
        ("Aisha Patel",  "SMB",         "$143K", "$160K",  89),
        ("Tom Rivera",   "Enterprise",  "$312K", "$380K",  82),
        ("Emma Walsh",   "Mid-Market",  "$167K", "$200K",  84),
        ("James Park",   "SMB",         "$98K",  "$120K",  82),
        ("Leila Nasser", "Enterprise",  "$251K", "$300K",  84),
        ("Chris Okonkwo","Mid-Market",  "$134K", "$160K",  84),
    ]

    tbl = (
        '<div class="sn-card" style="padding:0;overflow:hidden;">'
        '<table class="team-tbl">'
        '<thead><tr>'
        '<th>Rep</th><th>Segment</th><th>Revenue</th><th>Quota</th><th>Attainment</th>'
        '</tr></thead><tbody>'
    )
    for name, seg, rev, quota, pct in reps:
        initials = "".join(p[0] for p in name.split()[:2])
        tbl += (
            f'<tr>'
            f'<td><span class="avatar">{initials}</span>'
            f'<b style="color:#f1f5f9">{name}</b></td>'
            f'<td style="color:#64748b">{seg}</td>'
            f'<td style="color:#f472b6;font-weight:700">{rev}</td>'
            f'<td style="color:#64748b">{quota}</td>'
            f'<td>'
            f'<div style="display:flex;align-items:center;gap:8px;">'
            f'<div class="quota-bar"><div class="quota-fill" style="width:{pct}%"></div></div>'
            f'<span style="font-size:12px;color:#38bdf8;font-weight:600">{pct}%</span>'
            f'</div></td>'
            f'</tr>'
        )
    tbl += '</tbody></table></div>'
    st.markdown(tbl, unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════════════════════════
# PAGE: INTEGRATIONS
# ═══════════════════════════════════════════════════════════════════════════════
def page_integrations():
    st.markdown(
        '<div class="page-hdr">'
        '<div><div class="page-hdr-title">🔌 Integrations</div>'
        '<div class="page-hdr-sub">Connect your tools to SalesNova</div></div>'
        '</div>',
        unsafe_allow_html=True,
    )

    integrations = [
        ("📧", "Gmail",         "Email sync and tracking",                    True),
        ("📅", "Google Calendar","Meeting and task scheduling",               True),
        ("💬", "Slack",         "Team notifications and alerts",              True),
        ("🔗", "LinkedIn",      "Lead enrichment from LinkedIn",              False),
        ("📞", "Twilio",        "SMS and voice call tracking",                False),
        ("📊", "HubSpot",       "Bi-directional CRM sync",                   False),
        ("💳", "Stripe",        "Revenue and subscription data",              True),
        ("🗂️", "Notion",        "Documentation and knowledge base",           False),
        ("📋", "Zapier",        "Automation workflows",                       False),
        ("🤖", "OpenAI",        "AI-powered insights and generation",         True),
    ]

    html = '<div class="int-grid">'
    for icon, name, desc, connected in integrations:
        status_html = (
            f'<span class="int-status-on"><span class="dot-on"></span> Connected</span>'
            if connected else
            f'<span class="int-status-off"><span class="dot-off"></span> Not connected</span>'
        )
        html += (
            f'<div class="int-card">'
            f'<div class="int-card-hdr"><div class="int-icon">{icon}</div>'
            f'<div class="int-name">{name}</div></div>'
            f'<div class="int-desc">{desc}</div>'
            f'{status_html}'
            f'</div>'
        )
    html += '</div>'
    st.markdown('<div class="sn-card">', unsafe_allow_html=True)
    st.markdown(html, unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════════════════════════
# PAGE: SETTINGS
# ═══════════════════════════════════════════════════════════════════════════════
def page_settings():
    st.markdown(
        '<div class="page-hdr">'
        '<div><div class="page-hdr-title">⚙️ Settings</div>'
        '<div class="page-hdr-sub">Configure SalesNova to your preferences</div></div>'
        '</div>',
        unsafe_allow_html=True,
    )

    tab1, tab2, tab3 = st.tabs(["AI Model", "Notifications", "Team & Billing"])

    with tab1:
        st.markdown('<div class="sn-card">', unsafe_allow_html=True)
        st.markdown('<div class="sn-card-title"><span>🤖</span> AI Configuration</div>', unsafe_allow_html=True)
        ai_settings = [
            ("AI Model",          "gpt-4o-mini",              "Model used for agent responses"),
            ("RAG Knowledge Base","FAISS — 5 indexes loaded",  "Vector store for sales knowledge"),
            ("Streaming",         "Enabled",                  "Stream token-by-token responses"),
            ("Memory Context",    "Last 6 messages",           "Conversation history window"),
        ]
        for k, v, d in ai_settings:
            st.markdown(
                f'<div class="settings-row">'
                f'<div><div class="settings-label">{k}</div>'
                f'<div class="settings-desc">{d}</div></div>'
                f'<div style="font-size:12px;color:#f472b6;font-weight:600">{v}</div>'
                f'</div>',
                unsafe_allow_html=True,
            )
        st.markdown('</div>', unsafe_allow_html=True)

    with tab2:
        st.markdown('<div class="sn-card">', unsafe_allow_html=True)
        st.markdown('<div class="sn-card-title"><span>🔔</span> Notification Preferences</div>', unsafe_allow_html=True)
        notif_settings = [
            ("New Lead Alerts",   True,  "Get notified when a new lead is added"),
            ("Deal Stage Changes",True,  "Alert when a deal moves to a new stage"),
            ("Task Reminders",    True,  "Daily digest of upcoming tasks"),
            ("Weekly Report",     False, "Receive a weekly performance summary"),
            ("AI Suggestions",    True,  "Proactive AI recommendations"),
        ]
        for label, on, desc in notif_settings:
            tog_cls = "tog on" if on else "tog off"
            st.markdown(
                f'<div class="settings-row">'
                f'<div><div class="settings-label">{label}</div>'
                f'<div class="settings-desc">{desc}</div></div>'
                f'<div class="{tog_cls}"></div>'
                f'</div>',
                unsafe_allow_html=True,
            )
        st.markdown('</div>', unsafe_allow_html=True)

    with tab3:
        st.markdown('<div class="sn-card">', unsafe_allow_html=True)
        st.markdown('<div class="sn-card-title"><span>💳</span> Team & Billing</div>', unsafe_allow_html=True)
        c1, c2, c3 = st.columns(3)
        with c1:
            st.metric("Active Seats", f"{active_reps}")
        with c2:
            st.metric("Plan", "Enterprise")
        with c3:
            st.metric("Next Renewal", "2026-09-01")
        st.markdown('<br><div style="font-size:12px;color:#64748b;">Manage team members, roles, and billing details from the admin portal.</div>', unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════════════════════════
# ROUTER
# ═══════════════════════════════════════════════════════════════════════════════
page = st.session_state.page

if page == "Dashboard":
    page_dashboard()
elif page == "AI Assistant":
    page_ai()
elif page == "Sales Pipeline":
    page_pipeline()
elif page == "Leads & Contacts":
    page_leads()
elif page == "Analytics":
    page_analytics()
elif page == "Team":
    page_team()
elif page == "Integrations":
    page_integrations()
elif page == "Settings":
    page_settings()

# ═══════════════════════════════════════════════════════════════════════════════
# FAB — floating AI button (hidden st.button triggered by JS)
# ═══════════════════════════════════════════════════════════════════════════════
st.markdown("""
<style>
/* Hide the real button but keep it clickable via JS */
div[data-testid="stButton"]:has(button[kind="secondary"][data-fab="true"]) {
    position: fixed !important;
    bottom: 24px !important;
    right: 24px !important;
    z-index: 9999 !important;
    width: 56px !important;
    height: 56px !important;
}
div[data-testid="stButton"]:has(button[kind="secondary"][data-fab="true"]) button {
    width: 56px !important;
    height: 56px !important;
    border-radius: 50% !important;
    background: linear-gradient(135deg, #f472b6, #be185d) !important;
    border: none !important;
    color: #fff !important;
    font-size: 22px !important;
    box-shadow: 0 6px 24px rgba(244,114,182,.5) !important;
    padding: 0 !important;
    cursor: pointer !important;
    transition: transform .2s, box-shadow .2s !important;
}
div[data-testid="stButton"]:has(button[kind="secondary"][data-fab="true"]) button:hover {
    transform: scale(1.08) !important;
    box-shadow: 0 8px 32px rgba(244,114,182,.65) !important;
    background: linear-gradient(135deg, #f472b6, #be185d) !important;
}
</style>
""", unsafe_allow_html=True)

if st.button("🤖", key="fab_btn", help="Open AI Assistant"):
    st.session_state.page = "AI Assistant"
    st.rerun()

# Inject data-fab attribute so CSS can target it
st.markdown("""
<script>
(function() {
    var btns = window.parent.document.querySelectorAll('button');
    btns.forEach(function(b) {
        if (b.textContent.trim() === '🤖') {
            b.setAttribute('data-fab', 'true');
            b.title = 'Open AI Assistant';
        }
    });
})();
</script>
""", unsafe_allow_html=True)
