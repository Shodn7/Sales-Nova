from app.llm.openai_client import chat_with_gpt
from app.agents.intent import detect_intent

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
