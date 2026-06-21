from __future__ import annotations

import os
import pandas as pd
import streamlit as st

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


load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

st.set_page_config(
    page_title="Sales Nova CRM",
    page_icon="📈",
    layout="wide",
)

st.title("📈 Sales Nova CRM")
st.caption("AI CRM Assistant powered by Manager Agent, PostgreSQL, RAG, Memory, and LLM")


@st.cache_resource
def get_engine():
    if not DATABASE_URL:
        st.error("DATABASE_URL is missing in .env")
        st.stop()

    return create_engine(DATABASE_URL)


@st.cache_resource
def get_llm():
    return ChatOpenAI(
        model="gpt-4o-mini",
        temperature=0.2,
    )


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


def get_pipeline_value() -> float:
    # Pipeline value = open deals only. Won/lost deals are closed and don't
    # belong in a "what's still in the pipeline" figure.
    deals_df = read_query("SELECT * FROM deals WHERE stage = 'open'")

    if deals_df.empty:
        return 0

    for col in ["value", "amount", "deal_value", "estimated_value"]:
        if col in deals_df.columns:
            return float(deals_df[col].fillna(0).sum())

    return 0


def get_pending_approvals() -> int:
    df = read_query("""
        SELECT COUNT(*) AS count
        FROM approvals
        WHERE status = 'pending'
    """)

    if df.empty:
        return 0

    return int(df.iloc[0]["count"])


def detect_agent(user_input: str) -> str:
    text_input = user_input.lower()

    if any(word in text_input for word in ["qualify", "qualified", "lead score", "lead qualification"]):
        return "Lead Qualification Agent"

    if any(word in text_input for word in ["deal", "stage", "pricing", "discount", "proposal"]):
        return "Deal Management Agent"

    if any(word in text_input for word in ["email", "follow up", "follow-up", "message", "template", "write"]):
        return "Follow-up Agent"

    if any(word in text_input for word in ["report", "pipeline", "analytics", "dashboard"]):
        return "Reporting Agent"

    return "CRM Agent"


def run_rag_for_agent(agent_name: str, user_message: str) -> str:
    if agent_name == "Lead Qualification Agent":
        return search_lead_qualification_knowledge.invoke({"query": user_message})

    if agent_name == "Deal Management Agent":
        return search_deal_management_knowledge.invoke({"query": user_message})

    if agent_name == "Follow-up Agent":
        return search_followup_knowledge.invoke({"query": user_message})

    if agent_name == "Reporting Agent":
        return search_reporting_knowledge.invoke({"query": user_message})

    return search_sales_knowledge.invoke({"query": user_message})


def extract_sources(rag_result: str) -> list[str]:
    sources = []

    for line in rag_result.splitlines():
        if line.startswith("Source:"):
            source = line.replace("Source:", "").strip()
            if source not in sources:
                sources.append(source)

    return sources


def get_crm_context() -> str:
    leads_count = get_count("leads")
    deals_count = get_count("deals")
    pending_approvals = get_pending_approvals()
    pipeline_value = get_pipeline_value()

    # Lowest deal by value
    lowest_deal_df = read_query("""
        SELECT deals.id, deals.value, deals.stage, deals.expected_close_date,
               companies.name AS company_name
        FROM deals
        JOIN leads ON deals.lead_id = leads.id
        JOIN companies ON leads.company_id = companies.id
        ORDER BY deals.value ASC
        LIMIT 1
    """)

    # Highest deal by value
    highest_deal_df = read_query("""
        SELECT deals.id, deals.value, deals.stage, deals.expected_close_date,
               companies.name AS company_name
        FROM deals
        JOIN leads ON deals.lead_id = leads.id
        JOIN companies ON leads.company_id = companies.id
        ORDER BY deals.value DESC
        LIMIT 1
    """)

    lowest = ""
    if not lowest_deal_df.empty:
        r = lowest_deal_df.iloc[0]
        lowest = f"Deal ID: {r['id']}, Company: {r['company_name']}, Value: {r['value']:,.0f}, Stage: {r['stage']}, Close Date: {r['expected_close_date']}"

    highest = ""
    if not highest_deal_df.empty:
        r = highest_deal_df.iloc[0]
        highest = f"Deal ID: {r['id']}, Company: {r['company_name']}, Value: {r['value']:,.0f}, Stage: {r['stage']}, Close Date: {r['expected_close_date']}"

    return f"""
CRM database summary:
- Total leads: {leads_count}
- Total deals: {deals_count}
- Pending approvals: {pending_approvals}
- Pipeline value: {pipeline_value:,.0f}
- Lowest deal by value: {lowest}
- Highest deal by value: {highest}
"""


