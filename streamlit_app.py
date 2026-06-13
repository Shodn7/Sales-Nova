from __future__ import annotations

import os
import pandas as pd
import streamlit as st

from dotenv import load_dotenv
from sqlalchemy import create_engine, text


load_dotenv()
DATABASE_URL = os.getenv("DATABASE_URL")


st.set_page_config(
    page_title="Sales Nova CRM",
    page_icon="📈",
    layout="wide",
)

st.markdown(
    """
    <style>
    .agent-card {
        padding: 14px;
        border-radius: 12px;
        background-color: #eef4ff;
        margin-bottom: 10px;
        font-weight: 600;
    }
    .active-agent {
        padding: 14px;
        border-radius: 12px;
        background-color: #d8f5df;
        margin-bottom: 10px;
        font-weight: 700;
        border: 1px solid #55b96b;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("📈 Sales Nova CRM")
st.caption("Manager Agent + PostgreSQL CRM + RAG + Memory")


@st.cache_resource
def get_engine():
    if not DATABASE_URL:
        st.error("DATABASE_URL is missing in .env")
        st.stop()
    return create_engine(DATABASE_URL)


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


def run_manager_agent(user_message: str) -> dict:
    selected_agent = detect_agent(user_message)

    sources = []
    if selected_agent == "Lead Qualification Agent":
        sources = ["03_lead_qualification_criteria.txt", "01_sales_playbook.txt"]
    elif selected_agent == "Deal Management Agent":
        sources = ["04_deal_stage_definitions.txt", "05_pricing_policy.txt"]
    elif selected_agent == "Follow-up Agent":
        sources = ["07_email_templates.txt", "08_proposal_templates.txt"]
    elif selected_agent == "Reporting Agent":
        sources = ["09_crm_data_dictionary.txt", "10_historical_sales_notes.txt"]

    return {
        "agent": selected_agent,
        "action": "Routed by Manager Agent",
        "response": (
            f"The Manager Agent analyzed your request and routed it to the "
            f"**{selected_agent}**. In the final integration, this step will call "
            f"the correct SQL tools, RAG tools, and memory."
        ),
        "sources": sources,
    }


if "active_agent" not in st.session_state:
    st.session_state.active_agent = "Manager Agent"

if "messages" not in st.session_state:
    st.session_state.messages = []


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
            st.markdown(
                f"<div class='active-agent'>🟢 {agent} ⚡ Active</div>",
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                f"<div class='agent-card'>⚪ {agent}</div>",
                unsafe_allow_html=True,
            )

    st.divider()

    if st.button("🔄 Refresh Data"):
        st.rerun()


st.markdown("### CRM Overview")

metric1, metric2, metric3, metric4 = st.columns(4)

metric1.metric("Leads", get_count("leads"))
metric2.metric("Deals", get_count("deals"))
metric3.metric("Pending Approvals", get_pending_approvals())
metric4.metric("Pipeline Value", f"{get_pipeline_value():,.0f}")

st.divider()


tab_chat, tab_approvals, tab_history, tab_pipeline = st.tabs(
    [
        "💬 Chat Interface",
        "✅ Approval Screen",
        "👤 Lead History",
        "📊 Pipeline Dashboard",
    ]
)


with tab_chat:
    st.subheader("💬 UI-01 - Streamlit Chat Interface")

    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    user_input = st.chat_input("Ask Sales Nova to manage leads, deals, follow-ups, or reports...")

    if user_input:
        st.session_state.messages.append({"role": "user", "content": user_input})

        with st.chat_message("user"):
            st.markdown(user_input)

        with st.spinner("Manager Agent is routing the request..."):
            result = run_manager_agent(user_input)

        st.session_state.active_agent = result["agent"]

        response = f"""
### 🧠 Agent Routing

`Manager Agent`  
⬇️  
`{result["agent"]}`

**Action:** {result["action"]}

{result["response"]}
"""

        st.session_state.messages.append({"role": "assistant", "content": response})

        with st.chat_message("assistant"):
            st.markdown(response)

            with st.expander("📚 RAG Sources Used"):
                sources = result.get("sources", [])
                if sources:
                    for source in sources:
                        st.write(f"✅ {source}")
                else:
                    st.write("No RAG sources used for this request.")

        st.rerun()


with tab_approvals:
    st.subheader("✅ UI-02 - Approval Screen")
    st.caption("Review CRM actions before they are executed.")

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

        col1, col2 = st.columns(2)

        with col1:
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

        with col2:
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
    st.subheader("👤 UI-03 - Lead History Screen")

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


with tab_pipeline:
    st.subheader("📊 UI-04 - Pipeline Dashboard Screen")

    deals_df = read_query("""
        SELECT *
        FROM deals
        ORDER BY created_at DESC
    """)

    if deals_df.empty:
        st.info("No deals found.")
    else:
        total_deals = len(deals_df)

        value_column = None
        for col in ["value", "amount", "deal_value", "estimated_value"]:
            if col in deals_df.columns:
                value_column = col
                break

        total_value = deals_df[value_column].fillna(0).sum() if value_column else 0
        active_stages = deals_df["stage"].nunique() if "stage" in deals_df.columns else 0

        c1, c2, c3 = st.columns(3)
        c1.metric("Total Deals", total_deals)
        c2.metric("Pipeline Value", f"{total_value:,.0f}")
        c3.metric("Active Stages", active_stages)

        st.markdown("### Deals by Stage")

        if "stage" in deals_df.columns:
            stage_counts = deals_df["stage"].value_counts().reset_index()
            stage_counts.columns = ["stage", "count"]
            st.bar_chart(stage_counts.set_index("stage"))
        else:
            st.warning("No stage column found in deals table.")

        st.markdown("### Pipeline Table")
        st.dataframe(deals_df, use_container_width=True)