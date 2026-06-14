from pathlib import Path
from app.tools.rag_tools import (
    build_vectorstore,
    search_lead_qualification_knowledge,
    search_deal_management_knowledge,
    search_followup_knowledge,
    search_sales_knowledge,
)


def test_files_exist():
    knowledge_dir = Path("data/knowledge_base")
    files = list(knowledge_dir.glob("*.txt"))
    assert len(files) > 0, "No knowledge base files found"
    print(f"\n[PASS] Found {len(files)} knowledge base files")


def test_faiss_index():
    vectorstore = build_vectorstore()
    total = vectorstore.index.ntotal
    assert total > 0, "FAISS index is empty"
    print(f"[PASS] FAISS index built — {total} documents indexed")


def test_qualified_lead_query():
    result = search_lead_qualification_knowledge.invoke({"query": "What makes a lead qualified?"})
    assert result and len(result) > 50, "No result returned for qualified lead query"
    print("[PASS] Qualified lead query returned results")
    print(f"       Preview: {result[:200]}\n")


def test_pricing_query():
    result = search_sales_knowledge.invoke({"query": "What is the pricing policy?"})
    assert result and len(result) > 50, "No result returned for pricing query"
    print("[PASS] Pricing query returned results")
    print(f"       Preview: {result[:200]}\n")


def test_proposal_email_query():
    result = search_followup_knowledge.invoke({"query": "Write a proposal email for a client"})
    assert result and len(result) > 50, "No result returned for proposal email query"
    print("[PASS] Proposal email query returned results")
    print(f"       Preview: {result[:200]}\n")


def test_stage_definition_query():
    result = search_deal_management_knowledge.invoke({"query": "What are the deal stage definitions?"})
    assert result and len(result) > 50, "No result returned for stage definition query"
    print("[PASS] Stage definition query returned results")
    print(f"       Preview: {result[:200]}\n")


if __name__ == "__main__":
    print("=" * 60)
    print("RAG-06: RAG Evaluation & Testing")
    print("=" * 60)

    test_files_exist()
    test_faiss_index()
    test_qualified_lead_query()
    test_pricing_query()
    test_proposal_email_query()
    test_stage_definition_query()

    print("=" * 60)
    print("All RAG tests passed.")
    print("=" * 60)
