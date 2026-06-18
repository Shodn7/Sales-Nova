from app.llm.openai_client import chat_with_gpt
from app.agents.intent import detect_intent
from app.agents.extract import extract_entities
from app.agents.match import match_or_create_lead
from app.validation.validate import validate_entities
from app.db.models import Base
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
import json

# AGENT-01: OpenAI Client
print("=== AGENT-01: OpenAI Client ===")
print(chat_with_gpt("Hello SalesNova"))

# AGENT-02: Intent Detection
print("\n=== AGENT-02: Intent Detection ===")
tests = [
    "Add a new lead named John",
    "Update the deal status to closed",
    "Find all contacts in Riyadh",
    "Generate a sales report for this month",
    "Send an email to the client",
    "blah blah random stuff",
]

for t in tests:
    print(f"{detect_intent(t):10} <- {t}")

# AGENT-03: Entity Extraction
print("\n=== AGENT-03: Entity Extraction ===")
sample = "I had a meeting with John from Acme Corp, they are interested in our CRM plan, budget is 5000 dollars, currently in negotiation stage, next action is to send a proposal"
print(json.dumps(extract_entities(sample), indent=2))

# AGENT-04: Lead Matching & Duplicate Detection
print("\n=== AGENT-04: Lead Matching & Duplicate Detection ===")
engine = create_engine("sqlite:///:memory:")
Base.metadata.create_all(engine)
Session = sessionmaker(bind=engine)
db = Session()

entities = {"contact": "John", "company": "Acme Corp", "budget": 5000, "stage": "negotiation"}

# First call — should create
result1 = match_or_create_lead(entities, db)
print("First call (should create):", json.dumps(result1, indent=2, default=str))

# Second call — should detect duplicate
result2 = match_or_create_lead(entities, db)
print("Second call (should detect duplicate):", json.dumps(result2, indent=2, default=str))

db.close()

# AGENT-05: Validation Workflow
print("\n=== AGENT-05: Validation Workflow ===")
print("Valid:          ", validate_entities({"contact": "John", "company": "Acme", "stage": "proposal"}, current_stage="qualified"))
print("Missing field:  ", validate_entities({"company": "Acme", "stage": "proposal"}, current_stage="qualified"))
print("Bad transition: ", validate_entities({"contact": "John", "company": "Acme", "stage": "won"}, current_stage="new"))
print("Final stage:    ", validate_entities({"contact": "John", "company": "Acme", "stage": "qualified"}, current_stage="won"))
