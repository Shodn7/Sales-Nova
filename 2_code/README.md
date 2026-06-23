# SalesNova — AI-Powered CRM Assistant

## Project Summary
SalesNova is an AI-powered CRM that lets a sales team manage their pipeline by **talking to
it** in plain language. A conversational agent searches leads, creates and updates deals,
logs activities, drafts follow-up emails, and answers analytical questions — backed by a
multi-agent pipeline, retrieval-augmented generation (RAG) over the company's own
documents, and a safe text-to-SQL layer. It also ships a full visual workspace: live
Dashboard, Sales Pipeline (Kanban), Leads & Contacts, AI-driven Analytics & Reports, and
Team Performance.

## Folder Structure
```
2_code/
├── 01_data/        Datasets — knowledge_base/ (RAG docs), salesnova.db (SQLite), generate_data.py
├── 02_src/         Application code — streamlit_app.py, app/ (agents, tools, db, api), .streamlit/
├── 03_assets/      Screenshots and visuals
├── requirements.txt
└── README.md
```

## Requirements
- **Python 3.11+**
- An **OpenAI API key** (chat, embeddings, voice transcription)
- A **database**: either a Neon PostgreSQL URL (full features) **or** the bundled SQLite
  file in `01_data/` (offline mode)
- Python packages listed in `requirements.txt` (Streamlit, LangChain/LangGraph,
  langchain-openai, openai, SQLAlchemy, psycopg2-binary, pgvector, faiss-cpu, pandas, …)

## Installation
```bash
# from the 2_code/ folder
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Run the Project
```bash
cd 02_src
cp .env.example .env               # then fill in your keys (see below)
streamlit run streamlit_app.py
```
The app opens at http://localhost:8501.

> **Optional FastAPI backend** (approval/chat endpoints):
> `cd 02_src && uvicorn app.main:app --reload`

## API Keys & Environment Variables
Create `02_src/.env` from `02_src/.env.example`:

| Variable | Required | Purpose |
|---|---|---|
| `OPENAI_API_KEY` | ✅ | LLM (GPT-4o-mini), embeddings, voice transcription |
| `DATABASE_URL` | ✅ | `postgresql://…neon.tech/…?sslmode=require` **or** `sqlite:///../01_data/salesnova.db` |
| `KNOWLEDGE_DIR` | optional | Override path to `knowledge_base/` (auto-detected otherwise) |
| `EMAIL_SEND_ENABLED` | optional | `false` (default) = draft only; `true` = send via SMTP |
| `SMTP_HOST` / `SMTP_PORT` / `SMTP_USER` / `SMTP_APP_PASSWORD` / `DEMO_RECIPIENT` | optional | Real email sending (Gmail app password) |

**Quick offline run (no Postgres):** set `DATABASE_URL=sqlite:///../01_data/salesnova.db`.
RAG automatically falls back to an in-memory FAISS index built from `01_data/knowledge_base/`.

## Known Issues
- **Cold start latency:** on Neon's serverless tier the first Analytics load takes a few
  seconds while the database wakes and caches warm; subsequent navigation is near-instant.
- **Predictions are heuristic:** closing probability and trend signals are derived from the
  historical win rate and team benchmarks, not a trained ML model. (The seed data's
  `probability` column is unreliable and all deal close dates are future-dated, so there is
  no real historical time series yet.)
- **Conversation intelligence is keyword-based**, not full NLP sentiment analysis.
- **SQLite offline mode runs, with reduced analytics fidelity:** a few advanced analytics
  queries (churn signals, conversation keyword mining) are written for PostgreSQL and show
  limited/zero data on SQLite — the app handles this gracefully (no errors). Use Neon for
  the full Analytics experience.
- **Email sending is off by default** (`EMAIL_SEND_ENABLED=false`); enabling it requires a
  Gmail app password. Voice input requires a browser microphone and a valid OpenAI key.
- **Integrations page is a UI mock** — Gmail/Slack/Stripe connectors are not live yet.
- **No authentication / multi-tenancy** yet; intended for a single team/demo context.

## Team
Group XX — Ruba Almuziraee · Shahad Alghamdi · Amira Alshahrani
