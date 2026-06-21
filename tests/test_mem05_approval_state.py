"""
MEM-05: Store Approval State In Session
Verifies approval state is set, retrievable, and cleared correctly.
"""

from app.memory.state import SessionState


def test_mem05_approval_state_persisted():
    session = SessionState()
    assert session.approval_state is None

    approval = {"action": "update_lead", "lead_id": 123, "status": "pending"}
    session.set_approval_state(approval)

    assert session.approval_state == approval
    assert session.to_dict()["approval_state"] == approval

    session.clear()
    assert session.approval_state is None
    print("[PASS] MEM-05 — approval_state set, retrieved, and cleared correctly")
