# Datasets

SalesNova uses two kinds of data.

## 1. CRM transactional data
- **`salesnova.db`** — a SQLite snapshot of the CRM (companies, contacts, leads, deals,
  tasks, activities). ~100K leads, ~100K deals, ~60K tasks. Use this for an offline run
  by setting `DATABASE_URL=sqlite:///../01_data/salesnova.db`.
- In production the same schema runs on **Neon PostgreSQL** (with the `pgvector`
  extension for retrieval). Point `DATABASE_URL` at your Neon connection string.
- **`generate_data.py`** — the script used to synthesize the CRM dataset.

## 2. RAG knowledge base
- **`knowledge_base/`** — 10 plain-text company documents that ground the AI assistant's
  answers (sales playbook, qualification criteria, deal stages, pricing policy, product
  catalog, email & proposal templates, CRM data dictionary, historical notes).
- On PostgreSQL these are embedded and stored in a `rag_documents` table queried with
  pgvector. On SQLite, the app builds an in-memory **FAISS** index from these files at
  runtime (automatic fallback).
