from app.memory.state import SessionState
from app.memory.memory import ConversationContextManager
from app.tools.notes_tools import save_note, get_notes
from app.tools.summary_tools import save_summary, get_summaries
from app.db.database import SessionLocal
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

# === MEM-03: Lead Notes Memory ===
print("\n=== MEM-03: Lead Notes Memory ===")
db = SessionLocal()

r1 = save_note(1, "Client requested a demo next week", db)
print("Save note 1:", r1["saved"], "-", r1["note"])

r2 = save_note(1, "Budget approved at 50K", db)
print("Save note 2:", r2["saved"], "-", r2["note"])

notes = get_notes(1, db)
print(f"Retrieved {notes['count']} notes:")
for n in notes["notes"]:
    print(f"  - {n['note']}")

db.close()
assert r1["saved"] == True
assert r2["saved"] == True
assert notes["found"] == True

print("\nMEM-03 passed ✅")

# === MEM-04: Meeting & Email Summaries ===
print("\n=== MEM-04: Meeting & Email Summaries ===")
r3 = save_summary(1, "meeting", "Discussed enterprise plan, client ready to move forward", db)
print("Save meeting:", r3["saved"], "-", r3["summary"])

r4 = save_summary(1, "email", "Sent proposal PDF, awaiting response by Friday", db)
print("Save email:  ", r4["saved"], "-", r4["summary"])

summaries = get_summaries(1, db)
print(f"Retrieved {summaries['count']} summaries:")
for s in summaries["summaries"]:
    print(f"  [{s['type']}] {s['summary']}")

assert r3["saved"] == True
assert r4["saved"] == True
assert summaries["found"] == True

db.close()
print("\nMEM-04 passed ✅")

# === MEM-05: Memory Tests - Context Retention ===
print("\n=== MEM-05: Memory Tests ===")
ctx2 = ConversationContextManager()

# Turn 1: mention Ahmed
ctx2.set_lead({"contact": "Ahmed", "company": "GulfTech", "status": "new"})
print("Turn 1 - Lead set: Ahmed from GulfTech")

# Turn 2: follow-up without naming him
r_move = ctx2.resolve("move him to qualified")
print(f"Turn 2 - 'move him' resolved to: {r_move}")
assert "Ahmed" in r_move or "GulfTech" in r_move, "Context not retained!"

r_send = ctx2.resolve("send him the proposal")
print(f"Turn 3 - 'send him' resolved to: {r_send}")
assert "Ahmed" in r_send or "GulfTech" in r_send, "Context not retained!"

print("\nMEM-05 passed ✅")

# === MEM-06: Store Pending Update State ===
print("\n=== MEM-06: Store Pending Update State ===")
session2 = SessionState()

session2.set_lead({"contact": "Ahmed", "company": "GulfTech", "status": "new"})
session2.set_pending_update({"stage": "qualified", "budget": 20000})

print("Pending update:", session2.pending_update)
assert session2.pending_update["stage"] == "qualified"
assert session2.pending_update["budget"] == 20000

# Simulate approval — clear pending after applying
session2.set_approval_state({"approved": True, "changes": session2.pending_update})
print("Approval state:", session2.approval_state)
assert session2.approval_state["approved"] == True

session2.set_pending_update(None)
print("After apply — pending update:", session2.pending_update)
assert session2.pending_update is None

print("\nMEM-06 passed ✅")
print("\nAll memory tests passed ✅")
