# SalesNova

An AI-powered CRM assistant built with FastAPI, LangGraph, RAG, PostgreSQL, and Docker that transforms natural language sales conversations into structured CRM updates, automated follow-ups, and actionable sales insights.

## Dashboard Preview

![SalesNova Dashboard](assets/dashboard.png)
---

## 🎥 Project Demo & Presentation

📊 View the complete SalesNova presentation, including system architecture, workflow, and live demo:

👉 https://docs.google.com/presentation/d/1RRueNMP6x2xJ0TaR0zS6Q8kcv-_phGCB/edit?usp=sharing&ouid=107615661931618350269&rtpof=true&sd=true


## Project Structure

```
Sales-Nova/
├── app/
│   ├── llm/                        # OpenAI client (AGENT-01)
│   │   └── openai_client.py        # Centralized GPT calls via chat_with_gpt()
│   │
│   ├── agents/                     # AI agent logic (AGENT-02 to AGENT-08)
│   │   ├── intent.py               # AGENT-02: Classify user intent (with few-shot examples)
│   │   ├── extract.py              # AGENT-03: Extract CRM entities from text (with few-shot examples)
│   │   ├── match.py                # AGENT-04: Lead matching & duplicate detection (with few-shot examples)
│   │   ├── approval.py             # AGENT-06: Approval workflow before DB write
│   │   ├── router.py               # AGENT-07: Route intent to correct tool (with examples)
│   │   └── graph.py                # AGENT-08: LangGraph full pipeline — manager agent (RAG connected)
│   │
│   ├── validation/                 # Validation logic (VAL-01 to VAL-04)
│   │   └── validate.py             # VAL-01: Base validation
│   │                               # VAL-02: Required fields (lead, deal, task)
│   │                               # VAL-03: Deal value format
│   │                               # VAL-04: Follow-up date validation
│   │
│   ├── memory/                     # Session & conversation memory (MEM-01 to MEM-06)
│   │   ├── state.py                # MEM-01: Session state (current_lead, pending_update, etc.)
│   │   └── memory.py               # MEM-02: Conversation context manager
│   │
│   ├── tools/                      # CRM tools (TOOL-01 to TOOL-07)
│   │   ├── search_lead.py          # TOOL-01: Search leads by name/company
│   │   ├── create_lead.py          # TOOL-02: Create new lead with duplicate check
│   │   ├── create_tools.py         # TOOL-03: Create company & contact
│   │   ├── deal_tools.py           # TOOL-04: Create & update deals
│   │   ├── activity_tools.py       # TOOL-05: Log calls, emails, meetings, notes
│   │   ├── task_tools.py           # TOOL-06: Create & update follow-up tasks
│   │   ├── lead_history.py         # TOOL-07: Full lead history
│   │   ├── notes_tools.py          # MEM-03: Save & retrieve lead notes
│   │   ├── summary_tools.py        # MEM-04: Save & retrieve meeting/email summaries
│   │   ├── dashboard_metrics.py    # Pipeline & funnel metrics
│   │   └── rag_tools.py            # RAG-05: RAG retrieval tool (FAISS + OpenAI embeddings)
│   │
│   ├── workflow/
│   │   └── approval.py             # Interactive approve/reject before DB write
│   │
│   └── db/                         # Database (DB-01 to DB-05)
│       ├── database.py             # SQLAlchemy engine & session setup
│       └── models.py               # Models: Company, Contact, Lead, Deal, Activity, Task, StageHistory
│
├── data/
│   └── knowledge_base/             # RAG knowledge base (RAG-01 to RAG-04)
│       ├── 01_sales_playbook.txt         # RAG-01: Sales rules & next actions
│       ├── 02_sales_process_documentation.txt
│       ├── 03_lead_qualification_criteria.txt  # RAG-02: Lead qualification rules
│       ├── 04_deal_stage_definitions.txt       # RAG-03: Deal stage definitions
│       ├── 05_pricing_policy.txt
│       ├── 06_product_service_catalog.txt
│       ├── 07_email_templates.txt              # RAG-04: Email templates
│       ├── 08_proposal_templates.txt           # RAG-04: Proposal templates
│       ├── 09_crm_data_dictionary.txt
│       └── 10_historical_sales_notes.txt
│
├── tests/
│   ├── agents/
│   │   └── test_agents.py          # Tests for AGENT-01 to AGENT-08
│   ├── mem/
│   │   └── test_memory.py          # Tests for MEM-01 to MEM-06
│   ├── validation/
│   │   └── test_validation.py      # Tests for VAL-01 to VAL-04
│   ├── int/
│   │   └── test_db_tools.py        # INT-01: Database <-> Tools integration tests
│   └── test_rag.py                 # RAG-06 & TEST-04: RAG retrieval relevance tests
│
├── generate_data.py                # Seed 215,000 records into the database
├── test.py                         # Quick manual test for all agents
└── .env                            # API keys (not committed to GitHub)
```