def get_memory_context() -> str:
    messages = st.session_state.get("messages", [])[-6:]

    memory_lines = []
    for message in messages:
        memory_lines.append(f"{message['role']}: {message['content']}")

    return "\n".join(memory_lines)


NON_CRM_RESPONSES = {
    "greeting": "Welcome to SalesNova. How can I help you today — leads, deals, reports, or follow-ups?",
    "smalltalk": "I'm your CRM assistant. I can help with leads, deals, pipeline reports, and follow-ups. What do you need?",
    "offtopic": "I can only assist with CRM tasks — leads, deals, pipeline, and follow-ups. Please ask a CRM-related question.",
}

WRITE_KEYWORDS = [
    "add", "create", "new lead", "insert", "update", "move", "change stage",
    "log a call", "log call", "call with lead", "email lead", "log activity", "add note", "note for lead"]
DELETE_KEYWORDS  = ["delete", "remove", "drop"]
CONFIRM_KEYWORDS = ["yes", "confirm", "ok", "sure", "proceed", "do it", "go ahead"]
CANCEL_KEYWORDS  = ["cancel", "no", "stop", "nevermind", "never mind", "abort"]
DIRECT_DB_TRIGGERS = [
    "last deal",
    "lowest deal",
    "highest deal",
    "show deal",
    "show me deal",
    "deal",
    "deals",
    "last lead",
    "lowest lead",
    "highest lead",
    "show lead",
    "show me lead",
    "lead id",
    "deal id",
    "lead history",
    "find lead",
    "find leads",
    "activities",
    "activity",
    "tasks",
    "task",
    "notes",
    "note",
    "show tasks",
    "show notes",
]


def classify_message(user_message: str) -> str:
    msg = user_message.lower().strip()

    greetings = [
        "hi", "hello", "hey",
        "good morning", "good evening", "good afternoon",
        "salam", "مرحبا"
    ]

    smalltalk = [
        "how are you", "what's up", "how do you do",
        "who are you", "what can you do"
    ]

    # Cancel takes priority over confirm/everything else while a pending action exists
    has_pending = bool(st.session_state.get("pending_write") or st.session_state.get("pending_action"))
    if has_pending and any(msg == c or msg.startswith(c) for c in CANCEL_KEYWORDS):
        return "cancel"

    # Confirm first
    if any(msg == c or msg.startswith(c) for c in CONFIRM_KEYWORDS):
        return "confirm"

    # Delete second
    if any(k in msg for k in DELETE_KEYWORDS):
        return "delete"

    # Write actions before direct_db
    if any(k in msg for k in WRITE_KEYWORDS):
        return "write"

    # Direct DB lookups
    if any(t in msg for t in DIRECT_DB_TRIGGERS):
        return "direct_db"

    if any(msg == g or msg.startswith(g) for g in greetings):
        return "greeting"

    if any(s in msg for s in smalltalk):
        return "smalltalk"

    # Don't hard-reject as offtopic just because no exact keyword matched —
    # phrasing varies too much for a fixed list to cover. Let the LLM-backed
    # agent (which has the full CRM system prompt) make that call instead.
    return "crm"


def needs_rag(agent_name: str, user_message: str) -> bool:
    # These agents always need RAG — their answers depend on the knowledge base
    always_rag = {"CRM Agent", "Lead Qualification Agent", "Follow-up Agent", "Deal Management Agent"}
    if agent_name in always_rag:
        return True
    # Reporting Agent — pure DB numbers, no knowledge base needed
    return False


def handle_delete(user_message: str) -> str:
    msg = user_message.lower()

    # Delete deal
    if "deal" in msg:
        if "last" in msg or "latest" in msg:
            df = read_query("SELECT id FROM deals ORDER BY id DESC LIMIT 1")
            if df.empty:
                return "No deals found to delete."
            deal_id = int(df.iloc[0]["id"])
            execute_query("DELETE FROM deals WHERE id = :id", {"id": deal_id})
            return f"✅ Deal ID {deal_id} has been deleted from the database."

        # Try to find deal ID mentioned in message
        import re
        ids = re.findall(r'\b\d+\b', msg)
        if ids:
            deal_id = int(ids[0])
            execute_query("DELETE FROM deals WHERE id = :id", {"id": deal_id})
            return f"✅ Deal ID {deal_id} has been deleted from the database."

        return "Please specify which deal to delete — say 'delete deal ID 123' or 'delete the last deal'."

    # Delete lead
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
    # No pending action — treat as agreement, continue last context
    last = st.session_state.get("last_db_result")
    if last:
        return last
    return "What would you like to do? You can show deals, leads, reports, or add/delete records."


