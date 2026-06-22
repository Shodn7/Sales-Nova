from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv
from langchain_core.tools import tool
from langchain_openai import OpenAIEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_text_splitters import RecursiveCharacterTextSplitter

load_dotenv()

KNOWLEDGE_DIR = Path(__file__).parent.parent.parent / "data" / "knowledge_base"
EMBEDDING_MODEL = "text-embedding-3-small"

_embeddings = OpenAIEmbeddings(model=EMBEDDING_MODEL)
_vectorstore: FAISS | None = None


def _build_vectorstore() -> FAISS:
    """Load all .txt knowledge files and build an in-memory FAISS index."""
    splitter = RecursiveCharacterTextSplitter(chunk_size=800, chunk_overlap=80)
    docs = []
    for path in sorted(KNOWLEDGE_DIR.glob("*.txt")):
        text = path.read_text(encoding="utf-8", errors="ignore")
        chunks = splitter.create_documents(
            [text], metadatas=[{"source": path.name}]
        )
        docs.extend(chunks)
    if not docs:
        raise RuntimeError(f"No knowledge base files found in {KNOWLEDGE_DIR}")
    return FAISS.from_documents(docs, _embeddings)


def _get_vectorstore() -> FAISS:
    global _vectorstore
    if _vectorstore is None:
        _vectorstore = _build_vectorstore()
    return _vectorstore


def search_knowledge(query: str, k: int = 4) -> str:
    vs = _get_vectorstore()
    results = vs.similarity_search(query, k=k)
    if not results:
        return "No relevant knowledge found."
    parts = []
    for i, doc in enumerate(results, 1):
        source = doc.metadata.get("source", "unknown")
        parts.append(f"Result {i}\nSource: {source}\nContent:\n{doc.page_content}")
    return "\n\n---\n\n".join(parts)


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
