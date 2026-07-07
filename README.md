<div align="center">

# ✦ SalesNova

### AI-Powered CRM with a Conversational Sales Copilot

*Manage your entire sales pipeline by talking to it — grounded in real data, safe by design.*

<br/>

[![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)](https://streamlit.io/)
[![PostgreSQL](https://img.shields.io/badge/Neon_Postgres-pgvector-336791?style=for-the-badge&logo=postgresql&logoColor=white)](https://neon.tech/)
[![LangGraph](https://img.shields.io/badge/LangChain-LangGraph-1C3C3C?style=for-the-badge&logo=langchain&logoColor=white)](https://langchain-ai.github.io/langgraph/)
[![OpenAI](https://img.shields.io/badge/OpenAI-GPT--4o--mini-412991?style=for-the-badge&logo=openai&logoColor=white)](https://openai.com/)
[![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)

**[🎥 Watch the Demo](https://drive.google.com/file/d/1kkDGCloYOtzZ05tmwfEpfhjb9ZYUjEw9/view?usp=drive_link)** &nbsp;·&nbsp; [Features](#-key-features) &nbsp;·&nbsp; [Architecture](#-architecture) &nbsp;·&nbsp; [Quick Start](#-quick-start) &nbsp;·&nbsp; [Usage](#-usage)

</div>

---

> [!NOTE]
> **The pitch in one line:** Reps spend most of their day on CRM admin, not selling. SalesNova replaces forms and filters with a conversation — search, create, update, forecast, and coach — while an AI analyst watches the pipeline for risk and opportunity.

## 📑 Table of Contents

- [Why SalesNova](#-why-salesnova)
- [Key Features](#-key-features)
- [Architecture](#-architecture)
- [The Agent Pipeline](#-the-agent-pipeline)
- [Safety & Guardrails](#-safety--guardrails)
- [Tech Stack](#-tech-stack)
- [Quick Start](#-quick-start)
- [Usage](#-usage)
- [Data Model](#-data-model)
- [Knowledge Base (RAG)](#-knowledge-base-rag)
- [Performance & Scalability](#-performance--scalability)
- [Security](#-security)
- [Project Structure](#-project-structure)
- [Testing](#-testing)
- [Roadmap](#-roadmap)
- [Contributing](#-contributing)
- [Team](#-team)

---

## 🧭 Why SalesNova

Traditional CRMs make humans do the machine's work — clicking, filtering, copying. A generic chatbot is the opposite problem — fluent, but blind to your data. **SalesNova sits between them:** it talks like an assistant and answers from your real database, and it never changes data without confirmation.

| | Traditional CRM | Generic Chatbot | **SalesNova** |
|---|:---:|:---:|:---:|
| Natural-language control | ❌ | ✅ | ✅ |
| Grounded in **your** live data | ✅ | ❌ | ✅ |
| Confirm-before-write safety | ⚠️ manual | ❌ | ✅ |
| Proactive insights & forecasts | ❌ | ❌ | ✅ |
| Role-based access control | ✅ | ❌ | ✅ |

---

## ✨ Key Features

| | Feature | Description |
|---|---------|-------------|
| 💬 | **Conversational CRM** | Search, create, update, and log records in plain English — with a *confirm-before-write* gate on every change. |
| 📞 | **AI Call Brief** | Before a call: contact info, a computed lead score, talking points, risk flags, and a ready opening line. |
| 📈 | **AI Analytics** | An analyst-style page: insight cards (what / why / action), 30·60·90-day forecasts, smart-funnel bottleneck detection, and a one-click **weekly AI summary**. |
| 🏆 | **Team Leaderboard** | Ranks the best sellers from live data, with AI coaching insights. |
| 🔒 | **Access Control** | Employee-performance data is Manager-only (ID verification) with a full **audit log**. |
| 🎙️ | **Voice & Email** | Voice input via Whisper, AI email drafting from RAG templates, and email-to-lead parsing. |
| 📊 | **Live Dashboard** | Real-time KPIs, revenue trend, and pipeline over **100,000+ leads and deals**. |

<br/>

<!-- 📸 Add real screenshots/GIFs here — drop images in docs/assets/ and update the paths below. -->
<div align="center">

| Dashboard | AI Assistant |
|:---:|:---:|
| <img src="docs/assets/dashboard.png" alt="SalesNova dashboard" width="420"/> | <img src="docs/assets/assistant.png" alt="AI Assistant chat" width="420"/> |
| **Analytics** | **Team Leaderboard** |
| <img src="docs/assets/analytics.png" alt="AI analytics" width="420"/> | <img src="docs/assets/team.png" alt="Team leaderboard" width="420"/> |

</div>

---

## 🏗️ Architecture

```mermaid
flowchart TB
    U([👤 User]) -->|type or speak| UI[Streamlit UI]
    UI --> R{{Message Router<br/>classify_message}}

    R -->|record lookup| DDB[Direct SQL Handlers]
    R -->|create / update| WF[Write Preview → Confirm]
    R -->|open question| MA[🧠 Manager Agent]
    R -->|sensitive report| AC[🔒 Access Control]

    MA --> S1[Lead Qualification]
    MA --> S2[Deal Management]
    MA --> S3[Follow-up]
    MA --> S4[Reporting]
    MA --> RAG[[RAG Retrieval]]
    MA --> T2S[[Safe Text-to-SQL]]

    RAG --> VEC[(pgvector index)]
    DDB --> PG[(Neon PostgreSQL)]
    WF --> PG
    T2S --> PG
    VEC --- PG

    classDef store fill:#1e293b,stroke:#38bdf8,color:#fff;
    class PG,VEC store;
```

The frontend is **Streamlit**; data and the vector index live together in **Neon PostgreSQL with pgvector**. Every request is *classified first*, so record lookups and writes run through deterministic code — the LLM only reasons over results it's explicitly given.

---

## 🤖 The Agent Pipeline

A **LangGraph state machine** models the full create/update flow. Each node does one job and passes a shared state to the next.

```mermaid
flowchart LR
    A([User Input]) --> B[intake<br/><i>detect intent</i>]
    B --> C[extract<br/><i>entities</i>]
    C --> D[search<br/><i>match lead</i>]
    D -->|search · report| H
    D -->|create · update| E[validation]
    E -->|invalid| X([⛔ error]):::stop
    E -->|needs info| Y([💬 clarify]):::stop
    E -->|valid| F[rag<br/><i>retrieve rules</i>]
    F --> G[approval<br/><i>confirm</i>]
    G --> H[commit<br/><i>write to DB</i>]
    H --> Z([✅ Response])

    classDef stop fill:#7f1d1d,stroke:#fca5a5,color:#fff;
```

> [!TIP]
> **Rules first, model second.** Common intents are matched with fast keyword rules; the LLM is only invoked for ambiguous requests. This keeps responses cheap, fast, and predictable.

---

## 🛡️ Safety & Guardrails

Trust is the hardest part of an AI that touches production data. SalesNova enforces it in three layers:

**1. Confirm-before-write** — no action mutates the database until the user approves a preview.

```mermaid
sequenceDiagram
    participant U as User
    participant A as Copilot
    participant DB as Database
    U->>A: "create new lead Amelia from TechSales, budget 25000"
    A->>A: parse intent + build preview
    A-->>U: 📋 Review — Create Lead · type "yes"
    U->>A: yes
    A->>DB: INSERT (validated)
    DB-->>A: created
    A-->>U: ✅ Lead created
```

**2. Read-only Text-to-SQL** — the model may generate a query, but `is_safe_select()` rejects anything that isn't a single `SELECT` (no `INSERT/UPDATE/DELETE`, no statement chaining).

**3. RAG grounding** — knowledge answers are retrieved from your own documents, so the model doesn't invent policies.

> [!IMPORTANT]
> Sensitive **employee-performance** data (rankings, KPIs, coaching) is gated behind Manager-ID verification, and **every request — granted or denied — is written to an audit log.**

---

## 🛠️ Tech Stack

| Layer | Technology |
|-------|------------|
| **Frontend** | Streamlit + custom design system |
| **Backend API** | FastAPI |
| **Database** | Neon PostgreSQL · `pgvector` · SQLAlchemy |
| **AI Orchestration** | LangChain · LangGraph (multi-agent) |
| **Models** | OpenAI GPT-4o-mini · `text-embedding-3-small` · Whisper |
| **Retrieval** | pgvector (production) · FAISS (local fallback) |

---

## 🚀 Quick Start

> [!NOTE]
> **Prerequisites:** Python 3.11+, an OpenAI API key, and a database (Neon Postgres recommended, or the bundled SQLite).

```bash
# 1 · Environment + dependencies
python3 -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# 2 · Configure secrets (see below)
cp .env.example .env     # then fill in your keys

# 3 · Launch
streamlit run streamlit_app.py     # → http://localhost:8501
```

<details>
<summary><b>Environment variables (<code>.env</code>)</b></summary>

```bash
OPENAI_API_KEY=sk-your-key

# Full features (recommended) — Neon PostgreSQL with pgvector
DATABASE_URL=postgresql://USER:PASSWORD@HOST.neon.tech/neondb?sslmode=require

# Offline alternative — RAG automatically falls back to FAISS
# DATABASE_URL=sqlite:///./salesnova.db

# Optional — real email sending (off by default)
EMAIL_SEND_ENABLED=false
# Optional — manager IDs for access control
AUTHORIZED_MANAGER_IDS=MGR-001,MGR-2025,ADMIN-001
```

</details>

<details>
<summary><b>Build a local database from scratch</b></summary>

```bash
python -c "from app.db.database import init_db; init_db()"   # create schema
python generate_data.py                                      # seed sample data
```

</details>

Optional FastAPI backend: `uvicorn app.main:app --reload`

---

## 💬 Usage

Type these straight into the assistant:

| Prompt | Result |
|--------|--------|
| `highest value deal` | Top deal + insights + recommended actions |
| `recent leads` | 5 newest leads with follow-up priority |
| `call lead 100027` | A full **Call Brief** |
| `create task for lead 100002 due tomorrow` → `yes` | Creates a task (with confirmation) |
| `create new lead Amelia Sam from TechSales with budget 25000` → `yes` | Creates a lead |
| `team leaderboard` → `MGR-001` | Blocked, then unlocked after manager verification |

> [!TIP]
> You can also **paste a raw email** — the copilot extracts the contact, company, and budget and drafts a new lead.

---

## 🗃️ Data Model

```mermaid
erDiagram
    COMPANIES ||--o{ CONTACTS : has
    COMPANIES ||--o{ LEADS : owns
    CONTACTS  ||--o{ LEADS : linked
    LEADS     ||--o{ DEALS : generates
    LEADS     ||--o{ ACTIVITIES : logs
    LEADS     ||--o{ TASKS : schedules
    LEADS     ||--o{ STAGE_HISTORY : tracks
```

| Table | Description |
|-------|-------------|
| `companies` | Company records |
| `contacts` | People linked to companies |
| `leads` | Sales-lead lifecycle |
| `deals` | Opportunities with value & stage |
| `activities` | Calls, emails, meetings, notes |
| `tasks` | Follow-up actions |
| `stage_history` | Lead-stage change tracking |

---

## 📚 Knowledge Base (RAG)

Ten curated documents ground the assistant's answers in your company's own playbook:

| File | Content |
|------|---------|
| `01_sales_playbook.txt` | Sales rules, follow-up cadence, objection handling |
| `03_lead_qualification_criteria.txt` | Qualified-lead definition, buying signals |
| `04_deal_stage_definitions.txt` | Stage definitions & transition rules |
| `07_email_templates.txt` | Email templates for every scenario |
| `08_proposal_templates.txt` | Proposal structure & templates |

*(+ pricing policy, product catalog, process docs, data dictionary, and historical notes.)*

---

## ⚡ Performance & Scalability

- **Query caching** (`st.cache_data`) cut page navigation from **~15 s → <100 ms**.
- **Connection pooling** (`pool_pre_ping`, `pool_recycle`) + a background **keep-alive heartbeat** prevent serverless cold starts on Neon.
- Runs against a **100,000+ lead / 100,000+ deal** dataset today.
- Aggregations are consolidated into single scans to minimize round-trips.

---

## 🔒 Security

- Secrets live in `.env` (git-ignored) — never in source.
- **Role-based access control** for sensitive reports (Manager-ID verification).
- **Audit logging** of every protected request (timestamp · user · report · granted/denied).
- **Read-only enforcement** on all AI-generated SQL.
- Confirm-before-write on every mutating action.

---

## 📁 Project Structure

<details>
<summary><b>Expand full tree</b></summary>

```
Sales-Nova/
├── streamlit_app.py             # Main app — UI, chat, routing, handlers
├── app/
│   ├── agents/                  # Multi-agent logic
│   │   ├── intent.py            #   Intent detection
│   │   ├── extract.py           #   Entity extraction
│   │   ├── match.py             #   Lead matching & dedup
│   │   ├── router.py            #   Intent → tool routing
│   │   ├── approval.py          #   Approval workflow
│   │   └── graph.py             #   LangGraph pipeline (manager agent)
│   ├── tools/                   # Actions
│   │   ├── rag_tools.py         #   pgvector + FAISS retrieval
│   │   ├── analytics_tool.py    #   Safe text-to-SQL
│   │   ├── create_lead.py · deal_tools.py · task_tools.py
│   │   ├── activity_tools.py · search_lead.py · lead_history.py
│   │   ├── email_tool.py · email_parser.py · voice_tool.py
│   │   └── manager_report.py · dashboard_metrics.py
│   ├── validation/validate.py   # Required fields & stage transitions
│   ├── memory/                  # Session & conversation memory
│   ├── db/                      # SQLAlchemy engine + models
│   └── api/                     # FastAPI endpoints
├── data/knowledge_base/         # 10 RAG documents
├── tests/                       # Agent, memory, validation, RAG, integration
├── generate_data.py             # Seed script
└── requirements.txt
```

</details>

---

## 🧪 Testing

<details>
<summary><b>Run the test suites</b></summary>

```bash
PYTHONPATH=. python tests/agents/test_agents.py         # agent pipeline
PYTHONPATH=. python tests/mem/test_memory.py            # memory
PYTHONPATH=. python tests/validation/test_validation.py # validation
PYTHONPATH=. python tests/test_rag.py                   # RAG relevance
PYTHONPATH=. python tests/int/test_db_tools.py          # DB ↔ tools integration
```

</details>

---

## 🗺️ Roadmap

- [x] Conversational CRM with confirm-before-write
- [x] RAG grounding + safe text-to-SQL
- [x] AI analytics, forecasts, and team leaderboard
- [x] Role-based access control + audit logging
- [ ] Trained ML models for churn & closing probability
- [ ] Live integrations (Gmail, Slack, Stripe)
- [ ] Full authentication & multi-tenancy
- [ ] Real-time NLP sentiment on interactions

---

## 🤝 Contributing

1. Fork the repository and create a branch: `git checkout -b feature/your-feature`
2. Commit with clear messages and keep changes focused.
3. Ensure the app runs (`streamlit run streamlit_app.py`) and tests pass.
4. Open a Pull Request describing **what** changed and **why**.

---

## 👥 Team

**Ruba Almuziraee** · **Shahad Alghamdi** · **Amira Alshahrani**

<div align="center">

<br/>

*Built with ✦ — an AI-powered CRM with a conversational sales copilot.*

<sub>SalesNova · 2026</sub>

</div>
