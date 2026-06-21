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
# DESIGN SYSTEM — CSS
# ═══════════════════════════════════════════════════════════════════════════════
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&display=swap');

/* ── Base ─────────────────────────────────────────────── */
*, *::before, *::after { box-sizing: border-box; }

.stApp {
    background: radial-gradient(ellipse at 20% 0%, #0D1B3E 0%, #050D1F 45%, #090E1E 100%);
    color: #E2E8F0;
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif !important;
}

#MainMenu, footer, header { visibility: hidden; }

.block-container {
    padding-top: 1.25rem !important;
    padding-bottom: 2rem !important;
    max-width: 100% !important;
}

/* ── Sidebar ──────────────────────────────────────────── */
section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #060E22 0%, #08111E 100%) !important;
    border-right: 1px solid rgba(0,180,216,0.12) !important;
}
section[data-testid="stSidebar"] > div {
    padding-top: 0 !important;
}

.sb-brand {
    padding: 20px 16px 14px;
    border-bottom: 1px solid rgba(0,180,216,0.1);
    margin-bottom: 12px;
}
.sb-brand .logo-text {
    font-size: 24px;
    font-weight: 900;
    background: linear-gradient(135deg, #00D4FF 0%, #7B2FBE 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    letter-spacing: -0.5px;
    display: block;
}
.sb-brand .tagline {
    font-size: 10px;
    color: #334155;
    text-transform: uppercase;
    letter-spacing: 0.15em;
    margin-top: 3px;
    display: block;
}

.sb-section-label {
    font-size: 9.5px !important;
    font-weight: 800 !important;
    color: #1E293B !important;
    text-transform: uppercase !important;
    letter-spacing: 0.14em !important;
    padding: 0 6px !important;
    margin: 14px 0 5px !important;
    display: block;
}

/* Sidebar Radio */
.stRadio > div {
    gap: 1px !important;
    display: flex !important;
    flex-direction: column !important;
}
.stRadio > div > label {
    border-radius: 9px !important;
    padding: 10px 12px !important;
    color: #64748B !important;
    font-size: 13.5px !important;
    font-weight: 500 !important;
    width: 100% !important;
    cursor: pointer !important;
    transition: all 0.14s ease !important;
    border: 1px solid transparent !important;
    margin: 0 !important;
    display: flex !important;
    align-items: center !important;
}
.stRadio > div > label:hover {
    background: rgba(0,180,216,0.07) !important;
    color: #94A3B8 !important;
}
.stRadio > div [data-testid="stMarkdownContainer"] p {
    font-size: 13.5px !important;
    margin: 0 !important;
}

/* Active-agent pill */
.agent-pill {
    background: linear-gradient(135deg, rgba(0,119,182,0.18), rgba(0,180,216,0.18));
    border: 1px solid rgba(0,180,216,0.35);
    border-radius: 12px;
    padding: 10px 12px;
    display: flex;
    align-items: center;
    gap: 9px;
    margin: 6px 0;
}
.agent-pill .pulse-dot {
    width: 7px; height: 7px;
    border-radius: 50%;
    background: #10B981;
    box-shadow: 0 0 8px rgba(16,185,129,0.8);
    flex-shrink: 0;
    animation: pulse-glow 2s ease-in-out infinite;
}
.agent-pill .agent-info .lbl {
    font-size: 9.5px;
    color: #334155;
    text-transform: uppercase;
    letter-spacing: 0.1em;
}
.agent-pill .agent-info .name {
    font-size: 12.5px;
    font-weight: 700;
    color: #00B4D8;
    line-height: 1.3;
    margin-top: 1px;
}

@keyframes pulse-glow {
    0%, 100% { box-shadow: 0 0 6px rgba(16,185,129,0.7); }
    50% { box-shadow: 0 0 14px rgba(16,185,129,1); }
}
@keyframes shimmer-move {
    0% { background-position: -200% 0; }
    100% { background-position: 200% 0; }
}
@keyframes dot-bounce {
    0%, 80%, 100% { transform: translateY(0); opacity: 0.25; }
    40% { transform: translateY(-7px); opacity: 1; }
}
@keyframes fade-in {
    from { opacity: 0; transform: translateY(6px); }
    to   { opacity: 1; transform: translateY(0); }
}

/* ── App header ────────────────────────────────────────── */
.app-header {
    background: linear-gradient(135deg,
        rgba(0,55,110,0.55) 0%,
        rgba(0,90,160,0.3) 35%,
        rgba(100,30,180,0.3) 70%,
        rgba(0,160,200,0.2) 100%);
    border: 1px solid rgba(0,180,216,0.22);
    border-radius: 18px;
    padding: 18px 26px;
    margin-bottom: 18px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    position: relative;
    overflow: hidden;
}
.app-header::before {
    content: '';
    position: absolute;
    top: 0; left: 0; right: 0; height: 1.5px;
    background: linear-gradient(90deg, transparent, #00B4D8 30%, #7B2FBE 70%, transparent);
}
.app-header .title {
    font-size: 27px;
    font-weight: 900;
    background: linear-gradient(90deg, #FFFFFF 0%, #00D4FF 60%, #A78BFA 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    letter-spacing: -0.5px;
    line-height: 1.15;
}
.app-header .sub {
    color: #475569;
    font-size: 12.5px;
    margin-top: 5px;
    font-weight: 400;
}
.live-badge {
    display: inline-flex;
    align-items: center;
    gap: 7px;
    background: rgba(16,185,129,0.1);
    border: 1px solid rgba(16,185,129,0.28);
    border-radius: 20px;
    padding: 6px 14px;
    color: #10B981;
    font-size: 12px;
    font-weight: 600;
    letter-spacing: 0.03em;
}
.live-dot {
    width: 6px; height: 6px;
    border-radius: 50%;
    background: #10B981;
    box-shadow: 0 0 8px #10B981;
    animation: pulse-glow 2s infinite;
}

/* ── Metric cards ──────────────────────────────────────── */
div[data-testid="metric-container"] {
    background: rgba(12, 26, 55, 0.75) !important;
    border: 1px solid rgba(0,180,216,0.13) !important;
    border-radius: 15px !important;
    padding: 18px 20px !important;
    backdrop-filter: blur(12px) !important;
    transition: all 0.2s ease !important;
    position: relative;
    overflow: hidden;
}
div[data-testid="metric-container"]::after {
    content: '';
    position: absolute;
    bottom: 0; left: 0; right: 0; height: 2px;
    background: linear-gradient(90deg, #0077B6, #00B4D8);
    opacity: 0;
    transition: opacity 0.2s;
}
div[data-testid="metric-container"]:hover {
    transform: translateY(-3px) !important;
    border-color: rgba(0,180,216,0.32) !important;
    box-shadow: 0 14px 40px rgba(0,0,0,0.35), 0 0 24px rgba(0,180,216,0.1) !important;
}
div[data-testid="metric-container"]:hover::after { opacity: 1; }
div[data-testid="metric-container"] label {
    color: #334155 !important;
    font-size: 10.5px !important;
    font-weight: 800 !important;
    text-transform: uppercase !important;
    letter-spacing: 0.1em !important;
}
div[data-testid="metric-container"] [data-testid="stMetricValue"] {
    color: #F1F5F9 !important;
    font-size: 1.7rem !important;
    font-weight: 800 !important;
    letter-spacing: -0.5px !important;
}
div[data-testid="metric-container"] [data-testid="stMetricDelta"] {
    color: #10B981 !important;
    font-size: 11.5px !important;
    font-weight: 600 !important;
}
div[data-testid="metric-container"] [data-testid="stMetricDelta"] svg {
    fill: #10B981 !important;
}

/* ── Section headers ────────────────────────────────────── */
.sec-header {
    display: flex;
    align-items: center;
    gap: 10px;
    margin-bottom: 14px;
    animation: fade-in 0.3s ease;
}
.sec-header h3 {
    font-size: 17px !important;
    font-weight: 800 !important;
    color: #F1F5F9 !important;
    margin: 0 !important;
    letter-spacing: -0.3px;
}
.sec-tag {
    font-size: 9.5px;
    font-weight: 800;
    background: rgba(0,180,216,0.12);
    border: 1px solid rgba(0,180,216,0.28);
    color: #38BDF8;
    padding: 3px 9px;
    border-radius: 20px;
    text-transform: uppercase;
    letter-spacing: 0.07em;
}

/* ── Chat hero ─────────────────────────────────────────── */
.chat-hero-wrap {
    background: rgba(7, 16, 36, 0.9);
    border: 1px solid rgba(0,180,216,0.22);
    border-radius: 20px;
    margin-top: 18px;
    overflow: hidden;
    box-shadow:
        0 0 0 1px rgba(255,255,255,0.03) inset,
        0 25px 60px rgba(0,0,0,0.5),
        0 0 60px rgba(0,180,216,0.05);
    position: relative;
}
.chat-hero-wrap::before {
    content: '';
    position: absolute;
    top: 0; left: 0; right: 0; height: 2px;
    background: linear-gradient(90deg, #0077B6, #00B4D8, #7B2FBE, #00B4D8, #0077B6);
    background-size: 200% 100%;
    animation: shimmer-move 4s linear infinite;
}

.chat-top-bar {
    background: linear-gradient(135deg,
        rgba(0,90,160,0.18) 0%,
        rgba(100,30,180,0.12) 100%);
    border-bottom: 1px solid rgba(0,180,216,0.12);
    padding: 14px 22px;
    display: flex;
    align-items: center;
    justify-content: space-between;
}
.chat-top-bar .ct-title {
    font-size: 15px;
    font-weight: 800;
    color: #F1F5F9;
    display: flex;
    align-items: center;
    gap: 9px;
}
.chat-top-bar .ct-title .gd {
    width: 8px; height: 8px;
    border-radius: 50%;
    background: #10B981;
    box-shadow: 0 0 10px rgba(16,185,129,0.9);
    animation: pulse-glow 2s infinite;
}
.chat-agent-badge {
    font-size: 11.5px;
    font-weight: 700;
    color: #00B4D8;
    background: rgba(0,180,216,0.1);
    border: 1px solid rgba(0,180,216,0.25);
    border-radius: 20px;
    padding: 4px 12px;
}

.chat-body { padding: 16px 20px 18px; }

/* ── Quick action chips ────────────────────────────────── */
.qa-row {
    display: flex;
    flex-wrap: wrap;
    gap: 7px;
    margin-bottom: 14px;
}

/* ── Buttons global ─────────────────────────────────────── */
.stButton > button {
    background: rgba(0,180,216,0.07) !important;
    border: 1px solid rgba(0,180,216,0.22) !important;
    color: #7DD3FC !important;
    border-radius: 9px !important;
    font-weight: 600 !important;
    font-size: 12.5px !important;
    transition: all 0.16s ease !important;
    padding: 0.38rem 0.7rem !important;
    font-family: 'Inter', sans-serif !important;
}
.stButton > button:hover {
    background: rgba(0,180,216,0.16) !important;
    border-color: rgba(0,180,216,0.5) !important;
    color: #E0F7FF !important;
    box-shadow: 0 4px 20px rgba(0,180,216,0.15) !important;
    transform: translateY(-1px) !important;
}

/* ── Chat messages ──────────────────────────────────────── */
[data-testid="stChatMessageContent"] p {
    color: #CBD5E1 !important;
    line-height: 1.78 !important;
    font-size: 14px !important;
}
[data-testid="stChatMessageContent"] strong {
    color: #F1F5F9 !important;
}
[data-testid="stChatMessageContent"] code {
    background: rgba(0,180,216,0.1) !important;
    border: 1px solid rgba(0,180,216,0.2) !important;
    border-radius: 4px !important;
    padding: 2px 6px !important;
    font-size: 12.5px !important;
    color: #67E8F9 !important;
}
[data-testid="stChatMessageContent"] ul,
[data-testid="stChatMessageContent"] ol {
    color: #CBD5E1 !important;
}
[data-testid="stChatMessageContent"] li {
    margin-bottom: 4px !important;
}

/* ── Chat input ─────────────────────────────────────────── */
div[data-testid="stChatInput"],
div[data-testid="stChatInput"] > div,
div[data-testid="stChatInput"] > div > div,
.stChatInput, .stChatInput > div {
    background: rgba(8, 18, 38, 0.95) !important;
    border: 1.5px solid rgba(0,180,216,0.3) !important;
    border-radius: 14px !important;
    transition: all 0.2s ease !important;
}
div[data-testid="stChatInput"] > div:focus-within,
div[data-testid="stChatInput"]:focus-within {
    border-color: #00B4D8 !important;
    box-shadow: 0 0 0 3px rgba(0,180,216,0.1), 0 0 28px rgba(0,180,216,0.08) !important;
}
div[data-testid="stChatInput"] textarea,
div[data-testid="stChatInput"] input,
.stChatInput textarea {
    background: transparent !important;
    color: #E2E8F0 !important;
    font-size: 13.5px !important;
    font-family: 'Inter', sans-serif !important;
}
div[data-testid="stChatInput"] textarea::placeholder,
.stChatInput textarea::placeholder {
    color: #3A5568 !important;
}

/* ── Chat message containers ─────────────────────────────── */
[data-testid="stChatMessage"],
[data-testid="stChatMessageContent"],
.stChatMessage {
    background: transparent !important;
}

/* ── General white-box killer ────────────────────────────── */
.stApp div[class*="Chat"],
.stApp section[class*="Chat"] {
    background: transparent !important;
}

/* Force all st.container backgrounds dark */
[data-testid="stVerticalBlock"] > div > div[data-testid="stVerticalBlock"] {
    background: transparent !important;
}

/* ── Typing animation ───────────────────────────────────── */
.typing-wrap {
    display: flex;
    align-items: center;
    gap: 5px;
    padding: 10px 2px 4px;
}
.td {
    width: 7px; height: 7px;
    border-radius: 50%;
    background: #00B4D8;
    animation: dot-bounce 1.3s ease-in-out infinite;
}
.td:nth-child(2) { animation-delay: 0.16s; }
.td:nth-child(3) { animation-delay: 0.32s; }

/* ── Source pills ───────────────────────────────────────── */
.source-wrap {
    display: flex;
    flex-wrap: wrap;
    gap: 5px;
    margin-top: 8px;
}
.src-pill {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    background: rgba(123,47,190,0.12);
    border: 1px solid rgba(123,47,190,0.24);
    color: #C4B5FD;
    padding: 3px 10px;
    border-radius: 12px;
    font-size: 10.5px;
    font-weight: 600;
}

/* ── Copy button ────────────────────────────────────────── */
.copy-btn {
    background: none;
    border: 1px solid rgba(51,65,85,0.5);
    color: #334155;
    border-radius: 6px;
    padding: 3px 9px;
    font-size: 11px;
    cursor: pointer;
    transition: all 0.14s;
    font-family: 'Inter', sans-serif;
    line-height: 1.6;
}
.copy-btn:hover {
    border-color: rgba(0,180,216,0.45);
    color: #00B4D8;
    background: rgba(0,180,216,0.06);
}

/* ── Msg meta row ───────────────────────────────────────── */
.msg-meta-row {
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-top: 6px;
    padding-top: 4px;
}
.msg-time {
    font-size: 10.5px;
    color: #1E293B;
}

/* ── DataFrames ─────────────────────────────────────────── */
.stDataFrame {
    border: 1px solid rgba(0,180,216,0.1) !important;
    border-radius: 12px !important;
    overflow: hidden !important;
}

/* ── Expander ───────────────────────────────────────────── */
details summary {
    background: rgba(12,26,52,0.6) !important;
    border: 1px solid rgba(0,180,216,0.1) !important;
    border-radius: 10px !important;
    padding: 10px 16px !important;
    color: #64748B !important;
    font-size: 13px !important;
    font-family: 'Inter', sans-serif !important;
}

/* ── Scrollbar ──────────────────────────────────────────── */
::-webkit-scrollbar { width: 5px; height: 5px; }
::-webkit-scrollbar-track { background: rgba(0,0,0,0.1); }
::-webkit-scrollbar-thumb { background: rgba(0,180,216,0.22); border-radius: 3px; }
::-webkit-scrollbar-thumb:hover { background: rgba(0,180,216,0.42); }

/* ── Divider ────────────────────────────────────────────── */
hr {
    border: none !important;
    height: 1px !important;
    background: linear-gradient(90deg, transparent, rgba(0,180,216,0.2), transparent) !important;
    margin: 10px 0 !important;
}

/* ── Empty-state card ───────────────────────────────────── */
.empty-chat {
    text-align: center;
    padding: 40px 20px;
    animation: fade-in 0.4s ease;
}
.empty-chat .icon { font-size: 40px; margin-bottom: 12px; }
.empty-chat .title { font-size: 16px; font-weight: 700; color: #334155; margin-bottom: 6px; }
.empty-chat .hint  { font-size: 13px; color: #1E293B; }

/* ── Context panel wrapper ──────────────────────────────── */
.ctx-panel {
    background: rgba(9,18,38,0.65);
    border: 1px solid rgba(0,180,216,0.1);
    border-radius: 16px;
    padding: 18px 20px 16px;
    margin-bottom: 4px;
    animation: fade-in 0.3s ease;
}

/* ── Split-screen right panel ───────────────────────────── */
.right-panel {
    display: flex;
    flex-direction: column;
    gap: 14px;
}
.rp-card {
    background: rgba(7,14,32,0.85);
    border: 1px solid rgba(0,180,216,0.13);
    border-radius: 16px;
    padding: 16px 18px;
    animation: fade-in 0.3s ease;
    position: relative;
    overflow: hidden;
}
.rp-card::before {
    content: '';
    position: absolute;
    top: 0; left: 0; right: 0; height: 1.5px;
    background: linear-gradient(90deg, transparent, #00B4D8 40%, #7B2FBE 70%, transparent);
    opacity: 0.6;
}
.rp-card-title {
    font-size: 10px;
    font-weight: 800;
    color: #334155;
    text-transform: uppercase;
    letter-spacing: 0.13em;
    margin-bottom: 12px;
    display: flex;
    align-items: center;
    gap: 6px;
}
.rp-card-title span { color: #00B4D8; }
.kpi-row {
    display: flex;
    flex-direction: column;
    gap: 10px;
}
.kpi-item {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 9px 12px;
    background: rgba(0,180,216,0.04);
    border: 1px solid rgba(0,180,216,0.08);
    border-radius: 10px;
    transition: all 0.15s;
}
.kpi-item:hover {
    background: rgba(0,180,216,0.09);
    border-color: rgba(0,180,216,0.2);
}
.kpi-label {
    font-size: 11.5px;
    color: #475569;
    font-weight: 500;
}
.kpi-value {
    font-size: 13.5px;
    font-weight: 800;
    color: #E2E8F0;
    letter-spacing: -0.3px;
}
.kpi-delta {
    font-size: 10px;
    color: #10B981;
    font-weight: 600;
}
.stage-bar-row {
    margin-bottom: 7px;
}
.stage-bar-label {
    display: flex;
    justify-content: space-between;
    font-size: 10.5px;
    color: #475569;
    margin-bottom: 4px;
}
.stage-bar-track {
    height: 5px;
    background: rgba(0,180,216,0.08);
    border-radius: 3px;
    overflow: hidden;
}
.stage-bar-fill {
    height: 100%;
    border-radius: 3px;
    background: linear-gradient(90deg, #0077B6, #00B4D8);
    transition: width 0.5s ease;
}
.activity-item {
    display: flex;
    gap: 9px;
    align-items: flex-start;
    padding: 7px 0;
    border-bottom: 1px solid rgba(0,180,216,0.06);
}
.activity-item:last-child { border-bottom: none; }
.activity-dot {
    width: 6px; height: 6px;
    border-radius: 50%;
    background: #00B4D8;
    margin-top: 5px;
    flex-shrink: 0;
    box-shadow: 0 0 6px rgba(0,180,216,0.5);
}
.activity-text {
    font-size: 11.5px;
    color: #64748B;
    line-height: 1.5;
}
.activity-time {
    font-size: 10px;
    color: #1E3A4C;
    margin-top: 2px;
}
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
    # Pipeline value = open deals only — won/lost are closed and don't belong here.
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

total_leads    = get_count("leads")
total_deals    = get_count("deals")
total_revenue, closed_deals = get_closed_deals_value_and_count()
pipeline_val   = get_pipeline_value()
conversion_rate = (closed_deals / total_deals * 100) if total_deals > 0 else 24.5
active_reps    = 8
mrr            = total_revenue * 0.15
avg_deal_size  = (pipeline_val / total_deals) if total_deals > 0 else 0.0
quota_attainment = 84.2

# ═══════════════════════════════════════════════════════════════════════════════
# SIDEBAR
# ═══════════════════════════════════════════════════════════════════════════════
with st.sidebar:
    st.markdown("""
    <div class="sb-brand">
        <span class="logo-text">⚡ SalesNova</span>
        <span class="tagline">AI-Powered CRM Platform</span>
    </div>
    """, unsafe_allow_html=True)

    st.markdown('<span class="sb-section-label">Navigation</span>', unsafe_allow_html=True)

    menu_selection = st.radio(
        "nav",
        [
            "📊  Dashboard",
            "📈  Sales Pipeline",
            "👤  Leads & Contacts",
            "📉  Analytics & Reports",
            "⚙️  Settings",
            "👥  Team / Users",
            "🔌  Integrations",
        ],
        label_visibility="collapsed",
    )

    st.markdown("<hr>", unsafe_allow_html=True)
    st.markdown('<span class="sb-section-label">Active Agent</span>', unsafe_allow_html=True)

    current_agent = st.session_state.get("active_agent", "Manager Agent")
    st.markdown(f"""
    <div class="agent-pill">
        <div class="pulse-dot"></div>
        <div class="agent-info">
            <div class="lbl">Routing to</div>
            <div class="name">{current_agent}</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("<hr>", unsafe_allow_html=True)

    with st.expander("📊 Quick Stats", expanded=False):
        st.metric("Total Leads", f"{total_leads:,}")
        st.metric("Active Deals", f"{total_deals:,}")
        st.metric("Pipeline Value", f"${pipeline_val/1_000_000:.1f}M")

    st.markdown("<br>", unsafe_allow_html=True)
    if st.button("🔄 Refresh System Data", use_container_width=True):
        st.cache_resource.clear()
        st.rerun()

# ═══════════════════════════════════════════════════════════════════════════════
# AGENT LOGIC  (core logic preserved exactly)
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
    st.markdown(f"""
    <div style="display:flex; justify-content:flex-end; margin-top:5px;">
        <button class="copy-btn" id="cpb_{key}"
            onclick="navigator.clipboard.writeText(`{safe}`).then(()=>{{
                var b=document.getElementById('cpb_{key}');
                var orig=b.textContent;
                b.textContent='✓ Copied';
                b.style.color='#10B981';
                b.style.borderColor='rgba(16,185,129,0.4)';
                setTimeout(()=>{{b.textContent=orig;b.style.color='';b.style.borderColor='';}},2000);
            }})">📋 Copy</button>
    </div>
    """, unsafe_allow_html=True)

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
# APP HEADER
# ═══════════════════════════════════════════════════════════════════════════════
now_str = datetime.now().strftime("%a, %b %d · %H:%M")
st.markdown(f"""
<div class="app-header">
    <div>
        <div class="title">⚡ SalesNova Command Center</div>
        <div class="sub">Agentic RAG Framework · GPT-4o-mini · FAISS Knowledge Base · {total_leads:,} Leads · {total_deals:,} Deals</div>
    </div>
    <div class="live-badge">
        <div class="live-dot"></div>
        Live &nbsp;·&nbsp; {now_str}
    </div>
</div>
""", unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════════════════════════
# SPLIT-SCREEN LAYOUT — Left: AI Chat Hub  |  Right: Context Panel
# ═══════════════════════════════════════════════════════════════════════════════
col_left, col_right = st.columns([3, 1.4], gap="medium")

# ── RIGHT PANEL — context switches by nav ──────────────────────────────────────
with col_right:
    st.markdown('<div class="right-panel">', unsafe_allow_html=True)

    if menu_selection == "📊  Dashboard":
        # KPI snapshot card
        st.markdown(f"""
        <div class="rp-card">
            <div class="rp-card-title"><span>📊</span> Key Metrics</div>
            <div class="kpi-row">
                <div class="kpi-item">
                    <div>
                        <div class="kpi-label">Total Revenue</div>
                        <div class="kpi-delta">+12.4% MoM</div>
                    </div>
                    <div class="kpi-value">${total_revenue/1_000_000:.1f}M</div>
                </div>
                <div class="kpi-item">
                    <div>
                        <div class="kpi-label">Deals Closed</div>
                        <div class="kpi-delta">+4 this week</div>
                    </div>
                    <div class="kpi-value">{closed_deals:,}</div>
                </div>
                <div class="kpi-item">
                    <div>
                        <div class="kpi-label">Pipeline Leads</div>
                        <div class="kpi-delta">Active</div>
                    </div>
                    <div class="kpi-value">{total_leads:,}</div>
                </div>
                <div class="kpi-item">
                    <div>
                        <div class="kpi-label">Conversion Rate</div>
                        <div class="kpi-delta">+2.1%</div>
                    </div>
                    <div class="kpi-value">{conversion_rate:.1f}%</div>
                </div>
                <div class="kpi-item">
                    <div>
                        <div class="kpi-label">MRR</div>
                        <div class="kpi-delta">Monthly</div>
                    </div>
                    <div class="kpi-value">${mrr/1_000:.0f}K</div>
                </div>
                <div class="kpi-item">
                    <div>
                        <div class="kpi-label">Quota Attainment</div>
                        <div class="kpi-delta">Target: 90%</div>
                    </div>
                    <div class="kpi-value">{quota_attainment}%</div>
                </div>
                <div class="kpi-item">
                    <div>
                        <div class="kpi-label">Avg. Deal Size</div>
                        <div class="kpi-delta">Active deals</div>
                    </div>
                    <div class="kpi-value">${avg_deal_size:,.0f}</div>
                </div>
                <div class="kpi-item">
                    <div>
                        <div class="kpi-label">Active Reps</div>
                        <div class="kpi-delta">Fully Ramped</div>
                    </div>
                    <div class="kpi-value">{active_reps}</div>
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)

        # Pipeline breakdown
        stage_df = read_query("SELECT stage, COUNT(*) AS count FROM deals GROUP BY stage ORDER BY count DESC LIMIT 5")
        if not stage_df.empty:
            total_c = stage_df["count"].sum()
            bars_html = ""
            for _, row in stage_df.iterrows():
                pct = int(row["count"] / total_c * 100) if total_c > 0 else 0
                bars_html += f"""
                <div class="stage-bar-row">
                    <div class="stage-bar-label">
                        <span>{row['stage']}</span>
                        <span>{row['count']:,} ({pct}%)</span>
                    </div>
                    <div class="stage-bar-track">
                        <div class="stage-bar-fill" style="width:{pct}%"></div>
                    </div>
                </div>"""
            st.markdown(f"""
            <div class="rp-card">
                <div class="rp-card-title"><span>📈</span> Pipeline by Stage</div>
                {bars_html}
            </div>
            """, unsafe_allow_html=True)

    elif menu_selection == "📈  Sales Pipeline":
        deals_df = read_query("""
            SELECT d.id, c.name AS company, d.value, d.stage, d.expected_close_date
            FROM deals d
            JOIN leads l ON d.lead_id = l.id
            JOIN companies c ON l.company_id = c.id
            ORDER BY d.value DESC
            LIMIT 8
        """)
        if not deals_df.empty:
            rows_html = ""
            for _, row in deals_df.iterrows():
                rows_html += f"""
                <div class="kpi-item" style="flex-direction:column; align-items:flex-start; gap:3px;">
                    <div class="kpi-label">{row['company']}</div>
                    <div style="display:flex; justify-content:space-between; width:100%; align-items:center;">
                        <span class="kpi-value" style="font-size:12px;">${float(row['value']):,.0f}</span>
                        <span class="sec-tag" style="font-size:9px;">{row['stage']}</span>
                    </div>
                </div>"""
            st.markdown(f"""
            <div class="rp-card">
                <div class="rp-card-title"><span>📈</span> Top Deals</div>
                <div class="kpi-row">{rows_html}</div>
            </div>
            """, unsafe_allow_html=True)

    elif menu_selection == "👤  Leads & Contacts":
        leads_df = read_query("""
            SELECT con.name AS contact, comp.name AS company, l.status
            FROM leads l
            JOIN contacts con ON l.contact_id = con.id
            JOIN companies comp ON l.company_id = comp.id
            LIMIT 8
        """)
        if not leads_df.empty:
            rows_html = ""
            for _, row in leads_df.iterrows():
                rows_html += f"""
                <div class="activity-item">
                    <div class="activity-dot"></div>
                    <div>
                        <div class="activity-text">{row['contact']}</div>
                        <div class="activity-time">{row['company']} · {row['status']}</div>
                    </div>
                </div>"""
            st.markdown(f"""
            <div class="rp-card">
                <div class="rp-card-title"><span>👤</span> Recent Leads</div>
                {rows_html}
            </div>
            """, unsafe_allow_html=True)

    elif menu_selection == "📉  Analytics & Reports":
        st.markdown(f"""
        <div class="rp-card">
            <div class="rp-card-title"><span>📉</span> Analytics Snapshot</div>
            <div class="kpi-row">
                <div class="kpi-item">
                    <div class="kpi-label">Total Deals</div>
                    <div class="kpi-value">{total_deals:,}</div>
                </div>
                <div class="kpi-item">
                    <div class="kpi-label">Pipeline Value</div>
                    <div class="kpi-value">${pipeline_val/1_000_000:.1f}M</div>
                </div>
                <div class="kpi-item">
                    <div class="kpi-label">Win Rate</div>
                    <div class="kpi-value">{conversion_rate:.1f}%</div>
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)
        sg = read_query("SELECT stage, COUNT(*) AS count FROM deals GROUP BY stage ORDER BY count DESC LIMIT 5")
        if not sg.empty:
            st.bar_chart(sg.set_index("stage")["count"], color="#00B4D8")

    else:
        page_name = menu_selection.split("  ", 1)[-1]
        st.markdown(f"""
        <div class="rp-card" style="text-align:center; padding:28px 18px;">
            <div style="font-size:28px; margin-bottom:10px;">🚧</div>
            <div class="rp-card-title" style="justify-content:center;">{page_name}</div>
            <div style="color:#1E293B; font-size:12px; line-height:1.6;">Under construction.<br>Use the AI assistant to explore.</div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown('</div>', unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════════════════════════
# LEFT PANEL — AI CHAT HUB
# ═══════════════════════════════════════════════════════════════════════════════
with col_left:
    if "messages" not in st.session_state:
        st.session_state.messages = []

    current_agent_display = st.session_state.get("active_agent", "Manager Agent")

    # ── Top bar ────────────────────────────────────────────────────────────────
    st.markdown(f"""
    <div class="chat-hero-wrap">
        <div class="chat-top-bar">
            <div class="ct-title">
                <div class="gd"></div>
                💬 &nbsp;SalesNova AI Hub
            </div>
            <div style="display:flex; align-items:center; gap:9px;">
                <span style="font-size:11px; color:#334155; text-transform:uppercase; letter-spacing:.08em;">Agent</span>
                <span class="chat-agent-badge">{current_agent_display}</span>
            </div>
        </div>
        <div class="chat-body">
    """, unsafe_allow_html=True)

    # ── Quick actions ──────────────────────────────────────────────────────────
    QUICK_ACTIONS = [
        ("📊", "Pipeline summary"),
        ("🏆", "Show highest deal"),
        ("📋", "Show last deal"),
        ("✉️", "Draft follow-up email"),
        ("🎯", "Qualify a lead"),
        ("📈", "Revenue report"),
    ]
    qa_cols = st.columns(len(QUICK_ACTIONS))
    for i, (icon, label) in enumerate(QUICK_ACTIONS):
        if qa_cols[i].button(f"{icon} {label}", key=f"qa_{i}", use_container_width=True):
            st.session_state["_pending_input"] = label

    st.markdown("<hr>", unsafe_allow_html=True)

    # ── Message history ────────────────────────────────────────────────────────
    chat_container = st.container(height=390)
    with chat_container:
        if not st.session_state.messages:
            st.markdown("""
            <div class="empty-chat">
                <div class="icon">⚡</div>
                <div class="title">SalesNova AI is ready</div>
                <div class="hint">Ask about leads, deals, pipeline analytics, or tap a quick action above.</div>
            </div>
            """, unsafe_allow_html=True)
        else:
            for i, msg in enumerate(st.session_state.messages):
                with st.chat_message(msg["role"]):
                    st.markdown(msg["content"])
                    ts = msg.get("timestamp", "")
                    if msg["role"] == "assistant":
                        srcs = msg.get("sources", [])
                        render_sources(srcs)
                        st.markdown(f"""
                        <div class="msg-meta-row">
                            <span class="msg-time">🕒 {ts}</span>
                        </div>
                        """, unsafe_allow_html=True)
                        render_copy_button(msg["content"], f"h_{i}")
                    else:
                        st.markdown(f'<div style="text-align:right;"><span class="msg-time">🕒 {ts}</span></div>', unsafe_allow_html=True)

    # ── Chat input ─────────────────────────────────────────────────────────────
    user_input = st.chat_input("Ask SalesNova about leads, deals, pipeline, or get sales insights…")

if st.session_state.get("_pending_input"):
    user_input = st.session_state.pop("_pending_input")

if user_input:
    now_ts = datetime.now().strftime("%H:%M")

    st.session_state.messages.append({
        "role": "user",
        "content": user_input,
        "timestamp": now_ts,
    })

    with chat_container:
        with st.chat_message("user"):
            st.markdown(user_input)
            st.markdown(f'<div style="text-align:right;"><span class="msg-time">🕒 {now_ts}</span></div>', unsafe_allow_html=True)

        with st.chat_message("assistant"):
            typing_ph = st.empty()
            typing_ph.markdown(
                '<div class="typing-wrap"><div class="td"></div><div class="td"></div><div class="td"></div></div>',
                unsafe_allow_html=True,
            )

            msg_type = classify_message(user_input)
            sources: list[str] = []
            if msg_type == "direct_db":
                response_text = handle_direct_db(user_input)

            elif msg_type == "delete":
                _m = user_input.lower()
                if "last" in _m and "deal" in _m:
                    df = read_query("SELECT id, value, stage FROM deals ORDER BY id DESC LIMIT 1")
                    if not df.empty:
                        r = df.iloc[0]
                        st.session_state["pending_action"] = {"type": "delete_deal", "deal_id": int(r["id"])}
                        response_text = (f"⚠️ You are about to delete **Deal ID {r['id']}** "
                                         f"(Value: ${float(r['value']):,.0f}, Stage: {r['stage']}).\n\n"
                                         "Type **confirm** to proceed or **cancel** to stop.")
                    else:
                        response_text = "No deals found to delete."
                else:
                    response_text = handle_delete(user_input)

            elif msg_type == "cancel":
                if st.session_state.get("pending_write"):
                    st.session_state["pending_write"] = None
                    response_text = "🚫 CRM update cancelled. Nothing was written to the database."
                elif st.session_state.get("pending_action"):
                    st.session_state["pending_action"] = None
                    response_text = "🚫 Action cancelled. Nothing was changed."
                else:
                    response_text = "There is nothing pending to cancel."

            elif msg_type == "confirm":
                from app.agents.graph import commit_agent
                pending_write = st.session_state.get("pending_write")
                if pending_write:
                    agent_result = commit_agent(pending_write)
                    st.session_state["pending_write"] = None
                    response_text = format_agent_result(agent_result)
                else:
                    response_text = handle_confirm(user_input)

            elif msg_type == "write":
                if st.session_state.get("pending_write"):
                    response_text = ("⚠️ There is already a pending CRM update.\n\n"
                                     "Please type **confirm** to save it, or **cancel** to stop.")
                else:
                    from app.agents.graph import prepare_agent, describe_pending_action
                    prepared_state = prepare_agent(user_input)
                    validation = prepared_state.get("validation")
                    result = prepared_state.get("result") or {}
                    if validation and not validation["valid"]:
                        errors = "\n".join(f"- {e}" for e in validation["errors"])
                        response_text = f"⚠️ **Validation failed:**\n\n{errors}"
                    elif result.get("status") == "clarification_needed":
                        response_text = f"🤔 **Clarification needed.**\n\n{result.get('message', '')}"
                    else:
                        st.session_state["pending_write"] = prepared_state
                        preview = describe_pending_action(prepared_state)
                        response_text = (f"📝 **I'm about to:**\n\n{preview}\n\n"
                                         "Type **confirm** to save it, or **cancel** to stop.")

            elif msg_type in ("greeting", "smalltalk", "offtopic"):
                response_text = NON_CRM_RESPONSES.get(msg_type, NON_CRM_RESPONSES["offtopic"])

            else:
                result        = run_manager_agent(user_input)
                response_text = result["response"]
                sources       = result.get("sources", [])

            typing_ph.empty()
            st.write_stream(word_stream(response_text))

            resp_ts = datetime.now().strftime("%H:%M")
            render_sources(sources)
            st.markdown(f"""
            <div class="msg-meta-row">
                <span class="msg-time">🕒 {resp_ts}</span>
            </div>
            """, unsafe_allow_html=True)
            render_copy_button(response_text, f"new_{len(st.session_state.messages)}")

        st.session_state.messages.append({
            "role": "assistant",
            "content": response_text,
            "timestamp": resp_ts,
            "sources": sources,
        })
        st.rerun()

    # ── Utility bar ────────────────────────────────────────────────────────────
    st.markdown("<hr>", unsafe_allow_html=True)
    u1, u2, u3, _spacer, u4 = st.columns([1, 1, 1, 4, 1])
    u1.button("🎙️ Voice",  help="Voice input (coming soon)",       use_container_width=True)
    u2.button("📎 Attach",  help="Attach CSV / data (coming soon)", use_container_width=True)
    u3.button("📤 Export",  help="Export chat history",            use_container_width=True)
    if u4.button("🗑️ Clear", help="Clear chat history",            use_container_width=True):
        st.session_state.messages = []
        st.session_state["active_agent"] = "Manager Agent"
        st.rerun()

    st.markdown("</div></div>", unsafe_allow_html=True)