def format_agent_result(result: dict) -> str:
    """Turn a raw tool/agent result dict into a readable chat message."""
    if not isinstance(result, dict):
        return str(result)

    if result.get("status") == "validation_error":
        errors = "\n".join(f"- {e}" for e in result.get("errors", []))
        return f"⚠️ **Validation failed:**\n\n{errors}"

    if result.get("status") == "clarification_needed":
        return f"🤔 **Clarification needed.**\n\n{result.get('message', '')}"

    if result.get("error"):
        return f"❌ **Error:** {result['error']}"

    # Follow-up task created
    if "task_id" in result:
        return (
            f"✅ **Follow-up task created.**\n\n"
            f"- **Task ID:** {result.get('task_id')}\n"
            f"- **Lead ID:** {result.get('lead_id')}\n"
            f"- **Title:** {result.get('title')}\n"
            f"- **Due:** {result.get('due_date')}"
        )

    # Activity logged
    if "activity_id" in result:
        return (
            f"✅ **Activity logged.**\n\n"
            f"- **Lead ID:** {result.get('lead_id')}\n"
            f"- **Type:** {result.get('activity_type')}\n"
            f"- **Note:** {result.get('note')}"
        )

    # Deal updated/created
    if "deal_id" in result:
        action = "created" if result.get("created") else "updated"
        return (
            f"✅ **Deal {action}.**\n\n"
            f"- **Deal ID:** {result.get('deal_id')}\n"
            f"- **Stage:** {result.get('stage')}\n"
            f"- **Value:** {result.get('value')}"
        )

    # Lead status updated
    if "old_status" in result:
        return (
            f"✅ **Lead status updated.**\n\n"
            f"- **Lead ID:** {result.get('lead_id')}\n"
            f"- **{result.get('old_status')} → {result.get('new_status')}**"
        )

    # Lead created
    if result.get("created") is True and "lead_id" in result:
        return (
            f"✅ **Lead created successfully.**\n\n"
            f"- **Lead ID:** {result.get('lead_id')}\n"
            f"- **Status:** {result.get('status', 'new')}"
        )

    # Lead already exists
    if result.get("created") is False and "lead_id" in result:
        return (
            f"⚠️ **Lead already exists.**\n\n"
            f"{result.get('message', '')}\n\n"
            f"- **Existing Lead ID:** {result.get('lead_id')}"
        )

    if result.get("updated") is False:
        return f"❌ {result.get('message', 'Record not found.')}"

    # Generic fallback — pretty key/value list instead of a raw dict repr
    lines = [f"- **{k.replace('_', ' ').title()}:** {v}" for k, v in result.items()]
    return "✅ **Action completed.**\n\n" + "\n".join(lines)


def format_deal_row(r) -> str:
    return (
        f"- **Deal ID:** {r['id']}\n"
        f"- **Company:** {r['company_name']}\n"
        f"- **Value:** ${float(r['value']):,.0f}\n"
        f"- **Stage:** {r['stage']}\n"
        f"- **Close Date:** {r['expected_close_date'] or 'Not set'}"
    )


