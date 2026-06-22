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
from app.tools.analytics_tool import run_analytical_query, format_query_result

# ─────────────────────────────────────────────────────────────────────────────
# INIT
# ─────────────────────────────────────────────────────────────────────────────
load_dotenv()
DATABASE_URL = os.getenv("DATABASE_URL")

st.set_page_config(
    page_title="SalesNova · AI CRM",
    page_icon="⚡",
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

/* ── Sidebar toggle — fixed pill on the left edge ─────────
   Streamlit's native collapsedControl button handles both
   collapse AND expand, so we simply restyle it in place.   */
[data-testid="collapsedControl"] {
    visibility: visible !important;
    position: fixed !important;
    left: 0 !important;
    top: 50% !important;
    transform: translateY(-50%) !important;
    width: 28px !important;
    height: 52px !important;
    background: linear-gradient(180deg, #f472b6 0%, #be185d 100%) !important;
    border: none !important;
    border-radius: 0 10px 10px 0 !important;
    cursor: pointer !important;
    z-index: 99999 !important;
    display: flex !important;
    align-items: center !important;
    justify-content: center !important;
    box-shadow: 3px 0 16px rgba(244,114,182,.45) !important;
    transition: width .2s ease, box-shadow .2s ease !important;
    padding: 0 !important;
    opacity: 1 !important;
}
[data-testid="collapsedControl"]:hover {
    width: 34px !important;
    box-shadow: 4px 0 24px rgba(244,114,182,.65) !important;
}
/* Style the chevron icon inside the button */
[data-testid="collapsedControl"] svg {
    width: 16px !important;
    height: 16px !important;
    stroke: #fff !important;
    fill: none !important;
    stroke-width: 2.5 !important;
}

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

/* Logo block */
.sb-brand {
    padding: 28px 20px 20px;
    border-bottom: 1px solid var(--border);
    margin-bottom: 6px;
}
.sb-wordmark {
    font-size: 28px;
    font-weight: 800;
    letter-spacing: -0.8px;
    background: linear-gradient(135deg, #f472b6 20%, #38bdf8 80%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    line-height: 1.15;
}
.sb-tagline {
    font-size: 10.5px;
    color: var(--muted);
    margin-top: 3px;
    letter-spacing: 0.04em;
    font-weight: 500;
}

/* Nav section label */
.sb-section {
    padding: 16px 20px 4px;
    font-size: 9.5px;
    font-weight: 700;
    letter-spacing: 0.12em;
    text-transform: uppercase;
    color: #0xFF9E9E9E !important;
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
    gap: 10px !important;
    /* full width row — pill effect comes from border-radius on the row itself */
    width: 100% !important;
    box-sizing: border-box !important;
    padding: 9px 14px !important;
    border-radius: 7px !important;
    cursor: pointer !important;
    color: #0xFF9E9E9E !important;
    font-size: 13.5px !important;
    font-weight: 500 !important;
    transition: background .15s, color .15s !important;
    border: none !important;
    position: relative !important;
    white-space: nowrap !important;
    overflow: hidden !important;
    text-overflow: ellipsis !important;
}
/* hide the radio circle widget */
section[data-testid="stSidebar"] .stRadio > div > label > div:first-child {
    display: none !important;
}
section[data-testid="stSidebar"] .stRadio > div > label:hover {
    background: rgba(244,114,182,.08) !important;
    color: #f0f4ff !important;
}
/* active row — full-width highlight */
section[data-testid="stSidebar"] .stRadio > div > label[data-checked="true"],
section[data-testid="stSidebar"] .stRadio > div > label[aria-checked="true"] {
    background: rgba(244,114,182,.14) !important;
    color: #f8faff !important;
    font-weight: 600 !important;
}
/* left accent bar on active row */
section[data-testid="stSidebar"] .stRadio > div > label[data-checked="true"]::before,
section[data-testid="stSidebar"] .stRadio > div > label[aria-checked="true"]::before {
    content: '';
    position: absolute;
    left: 0; top: 18%; bottom: 18%;
    width: 3px;
    border-radius: 0 3px 3px 0;
    background: var(--pink);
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
.kb-closed-badge { font-size: 11px; color: #34d399; font-weight: 600; }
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
/* Quick-action chip buttons (st.button rendered as pills) */
div[data-testid="stHorizontalBlock"] div[data-testid="stButton"] button {
    background: rgba(244,114,182,.07) !important;
    border: 1px solid rgba(244,114,182,.18) !important;
    border-radius: 20px !important;
    padding: 5px 10px !important;
    font-size: 12px !important;
    color: #f9a8d4 !important;
    font-weight: 500 !important;
    font-family: 'Inter', sans-serif !important;
    transition: all .15s !important;
    white-space: nowrap !important;
    box-shadow: none !important;
    width: 100% !important;
}
div[data-testid="stHorizontalBlock"] div[data-testid="stButton"] button:hover {
    background: rgba(244,114,182,.16) !important;
    border-color: rgba(244,114,182,.35) !important;
    color: #fff !important;
}

/* ── Copy / source pills ──────────────────────────────── */
.copy-btn {
    background:rgba(244,114,182,.07);
    border:1px solid rgba(244,114,182,.18);
    border-radius:6px; padding:3px 10px;
    font-size:11px; color:#f9a8d4;
    cursor:pointer; font-family:'Inter',sans-serif;
    transition:all .15s;
}
.copy-btn:hover { background:rgba(244,114,182,.18); color:#fff; }
.src-pill {
    display:inline-block;
    background:rgba(56,189,248,.08);
    border:1px solid rgba(56,189,248,.18);
    border-radius:12px; padding:2px 10px;
    font-size:10.5px; color:#7dd3fc;
    margin:3px 4px 0 0;
}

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
    return 0 if df.empty else int(df.iloc[0]["count"])

# ─────────────────────────────────────────────────────────────────────────────
# METRICS  (backend — untouched)
# ─────────────────────────────────────────────────────────────────────────────
def get_pipeline_value() -> float:
    # Aggregate in the DB (1 value) instead of pulling ~50k rows over the network.
    df = read_query("SELECT COALESCE(SUM(value), 0) AS total FROM deals WHERE stage = 'open'")
    return 0.0 if df.empty else float(df.iloc[0]["total"])

def get_closed_deals_value_and_count():
    df = read_query(
        "SELECT COALESCE(SUM(value), 0) AS total, COUNT(*) AS cnt "
        "FROM deals WHERE stage IN ('Closed Won','won','closed')"
    )
    if df.empty:
        return 0.0, 0
    return float(df.iloc[0]["total"]), int(df.iloc[0]["cnt"])

@st.cache_data(ttl=60)
def load_top_metrics() -> dict:
    # One round-trip for all headline metrics, cached for 60s so Streamlit reruns
    # (which re-execute the whole script) don't re-query the cloud DB every time.
    df = read_query("""
        SELECT
            (SELECT COUNT(*) FROM leads) AS total_leads,
            (SELECT COUNT(*) FROM deals) AS total_deals,
            (SELECT COALESCE(SUM(value),0) FROM deals WHERE stage='open') AS pipeline_val,
            (SELECT COALESCE(SUM(value),0) FROM deals WHERE stage IN ('Closed Won','won','closed')) AS total_revenue,
            (SELECT COUNT(*) FROM deals WHERE stage IN ('Closed Won','won','closed')) AS closed_deals
    """)
    if df.empty:
        return {"total_leads": 0, "total_deals": 0, "pipeline_val": 0.0, "total_revenue": 0.0, "closed_deals": 0}
    r = df.iloc[0]
    return {
        "total_leads":   int(r["total_leads"]),
        "total_deals":   int(r["total_deals"]),
        "pipeline_val":  float(r["pipeline_val"]),
        "total_revenue": float(r["total_revenue"]),
        "closed_deals":  int(r["closed_deals"]),
    }

_m = load_top_metrics()
total_leads      = _m["total_leads"]
total_deals      = _m["total_deals"]
total_revenue    = _m["total_revenue"]
closed_deals     = _m["closed_deals"]
pipeline_val     = _m["pipeline_val"]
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

# ─────────────────────────────────────────────────────────────────────────────
# SIDEBAR
# ─────────────────────────────────────────────────────────────────────────────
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
        '<div class="sb-brand">'
        '<div class="sb-wordmark">⚡ SalesNova</div>'
        '<div class="sb-tagline">AI-Powered CRM Platform</div>'
        '</div>',
        unsafe_allow_html=True,
    )

    st.markdown('<div class="sb-section">Main Menu</div>', unsafe_allow_html=True)

    nav_labels = [f"{icon}  {label}" for label, icon in NAV_ITEMS]
    current_label = next(
        (f"{icon}  {label}" for label, icon in NAV_ITEMS if label == st.session_state.page),
        nav_labels[0],
    )
    selected = st.radio(
        "nav",
        nav_labels,
        index=nav_labels.index(current_label),
        label_visibility="collapsed",
        key="sidebar_nav",
    )
    selected_page = selected.split("  ", 1)[1] if "  " in selected else selected
    if selected_page != st.session_state.page:
        st.session_state.page = selected_page
        st.rerun()

    st.markdown(
        '<div class="sb-footer">'
        '<div class="sb-online"><div class="sb-online-dot"></div>Nova AI &nbsp;·&nbsp; Online</div>'
        '</div>',
        unsafe_allow_html=True,
    )

    if st.button("↺  Refresh Data", use_container_width=True, key="refresh_btn"):
        st.cache_resource.clear()
        st.rerun()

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
        "👋 **Welcome to SalesNova AI Assistant!**\n\n"
        "I'm your intelligent CRM co-pilot. Here's what I can do:\n\n"
        "**🔍 Search & Lookup**\n"
        "- `search Shahad` · `find lead FutureTech` · `show lead 100027` · `lookup lead Ruba`\n\n"
        "**➕ Create Records**\n"
        "- `add Shahad from FutureTech` · `create lead John at Acme budget 50000`\n\n"
        "**✏️ Update Records**\n"
        "- `update lead 100027 to qualified` · `move deal 5 to Proposal`\n\n"
        "**📋 Tasks & Activities**\n"
        "- `create task for lead 100026 due tomorrow` · `log a call with lead 100027`\n\n"
        "**📊 Reports & Summaries**\n"
        "- `show pipeline summary` · `activity summary for lead 100026`\n\n"
        "What would you like to do?"
    ),
    "smalltalk": "I'm SalesNova AI — your CRM assistant for leads, deals, tasks, and pipeline management. What can I help you with?",
    "offtopic":  "I specialise in CRM tasks — leads, deals, activities, and pipeline. Try: `show lead 100027` or `pipeline summary`.",
}

WRITE_KEYWORDS = [
    "add", "create", "new lead", "insert",
    "update", "update lead", "update deal",
    "move", "move deal", "change stage", "change deal",
    "log a call", "log call", "log activity", "log meeting",
    "call with lead", "email lead", "send email", "email to lead", "send a follow", "send follow",
    "add note", "note for lead", "create task", "add task",
]
DELETE_KEYWORDS  = ["delete", "remove", "drop"]
CONFIRM_KEYWORDS = ["yes", "confirm", "ok", "sure", "proceed", "do it", "go ahead", "approve", "commit"]
CANCEL_KEYWORDS  = ["cancel", "no", "stop", "nevermind", "never mind", "abort", "discard"]
DIRECT_DB_TRIGGERS = [
    # lead search
    "search", "find lead", "find leads", "lookup lead", "look up lead",
    "show lead", "show me lead", "get lead",
    "lead id", "lead history", "lead details",
    # deal lookup
    "last deal", "lowest deal", "highest deal",
    "show deal", "show me deal", "get deal", "deal id",
    # activity / task / notes lookup
    "activities", "activity", "activity summary",
    "tasks", "task", "show tasks",
    "notes", "note", "show notes",
    # stage history
    "stage history",
]

def classify_message(user_message: str) -> str:
    msg = user_message.lower().strip()
    greetings = ["hi", "hello", "hey", "good morning", "good evening", "good afternoon", "salam", "مرحبا", "howdy"]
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
            return f"❌ Lead ID {lead_id} not found."
        r = df.iloc[0]
        st.session_state["pending_write"] = {
            "type": "update_lead_status",
            "lead_id": lead_id,
            "new_status": new_status,
            "old_status": r["status"],
        }
        return (
            f"📋 **Review — Update Lead Status**\n\n"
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
            return f"❌ Deal ID {deal_id} not found."
        r = df.iloc[0]
        st.session_state["pending_write"] = {
            "type": "update_deal_stage",
            "deal_id": deal_id,
            "new_stage": new_stage,
            "old_stage": r["stage"],
        }
        return (
            f"📋 **Review — Update Deal Stage**\n\n"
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
            return f"❌ Lead ID {lead_id} not found."
        r = df.iloc[0]
        st.session_state["pending_write"] = {
            "type": "create_task",
            "lead_id": lead_id,
            "title": title.title() or "Follow-up",
            "due_date": due_date,
        }
        return (
            f"📋 **Review — Create Task**\n\n"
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
            return f"❌ Lead ID {lead_id} not found."
        r = df.iloc[0]
        st.session_state["pending_write"] = {
            "type": "log_activity",
            "lead_id": lead_id,
            "activity_type": act_type,
            "note": note,
        }
        return (
            f"📋 **Review — Log Activity**\n\n"
            f"- **Lead ID:** {lead_id}\n"
            f"- **Contact:** {r['contact_name']}\n"
            f"- **Company:** {r['company_name']}\n"
            f"- **Activity Type:** {act_type}\n"
            f"- **Note:** {note}\n\n"
            f"Type **yes** to confirm or **cancel** to abort."
        )

    # ── CREATE LEAD ────────────────────────────────────────────────────────────
    # Patterns: "add Shahad from FutureTech", "create lead John at Acme budget 50000"
    lead_create = re.search(
        r'(?:add|create\s+lead|new\s+lead)\s+([A-Za-z_\-]+)\s+(?:from|at|@)\s+([A-Za-z_\-]+(?:\s+\d+)?)(.*)',
        msg
    )
    if lead_create:
        contact_name = lead_create.group(1).replace("_", " ").title()
        company_name = lead_create.group(2).replace("_", " ").title()
        extras       = lead_create.group(3)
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
            f"📋 **Review — Create Lead**\n\n"
            f"- **Contact:** {contact_name}\n"
            f"- **Company:** {company_name}"
            f"{budget_line}\n"
            f"- **Status:** New\n\n"
            f"Type **yes** to confirm or **cancel** to abort."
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
            f"✅ **Lead updated successfully.**\n\n"
            f"- **Lead ID:** {lead_id}\n"
            f"- **Status:** {old_status} → **{new_status}**\n\n"
            f"💡 *Next action:* Log a follow-up activity or create a task for this lead."
        )

    if op == "update_deal_stage":
        deal_id   = pending["deal_id"]
        new_stage = pending["new_stage"]
        old_stage = pending["old_stage"]
        execute_query("UPDATE deals SET stage=:s WHERE id=:id", {"s": new_stage, "id": deal_id})
        return (
            f"✅ **Deal stage updated.**\n\n"
            f"- **Deal ID:** {deal_id}\n"
            f"- **Stage:** {old_stage} → **{new_stage}**\n\n"
            f"💡 *Next action:* Create a follow-up task to keep momentum."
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
            f"✅ **Task created successfully.**\n\n"
            f"- **Task ID:** {task_id}\n"
            f"- **Lead ID:** {lead_id}\n"
            f"- **Title:** {title}\n"
            f"- **Due Date:** {due_date}\n"
            f"- **Status:** Pending\n\n"
            f"💡 *Next action:* Check `tasks` to view all pending follow-ups."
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
            f"✅ **Activity logged.**\n\n"
            f"- **Activity ID:** {act_id}\n"
            f"- **Lead ID:** {lead_id}\n"
            f"- **Type:** {act_type}\n"
            f"- **Note:** {note}\n\n"
            f"💡 *Next action:* Type `activities` to view the full activity history."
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
                f"⚠️ **Lead already exists.**\n\n"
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
            f"✅ **Lead created successfully.**\n\n"
            f"- **Lead ID:** {lead_id}\n"
            f"- **Contact:** {contact_name}\n"
            f"- **Company:** {company_name}\n"
            f"- **Status:** New\n\n"
            f"💡 *Next action:* Type `create task for lead {lead_id} due tomorrow` to schedule a follow-up."
        )

    if op == "llm_write":
        return "✅ Operation processed."

    return "✅ Done."


def handle_delete(user_message: str) -> str:
    import re
    msg = user_message.lower()
    if "deal" in msg:
        if "last" in msg or "latest" in msg:
            df = read_query("SELECT id FROM deals ORDER BY id DESC LIMIT 1")
            if df.empty: return "No deals found to delete."
            deal_id = int(df.iloc[0]["id"])
            st.session_state["pending_write"] = {"type": "delete_deal", "deal_id": deal_id}
            return f"⚠️ **Confirm deletion of Deal ID {deal_id}?**\n\nType **yes** to permanently delete or **cancel** to abort."
        ids = re.findall(r'\b\d+\b', msg)
        if ids:
            st.session_state["pending_write"] = {"type": "delete_deal", "deal_id": int(ids[0])}
            return f"⚠️ **Confirm deletion of Deal ID {ids[0]}?**\n\nType **yes** to permanently delete or **cancel** to abort."
        return "Please specify which deal to delete — e.g. `delete deal ID 123`."
    if "lead" in msg:
        ids = re.findall(r'\b\d+\b', msg)
        if ids:
            st.session_state["pending_write"] = {"type": "delete_lead", "lead_id": int(ids[0])}
            return f"⚠️ **Confirm deletion of Lead ID {ids[0]}?**\n\nType **yes** to permanently delete or **cancel** to abort."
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
            return f"✅ Deal ID {deal_id} permanently deleted."
        if op == "delete_lead":
            lead_id = pending["lead_id"]
            st.session_state.pop("pending_write", None)
            execute_query("DELETE FROM leads WHERE id=:id", {"id": lead_id})
            return f"✅ Lead ID {lead_id} permanently deleted."
        return execute_pending_write()
    # Legacy pending_action
    pending_action = st.session_state.get("pending_action")
    if pending_action and pending_action.get("type") == "delete_deal":
        deal_id = pending_action["deal_id"]
        execute_query("DELETE FROM deals WHERE id=:id", {"id": deal_id})
        st.session_state["pending_action"] = None
        return f"✅ Deal ID {deal_id} permanently deleted."
    return "Nothing pending to confirm. What would you like to do?"

def format_agent_result(result: dict) -> str:
    if not isinstance(result, dict): return str(result)
    if result.get("status") == "validation_error":
        return "⚠️ **Validation failed:**\n\n" + "\n".join(f"- {e}" for e in result.get("errors", []))
    if result.get("status") == "clarification_needed":
        return f"🤔 **Clarification needed.**\n\n{result.get('message', '')}"
    if result.get("error"): return f"❌ **Error:** {result['error']}"
    if "task_id" in result:
        return (f"✅ **Follow-up task created.**\n\n"
                f"- **Task ID:** {result.get('task_id')}\n- **Lead ID:** {result.get('lead_id')}\n"
                f"- **Title:** {result.get('title')}\n- **Due:** {result.get('due_date')}")
    if "activity_id" in result:
        return (f"✅ **Activity logged.**\n\n"
                f"- **Lead ID:** {result.get('lead_id')}\n- **Type:** {result.get('activity_type')}\n"
                f"- **Note:** {result.get('note')}")
    if "deal_id" in result:
        action = "created" if result.get("created") else "updated"
        return (f"✅ **Deal {action}.**\n\n"
                f"- **Deal ID:** {result.get('deal_id')}\n- **Stage:** {result.get('stage')}\n"
                f"- **Value:** {result.get('value')}")
    if "old_status" in result:
        return (f"✅ **Lead status updated.**\n\n"
                f"- **Lead ID:** {result.get('lead_id')}\n"
                f"- **{result.get('old_status')} → {result.get('new_status')}**")
    if result.get("created") is True and "lead_id" in result:
        return (f"✅ **Lead created.**\n\n"
                f"- **Lead ID:** {result.get('lead_id')}\n- **Status:** {result.get('status', 'new')}")
    if result.get("created") is False and "lead_id" in result:
        return (f"⚠️ **Lead already exists.**\n\n{result.get('message', '')}\n\n"
                f"- **Existing Lead ID:** {result.get('lead_id')}")
    if result.get("updated") is False:
        return f"❌ {result.get('message', 'Record not found.')}"
    lines = [f"- **{k.replace('_',' ').title()}:** {v}" for k, v in result.items()]
    return "✅ **Action completed.**\n\n" + "\n".join(lines)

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
        return f"❌ Lead ID {lead_id} not found."
    r = df.iloc[0]
    st.session_state["last_lead_id"] = lead_id
    # tasks count
    df_t = read_query("SELECT COUNT(*) AS c FROM tasks WHERE lead_id=:id", {"id": lead_id})
    task_count = int(df_t.iloc[0]["c"]) if not df_t.empty else 0
    # activities count
    df_a = read_query("SELECT COUNT(*) AS c FROM activities WHERE lead_id=:id", {"id": lead_id})
    act_count = int(df_a.iloc[0]["c"]) if not df_a.empty else 0
    return (
        f"👤 **Lead ID {lead_id}**\n\n"
        f"- **Contact:** {r['contact_name']}\n"
        f"- **Email:** {r.get('email') or '—'}\n"
        f"- **Company:** {r['company_name']}\n"
        f"- **Status:** {r['status']}\n"
        f"- **Source:** {r['source']}\n"
        f"- **Owner:** {r['owner']}\n"
        f"- **Created:** {str(r['created_at'])[:10]}\n"
        f"- **Tasks:** {task_count} · **Activities:** {act_count}\n\n"
        f"💡 Type **activities**, **tasks**, or **deals** to dig deeper."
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
        return f"❌ No leads found matching **{search_text}**.\n\nTip: try `search FutureTech` or `show lead 100027`."
    if len(df) == 1:
        return _fetch_lead_full(int(df.iloc[0]["id"]))
    st.session_state["last_lead_id"] = int(df.iloc[0]["id"])
    rows = []
    for _, r in df.iterrows():
        rows.append(
            f"- **Lead {r['id']}** · {r['contact_name']} @ {r['company_name']} · "
            f"Status: `{r['status']}` · Owner: {r['owner']}"
        )
    return f"👤 **{len(df)} leads found for '{search_text}':**\n\n" + "\n".join(rows) + \
           f"\n\n💡 Type `show lead <ID>` to see full details."


def handle_direct_db(user_message: str) -> str:
    import re
    msg  = user_message.lower().strip()
    orig = user_message.strip()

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
            return f"📊 **Stage History for Lead {lead_id}:**\n\n{rows}"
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
        return f"📋 **Activity History — Lead {lead_id}** ({len(df)} records):\n\n{rows}"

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
        return f"✅ **Tasks — Lead {lead_id}** ({len(df)} records):\n\n{rows}"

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
        return f"📝 **Notes — Lead {lead_id}:**\n\n{rows}"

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
        return f"📋 **Deal {deal_id}:**\n\n{format_deal_row(df.iloc[0])}" if not df.empty else f"❌ Deal ID {deal_id} not found."
    if "last deal"    in msg:
        df = read_query(deal_query + " ORDER BY deals.id DESC LIMIT 1")
        return f"📋 **Last Deal:**\n\n{format_deal_row(df.iloc[0])}" if not df.empty else "No deals found."
    if "lowest deal"  in msg:
        df = read_query(deal_query + " ORDER BY deals.value ASC LIMIT 1")
        return f"📋 **Lowest Deal:**\n\n{format_deal_row(df.iloc[0])}" if not df.empty else "No deals found."
    if "highest deal" in msg:
        df = read_query(deal_query + " ORDER BY deals.value DESC LIMIT 1")
        return f"📋 **Highest Deal:**\n\n{format_deal_row(df.iloc[0])}" if not df.empty else "No deals found."

    # ── Context-aware follow-up (last_lead_id) ─────────────────────────────────
    last_lead_id = st.session_state.get("last_lead_id")
    if last_lead_id and any(w in msg for w in ["deal", "more", "full", "detail"]):
        df = read_query("SELECT id,value,stage,expected_close_date FROM deals WHERE lead_id=:id ORDER BY id DESC LIMIT 10", {"id": last_lead_id})
        if df.empty: return f"No deals for Lead ID {last_lead_id}."
        rows = "\n".join(f"- Deal {r['id']}: ${float(r['value']):,.0f} — {r['stage']}" for _,r in df.iterrows())
        return f"💼 **Deals for Lead {last_lead_id}:**\n\n{rows}"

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
    crm_context    = get_crm_context()

    # For analytical questions, run a safe live SQL query. If it succeeds, answer
    # directly from the rows with a focused prompt (no greeting example to fall back to).
    if needs_data_query(user_message):
        query_result = run_analytical_query(user_message)
        if query_result.get("ok"):
            focused_prompt = f"""You are SalesNova CRM Assistant. Answer the user's question using ONLY the live query results below — these are real rows from the CRM database.

User question: {user_message}

Live query results:
{format_query_result(query_result)}

Rules:
- Answer the question directly and concisely using the rows above.
- If it says 0 matching rows, state clearly that NO records match the criteria. Do NOT say the data is unavailable, and do NOT greet the user.
- Use bullet points for lists. Format money with commas and a $ sign.
- End with one short, relevant next-step question."""
            response = get_llm().invoke(focused_prompt).content
            return {"agent": selected_agent, "response": response, "sources": sources}

    live_query_context = "Not needed."
    prompt = f"""You are SalesNova CRM Assistant — a professional sales operations AI. Respond only about CRM tasks.
If the user sends a greeting or casual message, respond in one sentence and redirect to CRM tasks.

User request: {user_message}
Selected specialist agent: {selected_agent}
Conversation memory (last 3 turns): {memory_context}
Live CRM database: {crm_context}
Live query results (real rows from the database for this question): {live_query_context}
Sales knowledge base (RAG): {rag_context}

Response rules:
- Always respond as a professional CRM assistant, not a general chatbot.
- Keep responses structured: use bullet points or short paragraphs.
- For CRM questions: reference the live database numbers above — pull actual figures each time, never reuse numbers from prior turns.
- When "Live query results" are provided, base your answer ONLY on those rows. If it says 0 matching rows, state clearly that no records match the criteria — do NOT say the data is unavailable.
- For sales strategy questions: use the RAG knowledge base above.
- Never invent leads, deals, or policies that are not in the context.
- If an email or follow-up template is available in RAG, use it directly — do not ask for more info.
- If something critical is missing (like a client name), ask for only that one thing.
- If the message is short or ambiguous and doesn't map to any CRM action, ask a brief clarifying question.
- End every response with a clear next action or question to move the sales process forward.

Examples of professional response STYLE (always substitute real numbers from context, never placeholders):
- Greeting → "Welcome to SalesNova. You have [actual lead count] active leads and a pipeline value of [actual value]. How can I help — leads, deals, reports, or follow-ups?"
- Lead question → "Based on your CRM data, here are the relevant leads: [details]. Recommended next action: schedule a follow-up call within 48 hours."
- Report request → "Here is your pipeline summary: [actual numbers]. Do you want a breakdown by owner or source?"
- Ambiguous → "I'm not sure what you'd like to do — could you clarify? For example: check a lead, update a deal, or view a report." """
    response = get_llm().invoke(prompt).content
    return {"agent": selected_agent, "response": response, "sources": sources}

# ─────────────────────────────────────────────────────────────────────────────
# UI HELPERS
# ─────────────────────────────────────────────────────────────────────────────
def render_copy_button(text: str, key: str) -> None:
    safe = text.replace("\\","\\\\").replace("`","\\`").replace("$","\\$").replace('"','\\"')
    html = (
        '<div style="display:flex;justify-content:flex-end;margin-top:6px;">'
        '<button class="copy-btn" id="cpb_' + key + '" '
        'onclick="navigator.clipboard.writeText(`' + safe + '`).then(()=>{'
        "var b=document.getElementById('cpb_" + key + "');"
        "var o=b.textContent;b.textContent='✓ Copied';b.style.color='#4ade80';"
        "setTimeout(()=>{b.textContent=o;b.style.color='';},2000);})\">"
        '📋 Copy</button></div>'
    )
    st.markdown(html, unsafe_allow_html=True)

def render_sources(sources: list[str]) -> None:
    if not sources: return
    pills = "".join(f'<span class="src-pill">📄 {s}</span>' for s in sources)
    st.markdown(f'<div style="margin-top:8px">{pills}</div>', unsafe_allow_html=True)

def word_stream(text: str):
    for word in text.split():
        yield word + " "
        time.sleep(0.018)

def page_header(title: str, subtitle: str, show_badge: bool = True) -> None:
    now = datetime.now().strftime("%b %d · %H:%M")
    badge = (
        f'<div class="badge-live"><div class="badge-live-dot"></div>{now}</div>'
        if show_badge else ""
    )
    st.markdown(
        f'<div class="page-hdr">'
        f'<div class="page-hdr-left"><h1>{title}</h1><p>{subtitle}</p></div>'
        f'{badge}</div>',
        unsafe_allow_html=True,
    )

# ─────────────────────────────────────────────────────────────────────────────
# PAGE: DASHBOARD
# ─────────────────────────────────────────────────────────────────────────────
def page_dashboard():
    import plotly.graph_objects as go

    page_header("Dashboard", f"{total_leads:,} leads · {total_deals:,} deals · GPT-4o-mini")

    kpis = [
        ("💰", "Total Revenue",    f"${total_revenue/1_000_000:.1f}M",  "+12.4% MoM"),
        ("📈", "Pipeline Value",   f"${pipeline_val/1_000_000:.1f}M",   "+8.2%"),
        ("👤", "Total Leads",      f"{total_leads:,}",                  "+34 this week"),
        ("🤝", "Deals Closed",     f"{closed_deals:,}",                 "+4 this week"),
        ("💹", "MRR",              f"${mrr/1_000:.0f}K",                "+15.3%"),
        ("📊", "Conversion",       f"{conversion_rate:.1f}%",           "+2.1 pts"),
        ("💼", "Avg Deal Size",    f"${avg_deal_size:,.0f}",            "Active deals"),
        ("🎯", "Quota Attainment", f"{quota_attainment}%",              "Target: 90%"),
    ]
    html = '<div class="kpi-grid">'
    for icon, label, val, delta in kpis:
        html += (
            f'<div class="kpi-card">'
            f'<div class="kpi-icon-wrap">{icon}</div>'
            f'<div class="kpi-label">{label}</div>'
            f'<div class="kpi-value">{val}</div>'
            f'<div class="kpi-delta">↑ {delta}</div>'
            f'</div>'
        )
    html += '</div>'
    st.markdown(html, unsafe_allow_html=True)

    col1, col2 = st.columns(2, gap="medium")
    base = total_revenue / 12 if total_revenue > 0 else 45_000
    months = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"]
    rev_vals = [base * (0.7 + 0.05*i + 0.05*(i%3==0)) for i in range(12)]
    tgt_vals = [base * 1.1] * 12

    with col1:
        st.markdown('<div class="card"><div class="card-title"><div class="card-title-icon">📈</div>Revenue Trend</div>', unsafe_allow_html=True)
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=months, y=rev_vals, name="Revenue",
            line=dict(color="#38bdf8", width=2.5), fill="tozeroy",
            fillcolor="rgba(56,189,248,.07)", mode="lines+markers",
            marker=dict(size=4, color="#38bdf8")))
        fig.add_trace(go.Scatter(x=months, y=tgt_vals, name="Target",
            line=dict(color="#f472b6", width=1.5, dash="dash"), mode="lines"))
        fig.update_layout(
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            font=dict(color="#64748b", family="Inter", size=11),
            legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(color="#64748b")),
            margin=dict(l=0,r=0,t=4,b=0), height=210,
            xaxis=dict(showgrid=False, color="#334155"),
            yaxis=dict(showgrid=True, gridcolor="rgba(255,255,255,.04)", color="#334155"),
        )
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
        st.markdown('</div>', unsafe_allow_html=True)

    with col2:
        st.markdown('<div class="card"><div class="card-title"><div class="card-title-icon">📊</div>Pipeline by Stage</div>', unsafe_allow_html=True)
        stage_df = read_query("SELECT stage, COUNT(*) AS count FROM deals GROUP BY stage ORDER BY count DESC LIMIT 6")
        if not stage_df.empty:
            stages = stage_df["stage"].tolist()
            counts = stage_df["count"].tolist()
            colors = ["#1e3a5f","#1a5276","#0e7bbf","#38bdf8","#7dd3fc","#f472b6"][:len(stages)]
            fig2 = go.Figure(go.Bar(y=stages, x=counts, orientation="h",
                marker=dict(color=colors, line=dict(width=0)),
                text=counts, textposition="outside", textfont=dict(color="#64748b", size=11)))
            fig2.update_layout(
                paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                font=dict(color="#64748b", family="Inter", size=11),
                margin=dict(l=0,r=30,t=4,b=0), height=210,
                xaxis=dict(showgrid=True, gridcolor="rgba(255,255,255,.04)", color="#334155"),
                yaxis=dict(showgrid=False, color="#64748b"),
            )
            st.plotly_chart(fig2, use_container_width=True, config={"displayModeBar": False})
        else:
            st.info("No deal data.")
        st.markdown('</div>', unsafe_allow_html=True)

    st.markdown('<div class="card"><div class="card-title"><div class="card-title-icon">⚡</div>Recent Activity</div>', unsafe_allow_html=True)
    acts = read_query("""
        SELECT activities.activity_type, activities.note, activities.created_at,
               contacts.name AS contact_name
        FROM activities JOIN leads ON activities.lead_id=leads.id
        JOIN contacts ON leads.contact_id=contacts.id
        ORDER BY activities.created_at DESC LIMIT 6
    """)
    if not acts.empty:
        rows_html = ""
        for _, r in acts.iterrows():
            rows_html += (
                '<div style="display:flex;gap:12px;align-items:flex-start;padding:10px 0;border-bottom:1px solid rgba(255,255,255,.03);">'
                '<div style="width:7px;height:7px;border-radius:50%;background:#f472b6;box-shadow:0 0 0 3px rgba(244,114,182,.2);margin-top:5px;flex-shrink:0;"></div>'
                '<div><div style="font-size:12.5px;color:#cbd5e1;">'
                f'<b style="color:#f9a8d4">{r["contact_name"]}</b> · {r["activity_type"]} — {r["note"]}'
                f'</div><div style="font-size:10.5px;color:#475569;margin-top:2px;">{str(r["created_at"])[:16]}</div></div></div>'
            )
        st.markdown(rows_html, unsafe_allow_html=True)
    else:
        st.info("No recent activity.")
    st.markdown('</div>', unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────────────────────
# PAGE: AI ASSISTANT
# ─────────────────────────────────────────────────────────────────────────────
def page_ai():
    page_header("AI Assistant", "GPT-4o-mini · Agentic RAG · Neon pgvector Knowledge Base", show_badge=False)

    quick_actions = [
        ("📊","Pipeline summary"), ("👤","Recent leads"), ("💼","Highest value deal"),
        ("📧","Draft follow-up email"), ("📈","Qualification tips"), ("🎯","Coaching advice"),
    ]
    # Use real st.button so clicks are handled by Streamlit natively.
    # CSS below styles them to look like the chip design.
    cols = st.columns(len(quick_actions))
    chosen_prompt = None
    for col, (icon, label) in zip(cols, quick_actions):
        with col:
            if st.button(f"{icon} {label}", key=f"chip_{label}", use_container_width=True):
                chosen_prompt = f"{icon} {label}"

    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    # Chip click feeds into the same pipeline as a typed message
    if chosen_prompt:
        st.session_state["_chip_prompt"] = chosen_prompt
        st.rerun()

    # Drain a pending chip prompt (set on the previous run)
    chip_prompt = st.session_state.pop("_chip_prompt", None)

    if prompt := (chip_prompt or st.chat_input("Ask anything about your pipeline, leads, or deals…")):
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        msg_type = classify_message(prompt)
        with st.chat_message("assistant"):
            if msg_type == "cancel":
                if st.session_state.get("pending_write"):
                    st.session_state["pending_write"] = None
                    response = "🚫 CRM update cancelled. Nothing was written to the database."
                elif st.session_state.get("pending_action"):
                    st.session_state["pending_action"] = None
                    response = "🚫 Action cancelled. Nothing was changed."
                else:
                    response = "There is nothing pending to cancel."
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
            elif msg_type == "write":
                response = handle_write_preview(prompt)
                st.markdown(response)
            else:
                result   = run_manager_agent(prompt)
                response = result["response"]
                sources  = result.get("sources", [])
                st.write_stream(word_stream(response))
                render_copy_button(response, key=f"msg_{len(st.session_state.messages)}")
                render_sources(sources)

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
                html += '<div class="kb-closed-badge">✅ Closed</div>'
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
def page_analytics():
    import plotly.graph_objects as go

    page_header("Analytics & Reports", "Revenue trends, pipeline funnel, win/loss analysis")
    tab1, tab2, tab3 = st.tabs(["Revenue", "Pipeline Funnel", "Win / Loss"])

    base = total_revenue / 12 if total_revenue > 0 else 42_000
    months = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"]

    with tab1:
        st.markdown('<div class="card"><div class="card-title"><div class="card-title-icon">💹</div>Monthly Revenue</div>', unsafe_allow_html=True)
        vals = [base * (0.65 + 0.04*i + 0.06*(i%4==0)) for i in range(12)]
        fig = go.Figure(go.Bar(x=months, y=vals,
            marker=dict(color=vals, colorscale=[[0,"#1e3a5f"],[.5,"#38bdf8"],[1,"#f472b6"]], line=dict(width=0)),
            text=[f"${v/1000:.0f}K" for v in vals], textposition="outside", textfont=dict(color="#64748b", size=10)))
        fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            font=dict(color="#64748b",family="Inter",size=11), margin=dict(l=0,r=0,t=4,b=0), height=280,
            xaxis=dict(showgrid=False,color="#334155"), yaxis=dict(showgrid=True,gridcolor="rgba(255,255,255,.04)",color="#334155"))
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
        st.markdown('</div>', unsafe_allow_html=True)

    with tab2:
        st.markdown('<div class="card"><div class="card-title"><div class="card-title-icon">📊</div>Pipeline Funnel</div>', unsafe_allow_html=True)
        stages = ["Prospecting","Qualification","Proposal","Negotiation","Closed Won"]
        counts_raw = []
        for s in stages:
            df = read_query("SELECT COUNT(*) AS c FROM deals WHERE stage=:s", {"s": s})
            counts_raw.append(int(df.iloc[0]["c"]) if not df.empty else 0)
        if sum(counts_raw) == 0:
            counts_raw = [120, 85, 52, 31, 18]
        fig2 = go.Figure(go.Funnel(y=stages, x=counts_raw, textinfo="value+percent initial",
            marker=dict(color=["#1e3a5f","#1a5276","#0e7bbf","#38bdf8","#f472b6"]),
            textfont=dict(color="#f0f4ff")))
        fig2.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            font=dict(color="#64748b",family="Inter",size=12), margin=dict(l=0,r=0,t=4,b=0), height=280)
        st.plotly_chart(fig2, use_container_width=True, config={"displayModeBar": False})
        st.markdown('</div>', unsafe_allow_html=True)

    with tab3:
        st.markdown('<div class="card"><div class="card-title"><div class="card-title-icon">🎯</div>Win / Loss Analysis</div>', unsafe_allow_html=True)
        win  = closed_deals or 18
        loss = max(5, int(win * 0.4))
        open_ = max(10, total_deals - win - loss)
        fig3 = go.Figure(go.Pie(labels=["Won","Lost","Open"], values=[win,loss,open_], hole=0.58,
            marker=dict(colors=["#f472b6","#334155","#38bdf8"]), textfont=dict(color="#f0f4ff",size=12)))
        fig3.update_layout(paper_bgcolor="rgba(0,0,0,0)",
            font=dict(color="#64748b",family="Inter"),
            legend=dict(bgcolor="rgba(0,0,0,0)",font=dict(color="#64748b")),
            margin=dict(l=0,r=0,t=4,b=0), height=280)
        st.plotly_chart(fig3, use_container_width=True, config={"displayModeBar": False})
        st.markdown('</div>', unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────────────────────
# PAGE: TEAM
# ─────────────────────────────────────────────────────────────────────────────
def page_team():
    page_header("Team Performance", "Rep quotas, closed revenue, and pipeline contribution")

    reps = [
        ("Sarah Chen",    "Enterprise",  "$284K", "$320K", 89),
        ("Marcus Hill",   "Mid-Market",  "$196K", "$240K", 82),
        ("Aisha Patel",   "SMB",         "$143K", "$160K", 89),
        ("Tom Rivera",    "Enterprise",  "$312K", "$380K", 82),
        ("Emma Walsh",    "Mid-Market",  "$167K", "$200K", 84),
        ("James Park",    "SMB",         "$98K",  "$120K", 82),
        ("Leila Nasser",  "Enterprise",  "$251K", "$300K", 84),
        ("Chris Okonkwo", "Mid-Market",  "$134K", "$160K", 84),
    ]

    tbl = (
        '<div class="card" style="padding:0;overflow:hidden;">'
        '<table class="sn-table"><thead><tr>'
        '<th>Rep</th><th>Segment</th><th>Revenue</th><th>Quota</th><th>Attainment</th>'
        '</tr></thead><tbody>'
    )
    for name, seg, rev, quota, pct in reps:
        initials = "".join(p[0] for p in name.split()[:2])
        tbl += (
            f'<tr>'
            f'<td><span class="av">{initials}</span><b>{name}</b></td>'
            f'<td>{seg}</td>'
            f'<td style="color:#f472b6;font-weight:700">{rev}</td>'
            f'<td style="color:#64748b">{quota}</td>'
            f'<td><div style="display:flex;align-items:center;gap:10px;">'
            f'<div class="q-bar"><div class="q-fill" style="width:{pct}%"></div></div>'
            f'<span style="font-size:12px;color:#7dd3fc;font-weight:700">{pct}%</span></div></td>'
            f'</tr>'
        )
    tbl += '</tbody></table></div>'
    st.markdown(tbl, unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────────────────────
# PAGE: INTEGRATIONS
# ─────────────────────────────────────────────────────────────────────────────
def page_integrations():
    page_header("Integrations", "Connect your tools to SalesNova")

    integrations = [
        ("📧","Gmail",          "Email sync, tracking, and smart compose",          True),
        ("📅","Google Calendar","Meeting scheduling and task sync",                  True),
        ("💬","Slack",          "Real-time notifications and deal alerts",           True),
        ("💳","Stripe",         "Revenue, MRR, and subscription tracking",           True),
        ("🤖","OpenAI",         "AI-powered insights, drafts, and recommendations",  True),
        ("🔗","LinkedIn",       "Lead enrichment and profile data sync",             False),
        ("📞","Twilio",         "SMS campaigns and call tracking",                  False),
        ("📊","HubSpot",        "Bi-directional CRM data sync",                     False),
        ("📋","Zapier",         "No-code automation workflows",                     False),
        ("🗂️","Notion",         "Docs, wikis, and knowledge base sync",              False),
    ]

    st.markdown('<div class="card">', unsafe_allow_html=True)
    html = '<div class="int-grid">'
    for icon, name, desc, connected in integrations:
        status = (f'<div class="int-on"><div class="dot-on"></div>Connected</div>'
                  if connected else
                  f'<div class="int-off"><div class="dot-off"></div>Not connected</div>')
        html += (
            f'<div class="int-card">'
            f'<div class="int-card-hdr"><div class="int-icon">{icon}</div>'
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
        st.markdown('<div class="card"><div class="card-title"><div class="card-title-icon">🤖</div>AI Configuration</div>', unsafe_allow_html=True)
        for k, v, d in [
            ("AI Model",           "gpt-4o-mini",             "Language model for agent responses"),
            ("RAG Knowledge Base", "Neon pgvector · 5 tools",  "Vector store for sales intelligence"),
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
        st.markdown('<div class="card"><div class="card-title"><div class="card-title-icon">🔔</div>Notifications</div>', unsafe_allow_html=True)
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
        st.markdown('<div class="card"><div class="card-title"><div class="card-title-icon">💳</div>Team & Billing</div>', unsafe_allow_html=True)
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
