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


def test_qualified_lead_relevance():
    """Result must reference qualification criteria, not unrelated docs."""
    result = search_lead_qualification_knowledge.invoke({"query": "What makes a lead qualified?"})
    assert result and len(result) > 50, "No result returned"
    result_lower = result.lower()
    relevant_terms = ["qualified", "qualification", "criteria", "budget", "interest", "buying signal"]
    matched = [t for t in relevant_terms if t in result_lower]
    assert len(matched) >= 2, (
        f"Result not relevant — only matched {matched} from {relevant_terms}\n"
        f"Result preview: {result[:300]}"
    )
    print(f"[PASS] Qualified lead — relevant terms found: {matched}")


def test_pricing_relevance():
    """Result must contain pricing or discount information."""
    result = search_sales_knowledge.invoke({"query": "What is the pricing policy?"})
    assert result and len(result) > 50, "No result returned"
    result_lower = result.lower()
    relevant_terms = ["price", "pricing", "discount", "cost", "budget", "approval", "estimate"]
    matched = [t for t in relevant_terms if t in result_lower]
    assert len(matched) >= 2, (
        f"Result not relevant — only matched {matched} from {relevant_terms}\n"
        f"Result preview: {result[:300]}"
    )
    print(f"[PASS] Pricing — relevant terms found: {matched}")


def test_proposal_email_relevance():
    """Result must reference email or proposal content."""
    result = search_followup_knowledge.invoke({"query": "Write a proposal email for a client"})
    assert result and len(result) > 50, "No result returned"
    result_lower = result.lower()
    relevant_terms = ["proposal", "email", "subject", "template", "follow", "client", "dear"]
    matched = [t for t in relevant_terms if t in result_lower]
    assert len(matched) >= 2, (
        f"Result not relevant — only matched {matched} from {relevant_terms}\n"
        f"Result preview: {result[:300]}"
    )
    print(f"[PASS] Proposal email — relevant terms found: {matched}")


def test_stage_definition_relevance():
    """Result must describe deal stages."""
    result = search_deal_management_knowledge.invoke({"query": "What are the deal stage definitions?"})
    assert result and len(result) > 50, "No result returned"
    result_lower = result.lower()
    relevant_terms = ["stage", "deal", "qualification", "proposal", "negotiation", "closed", "won", "lost"]
    matched = [t for t in relevant_terms if t in result_lower]
    assert len(matched) >= 2, (
        f"Result not relevant — only matched {matched} from {relevant_terms}\n"
        f"Result preview: {result[:300]}"
    )
    print(f"[PASS] Stage definition — relevant terms found: {matched}")


if __name__ == "__main__":
    print("=" * 60)
    print("TEST-04: RAG Retrieval Relevance Tests")
    print("=" * 60)

    test_files_exist()
    test_faiss_index()
    test_qualified_lead_relevance()
    test_pricing_relevance()
    test_proposal_email_relevance()
    test_stage_definition_relevance()

    print("=" * 60)
    print("All RAG relevance tests passed.")
    print("=" * 60)
