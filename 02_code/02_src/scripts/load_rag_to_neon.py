"""
Loads .txt files from data/knowledge_base into the Neon `rag_documents` table,
generating OpenAI embeddings for each chunk.

Run with: python scripts/load_rag_to_neon.py
"""

from pathlib import Path

from dotenv import load_dotenv
from langchain_text_splitters import RecursiveCharacterTextSplitter
from openai import OpenAI
from sqlalchemy import text

from app.db.database import SessionLocal

load_dotenv()

PROJECT_ROOT = Path(__file__).resolve().parents[1]
KNOWLEDGE_DIR = PROJECT_ROOT / "data" / "knowledge_base"
EMBEDDING_MODEL = "text-embedding-3-small"

client = OpenAI()


def embed(text_chunk: str) -> list[float]:
    response = client.embeddings.create(model=EMBEDDING_MODEL, input=text_chunk)
    return response.data[0].embedding


def main():
    files = sorted(KNOWLEDGE_DIR.glob("*.txt"))
    if not files:
        raise FileNotFoundError(f"No .txt files found in {KNOWLEDGE_DIR}")

    splitter = RecursiveCharacterTextSplitter(chunk_size=800, chunk_overlap=120)

    db = SessionLocal()
    db.execute(text("DELETE FROM rag_documents"))  # clear previous load before re-inserting

    total_chunks = 0
    for file_path in files:
        content = file_path.read_text(encoding="utf-8")
        chunks = splitter.split_text(content)

        for chunk in chunks:
            vector = embed(chunk)
            db.execute(
                text(
                    "INSERT INTO rag_documents (source, content, embedding) "
                    "VALUES (:source, :content, :embedding)"
                ),
                {"source": file_path.name, "content": chunk, "embedding": str(vector)},
            )
            total_chunks += 1

        print(f"Loaded {file_path.name}: {len(chunks)} chunks")

    db.commit()
    db.close()
    print(f"\nDone. {total_chunks} chunks inserted into rag_documents.")


if __name__ == "__main__":
    main()