---

## Setup

```bash
# 1. Create virtual environment
python3 -m venv .venv
source .venv/bin/activate

# 2. Install dependencies
pip install openai python-dotenv sqlalchemy langgraph langchain langchain-community langchain-openai faiss-cpu

# 3. Create .env file
echo "OPENAI_API_KEY=your_key_here" > .env
echo "DATABASE_URL=sqlite:///./salesnova.db" >> .env

# 4. Initialize database
python -c "from app.db.database import init_db; init_db()"

# 5. Seed database with sample data
python generate_data.py
```

---

## Run Tests

```bash
# Test all agents (AGENT-01 to AGENT-08)
PYTHONPATH=. python tests/agents/test_agents.py

# Test all memory (MEM-01 to MEM-06)
PYTHONPATH=. python tests/mem/test_memory.py

# Test all validation (VAL-01 to VAL-04)
PYTHONPATH=. python tests/validation/test_validation.py

# Test RAG retrieval relevance (RAG-06, TEST-04)
PYTHONPATH=. python tests/test_rag.py

# Test DB <-> Tools integration (INT-01)
PYTHONPATH=. python tests/int/test_db_tools.py
```

---

## Agent Pipeline (AGENT-08 - Manager Agent)

AGENT-08 is the **manager agent** — it does not call the LLM directly. It controls the order every other agent runs and routes the state between them using LangGraph.

```
User Input
    ↓
intake_node       → AGENT-02: Detect intent (create/search/update/report/email)
    ↓
extract_node      → AGENT-03: Extract entities (contact, company, budget, stage...)
    ↓
search_node       → AGENT-04: Match existing leads or detect duplicates
    ↓
    ├── search/report intent → skip to commit
    └── create/update intent → continue
    ↓
validation_node   → AGENT-05: Check required fields & valid stage transitions
    ↓
    ├── validation fails → END (return error)
    ├── clarification needed → clarify_node → END
    └── valid → continue
    ↓
rag_node          → RAG-05: Retrieve sales rules from knowledge base
    ↓
approval_node     → AGENT-06: Show proposed changes, ask approve/reject
    ↓
commit_node       → AGENT-07: Route to correct tool and write to DB
    ↓
Response
```

---

## Few-Shot Examples (Hallucination Reduction)

Each agent prompt includes 2–3 examples to reduce hallucinations:

| Agent | Examples Cover |
|-------|---------------|
| AGENT-02 Intent | All 6 intents: create, search, update, email, report, unknown |
| AGENT-03 Extract | Clear input, activity log, ambiguous budget ("around 50k") |
| AGENT-04 Match | Duplicate clarification with name/company variations |
| AGENT-07 Router | Intent → tool mapping for create, search, update |

---

## RAG Knowledge Base (RAG-01 to RAG-04)

| File | Content |
|------|---------|
| `01_sales_playbook.txt` | Sales rules, follow-up rules, objection handling |
| `03_lead_qualification_criteria.txt` | Qualified lead definition, buying signals |
| `04_deal_stage_definitions.txt` | Stage definitions & transition rules |
| `07_email_templates.txt` | Email templates for all sales scenarios |
| `08_proposal_templates.txt` | Proposal structure & templates |

---

## Database Schema

| Table | Description |
|-------|-------------|
| companies | Company records |
| contacts | People linked to companies |
| leads | Sales lead lifecycle |
| deals | Opportunities with value & stage |
| activities | Calls, emails, meetings, notes |
| tasks | Follow-up actions |
| stage_history | Lead stage change tracking |

---

⸻

Docker Support

SalesNova is fully containerized using Docker to ensure consistent deployment and portability across different environments.

Build Docker Image:

docker build -t sales-nova .

Run Docker Container:

docker run -d -p 8000:8000 --env-file .env sales-nova

Verify Running Container:

docker ps

Access the API

Once the container is running, the FastAPI Swagger documentation will be available at:

http://localhost:8000/docs

Run Using Docker Compose:

docker compose up -d

To stop all services:

docker compose down
