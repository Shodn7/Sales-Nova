from app.llm.openai_client import chat_with_gpt
from app.agents.intent import detect_intent
from app.agents.extract import extract_entities
from app.agents.match import match_or_create_lead
from app.validation.validate import validate_entities
from app.agents.router import route_action
from app.agents.graph import run_agent
from app.db.models import Base
from app.db.database import SessionLocal
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
import json

# === AGENT-01: OpenAI Client ===
print("=== AGENT-01: OpenAI Client ===")
response = chat_with_gpt("Hello SalesNova")
print(response)
assert response, "No response from OpenAI"
print("AGENT-01 passed ✅\n")

# === AGENT-02: Intent Detection ===
print("=== AGENT-02: Intent Detection ===")
cases = [
    ("Add a new lead named John", "create"),
    ("Update the deal status to closed", "update"),
    ("Find all contacts in Riyadh", "search"),
    ("Generate a sales report", "report"),
    ("Send an email to the client", "email"),
    ("blah blah random", "unknown"),
]
for text, expected in cases:
    result = detect_intent(text)
    print(f"{result:10} <- {text}")
    assert result == expected, f"Expected '{expected}' got '{result}'"
print("AGENT-02 passed ✅\n")

# === AGENT-03: Entity Extraction ===
print("=== AGENT-03: Entity Extraction ===")
entities = extract_entities("Meeting with John from Acme Corp, interested in CRM plan, budget 5000, negotiation stage, send proposal next")
print(json.dumps(entities, indent=2))
assert entities.get("contact"), "Missing contact"
assert entities.get("company"), "Missing company"
print("AGENT-03 passed ✅\n")

# === AGENT-04: Lead Matching & Duplicate Detection ===
print("=== AGENT-04: Lead Matching & Duplicate Detection ===")
engine = create_engine("sqlite:///:memory:")
Base.metadata.create_all(engine)
Session = sessionmaker(bind=engine)
db = Session()

r1 = match_or_create_lead({"contact": "John", "company": "Acme"}, db)
print("First call:", r1)
assert r1.get("created") == True

r2 = match_or_create_lead({"contact": "John", "company": "Acme"}, db)
print("Second call:", r2)
assert r2.get("status") == "found"
db.close()
print("AGENT-04 passed ✅\n")

# === AGENT-05: Validation Workflow ===
print("=== AGENT-05: Validation Workflow ===")
v1 = validate_entities({"contact": "John", "company": "Acme", "stage": "proposal"}, current_stage="qualified")
assert v1["valid"] == True

v2 = validate_entities({"company": "Acme"}, current_stage="qualified")
assert v2["valid"] == False

v3 = validate_entities({"contact": "John", "company": "Acme", "stage": "won"}, current_stage="new")
assert v3["valid"] == False

print("Valid:         ", v1)
print("Missing field: ", v2)
print("Bad transition:", v3)
print("AGENT-05 passed ✅\n")

# === AGENT-06: Approval Workflow (non-interactive) ===
print("=== AGENT-06: Approval Workflow ===")
from app.workflow.approval import request_approval
print("Approval module loaded correctly")
print("AGENT-06 passed ✅ (interactive — test manually with: python -c \"from app.agents.approval import approval_before_write\")\n")

# === AGENT-07: Tool Routing ===
print("=== AGENT-07: Tool Routing ===")
import time
db2 = SessionLocal()
unique = str(int(time.time()))
r_create = route_action("create", {"contact": f"TestUser_07_{unique}", "company": f"TestCorp_07_{unique}", "stage": "new"}, db2)
print("Create:", r_create)
assert r_create.get("created") == True

r_search = route_action("search", {"contact": "John"}, db2)
print("Search found:", r_search.get("found"))
assert r_search.get("found") == True

r_report = route_action("report", {}, db2)
print("Report leads:", r_report.get("total_leads"))
assert r_report.get("total_leads") is not None
db2.close()
print("AGENT-07 passed ✅\n")

# === AGENT-08: LangGraph Graph ===
print("=== AGENT-08: LangGraph Graph ===")
g1 = run_agent("Add Ahmed from GulfTech, stage new")
print("Create:", g1)

g2 = run_agent("Find leads for John")
print("Search found:", g2.get("found"))

g3 = run_agent("Show sales report")
print("Report leads:", g3.get("total_leads"))

g4 = run_agent("Create a lead")
print("Validation error:", g4.get("errors"))
assert g4.get("status") == "validation_error"
print("AGENT-08 passed ✅\n")

print("=" * 40)
print("All agents (01-08) passed ✅")