def handle_direct_db(user_message: str) -> str:
    msg = user_message.lower()
    import re

    # Find lead by contact/company name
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
            WHERE LOWER(contacts.name) LIKE :q
               OR LOWER(companies.name) LIKE :q
            ORDER BY leads.id DESC
            LIMIT 10
        """, {"q": f"%{search_text.lower()}%"})

        if df.empty:
            return f"❌ No leads found for: {search_text}"

        st.session_state["last_lead_id"] = int(df.iloc[0]["id"])

        rows = []
        for _, r in df.iterrows():
            rows.append(
                f"- **Lead ID:** {r['id']} | "
                f"**Contact:** {r['contact_name']} | "
                f"**Company:** {r['company_name']} | "
                f"**Status:** {r['status']} | "
                f"**Owner:** {r['owner']}"
            )

        return "👤 **Lead Search Results:**\n\n" + "\n".join(rows)
    
    deal_query = """
        SELECT deals.id, deals.value, deals.stage, deals.expected_close_date,
               companies.name AS company_name
        FROM deals
        JOIN leads ON deals.lead_id = leads.id
        JOIN companies ON leads.company_id = companies.id
    """

    # Show specific deal by ID
    id_match = re.search(r'deal\s+id\s+(\d+)', msg)
    if id_match:
        deal_id = int(id_match.group(1))
        df = read_query(deal_query + " WHERE deals.id = :id", {"id": deal_id})
        if df.empty:
            return f"❌ Deal ID {deal_id} not found. It may have been deleted."
        return f"📋 **Deal ID {deal_id}:**\n\n{format_deal_row(df.iloc[0])}"

    # Last deal
    if "last deal" in msg:
        df = read_query(deal_query + " ORDER BY deals.id DESC LIMIT 1")
        if df.empty:
            return "No deals found in the database."
        return f"📋 **Last Deal:**\n\n{format_deal_row(df.iloc[0])}"

    # Lowest deal
    if "lowest deal" in msg:
        df = read_query(deal_query + " ORDER BY deals.value ASC LIMIT 1")
        if df.empty:
            return "No deals found in the database."
        return f"📋 **Lowest Deal by Value:**\n\n{format_deal_row(df.iloc[0])}"

    # Highest deal
    if "highest deal" in msg:
        df = read_query(deal_query + " ORDER BY deals.value DESC LIMIT 1")
        if df.empty:
            return "No deals found in the database."
        return f"📋 **Highest Deal by Value:**\n\n{format_deal_row(df.iloc[0])}"

    # Show specific lead by ID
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
            return f"❌ Lead ID {lead_id} not found. It may have been deleted or does not exist."
        r = df.iloc[0]
        st.session_state["last_lead_id"] = lead_id
        return (
            f"👤 **Lead ID {lead_id} Details:**\n\n"
            f"- **Contact:** {r['contact_name']}\n"
            f"- **Company:** {r['company_name']}\n"
            f"- **Status:** {r['status']}\n"
            f"- **Source:** {r['source']}\n"
            f"- **Owner:** {r['owner']}\n"
            f"- **Created At:** {r['created_at']}\n\n"
            f"Type **activities**, **tasks**, or **deals** to see more details."
        )

    # Activities / tasks / deals for last viewed lead
    last_lead_id = st.session_state.get("last_lead_id")
    if any(w in msg for w in ["activit", "task", "note", "deal"]) and last_lead_id:
        if "activit" in msg or "note" in msg:
            df = read_query("""
                SELECT activity_type, note, created_at FROM activities
                WHERE lead_id = :id ORDER BY created_at DESC LIMIT 10
            """, {"id": last_lead_id})
            if df.empty:
                return f"No activities found for Lead ID {last_lead_id}."
            rows = "\n".join(f"- **{r['activity_type']}**: {r['note']} _(_{r['created_at']}_)_" for _, r in df.iterrows())
            return f"📋 **Activities for Lead ID {last_lead_id}:**\n\n{rows}"

        if "task" in msg:
            df = read_query("""
                SELECT title, status, due_date FROM tasks
                WHERE lead_id = :id ORDER BY due_date ASC LIMIT 10
            """, {"id": last_lead_id})
            if df.empty:
                return f"No tasks found for Lead ID {last_lead_id}."
            rows = "\n".join(f"- **{r['title']}** — {r['status']} (due: {r['due_date']})" for _, r in df.iterrows())
            return f"✅ **Tasks for Lead ID {last_lead_id}:**\n\n{rows}"

        if "deal" in msg:
            df = read_query("""
                SELECT id, value, stage, expected_close_date FROM deals
                WHERE lead_id = :id ORDER BY id DESC LIMIT 10
            """, {"id": last_lead_id})
            if df.empty:
                return f"No deals found for Lead ID {last_lead_id}."
            rows = "\n".join(f"- Deal ID {r['id']}: ${float(r['value']):,.0f} — {r['stage']}" for _, r in df.iterrows())
            return f"💼 **Deals for Lead ID {last_lead_id}:**\n\n{rows}"
                # Find lead by contact/company name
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
                WHERE LOWER(contacts.name) LIKE :q
                    OR LOWER(companies.name) LIKE :q
                ORDER BY leads.id DESC
                LIMIT 10
            """, {"q": f"%{search_text.lower()}%"})

            if df.empty:
                return f"❌ No leads found for: {search_text}"

            st.session_state["last_lead_id"] = int(df.iloc[0]["id"])

            rows = []
            for _, r in df.iterrows():
                rows.append(
                    f"- **Lead ID:** {r['id']} | "
                    f"**Contact:** {r['contact_name']} | "
                    f"**Company:** {r['company_name']} | "
                    f"**Status:** {r['status']} | "
                    f"**Owner:** {r['owner']}"
                )

            return "👤 **Lead Search Results:**\n\n" + "\n".join(rows)
    
    return "Please specify what to show — last deal, lowest deal, highest deal, deal ID, lead ID, or type 'activities' / 'tasks' after viewing a lead."


