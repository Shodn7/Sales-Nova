# SalesNova

An AI-powered CRM assistant that turns sales conversations into structured CRM updates, follow-ups, and sales insights.

---

## Project Structure

```
Sales-Nova/
├── app/
│   ├── llm/                        # OpenAI client (AGENT-01)
│   │   └── openai_client.py        # Centralized GPT calls via chat_with_gpt()
│   │
│   ├── agents/                     # AI agent logic (AGENT-02 to AGENT-08)
│   │   ├── intent.py               # AGENT-02: Classify user intent
│   │   ├── extract.py              # AGENT-03: Extract CRM entities from text
│   │   ├── match.py                # AGENT-04: Lead matching & duplicate detection
│   │   ├── approval.py             # AGENT-06: Approval workflow before DB write
│   │   ├── router.py               # AGENT-07: Route intent to correct tool
│   │   └── graph.py                # AGENT-08: LangGraph full agent pipeline (RAG connected)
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
│   └── validation/
│       └── test_validation.py      # Tests for VAL-01 to VAL-04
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
```

---

## Agent Pipeline (AGENT-08 - LangGraph)

```
User Input
    ↓
intake_node       → Detect intent (create/search/update/report/email)
    ↓
extract_node      → Extract entities (contact, company, budget, stage...)
    ↓
search_node       → Match existing leads or detect duplicates
    ↓
validation_node   → Check required fields & valid stage transitions
    ↓
rag_node          → Retrieve sales rules from knowledge base (RAG-05)
    ↓
approval_node     → Show proposed changes, ask approve/reject
    ↓
commit_node       → Write to database
    ↓
Response
```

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

## Branch

Active development branch: `ruba-branch`
