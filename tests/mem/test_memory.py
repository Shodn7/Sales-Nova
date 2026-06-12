from app.memory.state import SessionState
from app.memory.memory import ConversationContextManager
import json

# === MEM-01: Session State ===
print("=== MEM-01: Session State ===")
session = SessionState()

session.set_lead({"lead_id": 1, "contact": "Ahmed", "company": "GulfTech"})
session.set_pending_update({"stage": "qualified"})
session.set_approval_state({"approved": False, "changes": {"stage": "qualified"}})
session.set_report_request("monthly pipeline")

print(json.dumps(session.to_dict(), indent=2))

session.clear()
print("\nAfter clear:")
print(json.dumps(session.to_dict(), indent=2))

assert session.current_lead is None
assert session.pending_update is None
assert session.approval_state is None
assert session.current_report_request is None

print("\nMEM-01 passed ✅")

# === MEM-02: Conversation Context Manager ===
print("\n=== MEM-02: Conversation Context Manager ===")
ctx = ConversationContextManager()
ctx.set_lead({"contact": "Ahmed", "company": "GulfTech", "status": "new"})

tests = [
    "move him to qualified",
    "send him a proposal",
    "what is his current stage?",
]

for msg in tests:
    resolved = ctx.resolve(msg)
    print(f"Input:    {msg}")
    print(f"Resolved: {resolved}")
    print()

ctx.clear()
msg = "move him to qualified"
resolved = ctx.resolve(msg)
print(f"No context - Input:    {msg}")
print(f"No context - Resolved: {resolved}")
assert resolved == msg

print("\nMEM-02 passed ✅")
print("\nAll memory tests passed ✅")