def run_manager_agent(user_message: str) -> dict:
    msg_type = classify_message(user_message)
    if msg_type in NON_CRM_RESPONSES:
        return {
            "agent": "Manager Agent",
            "action": "instant response — no API call",
            "response": NON_CRM_RESPONSES[msg_type],
            "sources": [],
        }

    selected_agent = detect_agent(user_message)

    if needs_rag(selected_agent, user_message):
        rag_context = run_rag_for_agent(selected_agent, user_message)
        sources = extract_sources(rag_context)
    else:
        rag_context = "Not needed for this query."
        sources = []

    crm_context = get_crm_context()
    memory_context = get_memory_context()

    prompt = f"""
You are SalesNova, a professional AI-powered CRM assistant built for sales teams.

Your role is to help with lead management, deal tracking, follow-ups, pipeline reporting, and sales strategy — nothing else.

If the user sends a greeting or casual message (e.g. "hi", "how are you"), respond professionally in one sentence and immediately redirect to CRM tasks.

User request:
{user_message}

Selected specialist agent:
{selected_agent}

Conversation memory (last 3 turns):
{memory_context}

Live CRM database:
{crm_context}

Sales knowledge base (RAG):
{rag_context}

Response rules:
- Always respond as a professional CRM assistant, not a general chatbot.
- Keep responses structured: use bullet points or short paragraphs.
- For CRM questions: reference the live database numbers above — pull the actual figures from "Live CRM database" each time, never reuse a number from a previous turn or from an example below.
- For sales strategy questions: use the RAG knowledge base above.
- Never invent leads, deals, or policies that are not in the context.
- If an email or follow-up template is available in RAG, use it directly — do not ask for more info.
- If something critical is missing (like a client name for a specific email), ask for only that one thing.
- If the message is short, ambiguous, or unclear (e.g. "no", "ok", "what?") and doesn't map to any CRM action, ask a brief clarifying question instead of defaulting to a greeting or summary.
- End every response with a clear next action or question to move the sales process forward.

Examples of professional response STYLE (the bracketed parts are placeholders — always substitute the real numbers from the Live CRM database section, never these literal values):
- Greeting → "Welcome to SalesNova. You have [actual lead count] active leads and a pipeline value of [actual pipeline value]. How can I help you today — leads, deals, reports, or follow-ups?"
- Lead question → "Based on your CRM data, here are the relevant leads: [details]. Recommended next action: schedule a follow-up call within 48 hours."
- Report request → "Here is your pipeline summary: [actual numbers from context]. Do you want a breakdown by owner or source?"
- Ambiguous message → "I'm not sure what you'd like to do — could you clarify? For example: check a lead, update a deal, or view a report."
"""

    llm_response = get_llm().invoke(prompt).content

    return {
        "agent": selected_agent,
        "action": "Manager Agent routed request and generated response using LLM",
        "response": llm_response,
        "sources": sources,
    }


if "messages" not in st.session_state:
    st.session_state.messages = []

if "active_agent" not in st.session_state:
    st.session_state.active_agent = "Manager Agent"


with st.sidebar:
    st.header("🧠 Agent Manager")

    agents = [
        "Manager Agent",
        "CRM Agent",
        "Lead Qualification Agent",
        "Deal Management Agent",
        "Follow-up Agent",
        "Reporting Agent",
    ]

    for agent in agents:
        if agent == st.session_state.active_agent:
            st.success(f"🟢 {agent} ⚡ Active")
        else:
            st.info(f"⚪ {agent}")

    st.divider()

    if st.button("🔄 Refresh Data"):
        st.rerun()


st.markdown("### 📊 Database Overview")

