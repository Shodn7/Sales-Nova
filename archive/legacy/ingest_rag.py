from app.tools.rag_tools import ingest_knowledge_base

if _name_ == "_main_":
    result = ingest_knowledge_base()
    print(result)