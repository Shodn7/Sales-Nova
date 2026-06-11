from app.memory.state import SessionState
import json

session = SessionState()

# Test set
session.set_lead({"lead_id": 1, "contact": "Ahmed", "company": "GulfTech"})
session.set_pending_update({"stage": "qualified"})
session.set_approval_state({"approved": False, "changes": {"stage": "qualified"}})
session.set_report_request("monthly pipeline")

print("=== MEM-01: Session State ===")
print(json.dumps(session.to_dict(), indent=2))

# Test clear
session.clear()
print("\nAfter clear:")
print(json.dumps(session.to_dict(), indent=2))

# Assertions
assert session.current_lead is None
assert session.pending_update is None
assert session.approval_state is None
assert session.current_report_request is None

print("\nAll tests passed ✅")