overview_data = {
    "Metric": [
        "Total Leads",
        "Total Deals",
        "Pending Approvals",
        "Pipeline Value",
    ],
    "Value": [
        get_count("leads"),
        get_count("deals"),
        get_pending_approvals(),
        f"{get_pipeline_value():,.0f}",
    ],
}

overview_df = pd.DataFrame(overview_data)
overview_df["Value"] = overview_df["Value"].astype(str)

st.dataframe(overview_df, use_container_width=True, hide_index=True)

col1, col2, col3, col4 = st.columns(4)
col1.metric("Leads", get_count("leads"))
col2.metric("Deals", get_count("deals"))
col3.metric("Pending Approvals", get_pending_approvals())
col4.metric("Pipeline Value", f"{get_pipeline_value():,.0f}")

st.divider()


st.markdown("## 💬 Sales Nova Assistant")

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

user_input = st.chat_input("Ask Sales Nova about leads, deals, approvals, follow-ups, or reports...")

if user_input:
    st.session_state.messages.append({"role": "user", "content": user_input})

    with st.chat_message("user"):
        st.markdown(user_input)

    msg_type = classify_message(user_input)

    with st.chat_message("assistant"):
        with st.spinner("Processing..."):

            if msg_type == "direct_db":
                response = handle_direct_db(user_input)

            elif msg_type == "delete":
                # Ask for confirmation before deleting
                msg = user_input.lower()
                if "last" in msg and "deal" in msg:
                    df = read_query("SELECT id, value, stage FROM deals ORDER BY id DESC LIMIT 1")
                    if not df.empty:
                        r = df.iloc[0]
                        st.session_state["pending_action"] = {"type": "delete_deal", "deal_id": int(r["id"])}
                        response = f"⚠️ You are about to delete **Deal ID {r['id']}** (Value: {r['value']:,.0f}, Stage: {r['stage']}). Type **confirm** to proceed or **cancel** to stop."
                    else:
                        response = "No deals found to delete."
                else:
                    response = handle_delete(user_input)

            elif msg_type == "cancel":
                if st.session_state.get("pending_write"):
                    st.session_state["pending_write"] = None
                    response = "🚫 CRM update cancelled. Nothing was written to the database."
                elif st.session_state.get("pending_action"):
                    st.session_state["pending_action"] = None
                    response = "🚫 Action cancelled. Nothing was changed."
                else:
                    response = "There is nothing pending to cancel."

            elif msg_type == "confirm":
                from app.agents.graph import commit_agent

                pending_write = st.session_state.get("pending_write")

                if pending_write:
                    agent_result = commit_agent(pending_write)
                    st.session_state["pending_write"] = None
                    response = format_agent_result(agent_result)

                else:
                    response = handle_confirm(user_input)

            elif msg_type == "write":
                if st.session_state.get("pending_write"):
                    response = (
                        "⚠️ There is already a pending CRM update.\n\n"
                        "Please type **confirm** to save it, or **cancel** to stop before sending a new write request."
                    )
                else:
                    from app.agents.graph import prepare_agent, describe_pending_action

                    prepared_state = prepare_agent(user_input)
                    validation = prepared_state.get("validation")
                    result = prepared_state.get("result") or {}

                    if validation and not validation["valid"]:
                        errors = "\n".join(f"- {e}" for e in validation["errors"])
                        response = f"⚠️ **Validation failed:**\n\n{errors}"
                    elif result.get("status") == "clarification_needed":
                        response = f"🤔 **Clarification needed.**\n\n{result.get('message', '')}"
                    else:
                        st.session_state["pending_write"] = prepared_state
                        preview = describe_pending_action(prepared_state)
                        response = (
                            f"📝 **I'm about to:**\n\n{preview}\n\n"
                            "Type **confirm** to save it, or **cancel** to stop."
                        )

            elif msg_type in ("greeting", "smalltalk", "offtopic"):
                response = NON_CRM_RESPONSES[msg_type]

            else:
                # For "show deal ID X" — check DB directly first
                import re
                deal_id_match = re.search(r'deal\s+id\s+(\d+)', user_input.lower())
                if deal_id_match:
                    deal_id = int(deal_id_match.group(1))
                    df = read_query("""
                        SELECT deals.id, deals.value, deals.stage, deals.expected_close_date,
                               companies.name AS company_name
                        FROM deals
                        JOIN leads ON deals.lead_id = leads.id
                        JOIN companies ON leads.company_id = companies.id
                        WHERE deals.id = :id
                    """, {"id": deal_id})
                    if df.empty:
                        response = f"❌ **Deal ID {deal_id} not found.** It may have been deleted or does not exist."
                    else:
                        r = df.iloc[0]
                        response = (
                            f"📋 **Deal ID {deal_id} Details:**\n\n"
                            f"- **Company:** {r['company_name']}\n"
                            f"- **Value:** ${r['value']:,.0f}\n"
                            f"- **Stage:** {r['stage']}\n"
                            f"- **Close Date:** {r['expected_close_date']}\n\n"
                            f"Would you like to update this deal or log an activity?"
                        )
                else:
                    result = run_manager_agent(user_input)
                    response = result["response"]

        st.markdown(response)

    st.session_state.messages.append({"role": "assistant", "content": response})
    st.rerun()


