from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv
from langchain_core.tools import tool
from langchain_openai import OpenAIEmbeddings
from sqlalchemy import text

load_dotenv()

EMBEDDING_MODEL = "text-embedding-3-small"
embeddings_model = OpenAIEmbeddings(model=EMBEDDING_MODEL)

def _resolve_knowledge_dir() -> Path:
    """Locate the knowledge_base folder across layouts (repo or submission
    package). Honors the KNOWLEDGE_DIR env var, then falls back to known
    relative locations. Backward compatible with the original repo layout."""
    here = Path(__file__).resolve()
    candidates = []
    env = os.getenv("KNOWLEDGE_DIR")
    if env:
        candidates.append(Path(env))
    candidates += [
        here.parents[2] / "data" / "knowledge_base",      # repo: <root>/data/knowledge_base
        here.parents[3] / "01_data" / "knowledge_base",   # package: 2_code/01_data/knowledge_base
        here.parents[2] / "01_data" / "knowledge_base",
    ]
    for c in candidates:
        if c and c.is_dir():
            return c
    return candidates[-1]


KNOWLEDGE_DIR = _resolve_knowledge_dir()

# -- pgvector (Neon) path --------------------------------------------------

def _search_pgvector(query: str, k: int = 4) -> str | None:
    """Query Neon PostgreSQL rag_documents table using pgvector. Returns None on failure."""
    from app.db.database import SessionLocal
    db_url = os.getenv("DATABASE_URL", "")
    if "sqlite" in db_url:
        return None  # SQLite doesn't support pgvector
    try:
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
        parts = [
            f"Result {i}\nSource: {row.source}\nContent:\n{row.content}"
            for i, row in enumerate(rows, 1)
        ]
        return "\n\n---\n\n".join(parts)
    except Exception:
        return None  # fall through to FAISS

# -- FAISS fallback --------------------------------------------------------

_faiss_store = None

def _get_faiss_store():
    global _faiss_store
    if _faiss_store is None:
        from langchain_community.vectorstores import FAISS
        from langchain_text_splitters import RecursiveCharacterTextSplitter

        splitter = RecursiveCharacterTextSplitter(chunk_size=800, chunk_overlap=80)
        docs = []
        for path in sorted(KNOWLEDGE_DIR.glob("*.txt")):
            content = path.read_text(encoding="utf-8", errors="ignore")
            chunks = splitter.create_documents(
                [content], metadatas=[{"source": path.name}]
            )
            docs.extend(chunks)
        if not docs:
            raise RuntimeError(f"No knowledge base files found in {KNOWLEDGE_DIR}")
        _faiss_store = FAISS.from_documents(docs, embeddings_model)
    return _faiss_store


def _search_faiss(query: str, k: int = 4) -> str:
    vs = _get_faiss_store()
    results = vs.similarity_search(query, k=k)
    if not results:
        return "No relevant knowledge found."
    parts = [
        f"Result {i}\nSource: {doc.metadata.get('source','unknown')}\nContent:\n{doc.page_content}"
        for i, doc in enumerate(results, 1)
    ]
    return "\n\n---\n\n".join(parts)


# -- unified entry point ---------------------------------------------------

def search_knowledge(query: str, k: int = 4) -> str:
    result = _search_pgvector(query, k)
    if result is not None:
        return result
    return _search_faiss(query, k)


# -- LangChain tools -------------------------------------------------------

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
    return search_knowledge(
        f"lead qualification criteria sales playbook lead score {query}", k=4
    )


@tool
def search_deal_management_knowledge(query: str) -> str:
    """
    Search knowledge related to deal stages, pricing policy,
    product or service catalog, pipeline movement, and discount rules.
    """
    return search_knowledge(
        f"deal stage definitions pricing policy product service catalog {query}", k=4
    )


@tool
def search_followup_knowledge(query: str) -> str:
    """
    Search knowledge related to email templates, proposal templates,
    follow-up messages, and customer communication.
    """
    return search_knowledge(
        f"email templates proposal templates follow up customer communication {query}", k=4
    )


@tool
def search_reporting_knowledge(query: str) -> str:
    """
    Search knowledge related to CRM data fields, pipeline reports,
    historical sales notes, and reporting definitions.
    """
    return search_knowledge(
        f"crm data dictionary historical sales notes pipeline report analytics {query}", k=4
    )


rag_tools = [
    search_sales_knowledge,
    search_lead_qualification_knowledge,
    search_deal_management_knowledge,
    search_followup_knowledge,
    search_reporting_knowledge,
]
