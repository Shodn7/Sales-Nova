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
    deals_df = read_query("SELECT * FROM deals")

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

    if any(word in text_input for word in ["email", "follow up", "follow-up", "message"]):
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

def classify_message(user_message: str) -> str:
    msg = user_message.lower().strip()
    greetings = ["hi", "hello", "hey", "good morning", "good evening", "good afternoon", "salam", "مرحبا"]
    smalltalk = ["how are you", "what's up", "how do you do", "who are you", "what can you do"]
    crm_keywords = ["lead", "deal", "contact", "company", "pipeline", "report", "stage", "email",
                    "follow", "budget", "proposal", "qualify", "value", "task", "activity", "dashboard"]

    if any(msg == g or msg.startswith(g) for g in greetings):
        return "greeting"
    if any(s in msg for s in smalltalk):
        return "smalltalk"
    if not any(k in msg for k in crm_keywords):
        return "offtopic"
    return "crm"


def needs_rag(agent_name: str, user_message: str) -> bool:
    msg = user_message.lower()
    # Skip RAG for pure database lookups — save API calls
    db_only = ["lowest", "highest", "total", "count", "how many", "show me", "list", "find", "search"]
    if any(w in msg for w in db_only) and agent_name in ("CRM Agent", "Reporting Agent"):
        return False
    return True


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
- For CRM questions: reference the live database numbers above.
- For sales strategy questions: use the RAG knowledge base above.
- Never invent leads, deals, or policies that are not in the context.
- If something is missing, tell the user exactly what information you need.
- End every response with a clear next action or question to move the sales process forward.

Examples of professional responses:
- Greeting → "Welcome to SalesNova. You have 100,018 active leads and a pipeline value of 25.5B. How can I help you today — leads, deals, reports, or follow-ups?"
- Lead question → "Based on your CRM data, here are the relevant leads: [details]. Recommended next action: schedule a follow-up call within 48 hours."
- Report request → "Here is your pipeline summary: [numbers]. Conversion rate is 16.7%. Top stage by volume: Lost (16,792 leads). Do you want a breakdown by owner or source?"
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

    with st.spinner("Manager Agent is routing and generating response..."):
        result = run_manager_agent(user_input)

    st.session_state.active_agent = result["agent"]

    response = result["response"]

    st.session_state.messages.append({"role": "assistant", "content": response})

    with st.chat_message("assistant"):
        st.markdown(response)

        with st.expander("📚 RAG Sources Used"):
            if result["sources"]:
                for source in result["sources"]:
                    st.write(f"✅ {source}")
            else:
                st.write("No RAG sources used.")

    st.rerun()


st.divider()

st.markdown("## 📊 Live Pipeline Overview")

deals_df = read_query("""
    SELECT *
    FROM deals
    ORDER BY created_at DESC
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
        SELECT id, name, company, email, status
        FROM leads
        ORDER BY created_at DESC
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