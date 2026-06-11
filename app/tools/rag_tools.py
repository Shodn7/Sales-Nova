from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document
from langchain_core.tools import tool
from langchain_openai import OpenAIEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter


load_dotenv()

PROJECT_ROOT = Path(__file__).resolve().parents[2]
KNOWLEDGE_DIR = PROJECT_ROOT / "data" / "knowledge_base"


def load_knowledge_files() -> list[Document]:
    documents: list[Document] = []

    for file_path in KNOWLEDGE_DIR.glob("*.txt"):
        text = file_path.read_text(encoding="utf-8")

        documents.append(
            Document(
                page_content=text,
                metadata={
                    "source": file_path.name,
                    "path": str(file_path),
                },
            )
        )

    if not documents:
        raise FileNotFoundError(
            f"No .txt files found in knowledge base folder: {KNOWLEDGE_DIR}"
        )

    return documents


@lru_cache(maxsize=1)
def build_vectorstore() -> FAISS:
    documents = load_knowledge_files()

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=800,
        chunk_overlap=120,
    )

    chunks = splitter.split_documents(documents)

    embeddings = OpenAIEmbeddings(
        model="text-embedding-3-small"
    )

    vectorstore = FAISS.from_documents(
        documents=chunks,
        embedding=embeddings,
    )

    return vectorstore


def search_knowledge(query: str, k: int = 4) -> str:
    vectorstore = build_vectorstore()

    results = vectorstore.similarity_search(query, k=k)

    if not results:
        return "No relevant knowledge found."

    formatted_results: list[str] = []

    for index, doc in enumerate(results, start=1):
        source = doc.metadata.get("source", "unknown_source")

        formatted_results.append(
            f"Result {index}\n"
            f"Source: {source}\n"
            f"Content:\n{doc.page_content}"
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