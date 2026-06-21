from __future__ import annotations

from dotenv import load_dotenv
from langchain_core.tools import tool
from langchain_openai import OpenAIEmbeddings
from sqlalchemy import text

from app.db.database import SessionLocal

load_dotenv()

EMBEDDING_MODEL = "text-embedding-3-small"
embeddings_model = OpenAIEmbeddings(model=EMBEDDING_MODEL)


def search_knowledge(query: str, k: int = 4) -> str:
    query_vector = embeddings_model.embed_query(query)

    db = SessionLocal()
    try:
        rows = db.execute(
            text(
                "SELECT source, content FROM rag_documents "
                "ORDER BY embedding <=> CAST(:query_vector AS vector) "
                "LIMIT :k"
            ),
            {"query_vector": str(query_vector), "k": k},
        ).fetchall()
    finally:
        db.close()

    if not rows:
        return "No relevant knowledge found."

    formatted_results: list[str] = []

    for index, (source, content) in enumerate(rows, start=1):
        formatted_results.append(
            f"Result {index}\n"
            f"Source: {source}\n"
            f"Content:\n{content}"
        )

    return "\n\n---\n\n".join(formatted_results)


@tool
def search_sales_knowledge(query: str) -> str:
    """
    Search the full Sales Nova knowledge base.
    Use this for general CRM, sales process, leads, deals, pricing,
    products, email templates, proposals, CRM fields, and historical notes.
    """
    return search_knowledge(query, k=5)


@tool
def search_lead_qualification_knowledge(query: str) -> str:
    """
    Search knowledge related to lead qualification, lead scoring,
    sales playbook rules, and deciding whether a lead is qualified.
    """
    enhanced_query = (
        "lead qualification criteria sales playbook lead score "
        f"{query}"
    )
    return search_knowledge(enhanced_query, k=4)


@tool
def search_deal_management_knowledge(query: str) -> str:
    """
    Search knowledge related to deal stages, pricing policy,
    product or service catalog, pipeline movement, and discount rules.
    """
    enhanced_query = (
        "deal stage definitions pricing policy product service catalog "
        f"{query}"
    )
    return search_knowledge(enhanced_query, k=4)


@tool
def search_followup_knowledge(query: str) -> str:
    """
    Search knowledge related to email templates, proposal templates,
    follow-up messages, and customer communication.
    """
    enhanced_query = (
        "email templates proposal templates follow up customer communication "
        f"{query}"
    )
    return search_knowledge(enhanced_query, k=4)


@tool
def search_reporting_knowledge(query: str) -> str:
    """
    Search knowledge related to CRM data fields, pipeline reports,
    historical sales notes, and reporting definitions.
    """
    enhanced_query = (
        "crm data dictionary historical sales notes pipeline report analytics "
        f"{query}"
    )
    return search_knowledge(enhanced_query, k=4)


rag_tools = [
    search_sales_knowledge,
    search_lead_qualification_knowledge,
    search_deal_management_knowledge,
    search_followup_knowledge,
    search_reporting_knowledge,
]
