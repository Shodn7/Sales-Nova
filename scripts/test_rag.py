from pathlib import Path

from app.tools.rag_tools import (
    build_vectorstore,
    search_sales_knowledge,
    search_lead_qualification_knowledge,
    search_deal_management_knowledge,
    search_followup_knowledge,
    search_reporting_knowledge,
)


def test_files_exist():
    knowledge_dir = Path("data/knowledge_base")
    files = list(knowledge_dir.glob("*.txt"))

    print(f"Found {len(files)} knowledge files:\n")

    for file in files:
        text = file.read_text(encoding="utf-8")
        print(f"- {file.name}: {len(text)} characters")

    print("\n" + "=" * 60 + "\n")


def test_faiss_index():
    vectorstore = build_vectorstore()

    print("FAISS index built successfully.")
    print(f"Documents indexed: {vectorstore.index.ntotal}")

    print("\n" + "=" * 60 + "\n")


def test_query(tool, query: str):
    print(f"Query: {query}\n")

    result = tool.invoke({"query": query})

    print(result[:1500])
    print("\n" + "=" * 60 + "\n")


if __name__ == "__main__":
    test_files_exist()
    test_faiss_index()

    test_query(
        search_sales_knowledge,
        "What is the sales process?"
    )

    test_query(
        search_lead_qualification_knowledge,
        "What are the lead qualification criteria?"
    )

    test_query(
        search_deal_management_knowledge,
        "What are the discount approval rules?"
    )

    test_query(
        search_followup_knowledge,
        "Write a follow-up email after sending a proposal."
    )

    test_query(
        search_reporting_knowledge,
        "What CRM fields are used for reporting?"
    )