st.divider()

st.markdown("## 📊 Live Pipeline Overview")

deals_df = read_query("""
    SELECT deals.id, deals.value, deals.stage, deals.probability, deals.expected_close_date,
           companies.name AS company_name
    FROM deals
    JOIN leads ON deals.lead_id = leads.id
    JOIN companies ON leads.company_id = companies.id
    ORDER BY deals.id DESC
    LIMIT 100
""")

if deals_df.empty:
    st.info("No deals found.")
else:
    if "stage" in deals_df.columns:
        stage_counts = deals_df["stage"].value_counts().reset_index()
        stage_counts.columns = ["stage", "count"]
        st.bar_chart(stage_counts.set_index("stage"))
    else:
        st.warning("No stage column found in deals table.")

    st.dataframe(deals_df, use_container_width=True)


tab_approvals, tab_history = st.tabs(["✅ Approvals", "👤 Lead History"])


with tab_approvals:
    st.subheader("✅ Approval Screen")

    approvals_df = read_query("""
        SELECT *
        FROM approvals
        ORDER BY created_at DESC
        LIMIT 100
    """)

    if approvals_df.empty:
        st.info("No approval requests found.")
    else:
        st.dataframe(approvals_df, use_container_width=True)

        approval_id = st.number_input("Approval ID", min_value=1, step=1)

        col_a, col_b = st.columns(2)

        with col_a:
            if st.button("✅ Approve"):
                execute_query(
                    """
                    UPDATE approvals
                    SET status = 'approved'
                    WHERE id = :approval_id
                    """,
                    {"approval_id": approval_id},
                )
                st.success("Request approved.")
                st.rerun()

        with col_b:
            if st.button("❌ Reject"):
                execute_query(
                    """
                    UPDATE approvals
                    SET status = 'rejected'
                    WHERE id = :approval_id
                    """,
                    {"approval_id": approval_id},
                )
                st.warning("Request rejected.")
                st.rerun()


with tab_history:
    st.subheader("👤 Lead History")

    leads_df = read_query("""
        SELECT leads.id, contacts.name, companies.name AS company, leads.status, leads.owner
        FROM leads
        JOIN contacts  ON leads.contact_id  = contacts.id
        JOIN companies ON leads.company_id = companies.id
        ORDER BY leads.id DESC
        LIMIT 200
    """)

    if leads_df.empty:
        st.info("No leads found.")
    else:
        lead_options = {
            f"{row['name']} - {row['company']}": row["id"]
            for _, row in leads_df.iterrows()
        }

        selected_label = st.selectbox("Select Lead", list(lead_options.keys()))
        selected_lead_id = lead_options[selected_label]

        st.markdown("### Lead Details")
        st.dataframe(
            leads_df[leads_df["id"] == selected_lead_id],
            use_container_width=True,
        )

        st.markdown("### Activity History")
        history_df = read_query(
            """
            SELECT *
            FROM activities
            WHERE lead_id = :lead_id
            ORDER BY created_at DESC
            """,
            {"lead_id": selected_lead_id},
        )

        if history_df.empty:
            st.info("No activity history found for this lead.")
        else:
            st.dataframe(history_df, use_container_width=True)

        st.markdown("### Related Deals")
        related_deals_df = read_query(
            """
            SELECT *
            FROM deals
            WHERE lead_id = :lead_id
            ORDER BY created_at DESC
            """,
            {"lead_id": selected_lead_id},
        )

        if related_deals_df.empty:
            st.info("No related deals found.")
        else:
            st.dataframe(related_deals_df, use_container_width=True)