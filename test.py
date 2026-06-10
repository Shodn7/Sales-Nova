from app.llm.openai_client import chat_with_gpt
from app.agents.intent import detect_intent
from app.agents.extract import extract_entities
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
