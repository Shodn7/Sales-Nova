"""
INT-03: Agent <-> FastAPI Integration Tests
Verifies the API calls AGENT-08 pipeline and returns correct response or pending action.
"""

import time
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)
UNIQUE = str(int(time.time()))


def test_root_endpoint():
    response = client.get("/")
    assert response.status_code == 200
    assert "SalesNova" in response.json()["message"]
    print("[PASS] GET / — API is running")


def test_chat_create_intent():
    response = client.post("/api/chat", json={
        "message": f"Add a new lead, contact INT03User_{UNIQUE} from INT03Corp_{UNIQUE}, budget 12000"
    })
    assert response.status_code == 200
    data = response.json()
    assert data["status"] in ("ok", "pending"), f"Unexpected status: {data}"
    assert "result" in data, "Missing result in response"
    print(f"[PASS] POST /api/chat (create) — status={data['status']}, result={data['result']}")


def test_chat_search_intent():
    response = client.post("/api/chat", json={
        "message": "Find leads from INT03Corp"
    })
    assert response.status_code == 200
    data = response.json()
    assert data["status"] in ("ok", "pending"), f"Unexpected status: {data}"
    print(f"[PASS] POST /api/chat (search) — status={data['status']}")


def test_chat_report_intent():
    response = client.post("/api/chat", json={
        "message": "Show me the sales pipeline report"
    })
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok", f"Unexpected status: {data}"
    assert data["result"].get("total_leads") is not None, "Missing total_leads in report"
    print(f"[PASS] POST /api/chat (report) — total_leads={data['result']['total_leads']}")


def test_approval_approved():
    response = client.post("/api/approval", json={
        "approved":    True,
        "contact":     f"INT03Approve_{UNIQUE}",
        "company":     f"INT03ApproveCorp_{UNIQUE}",
        "stage":       "new",
        "budget":      9000,
        "next_action": "Schedule demo"
    })
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "approved", f"Unexpected status: {data}"
    assert data["result"].get("lead_id") is not None, "Missing lead_id after approval"
    print(f"[PASS] POST /api/approval (approved) — lead_id={data['result']['lead_id']}")


def test_approval_rejected():
    response = client.post("/api/approval", json={
        "approved": False,
        "contact":  "RejectUser",
        "company":  "RejectCorp"
    })
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "rejected", f"Unexpected status: {data}"
    print(f"[PASS] POST /api/approval (rejected) — nothing written to DB")


if __name__ == "__main__":
    print("=" * 60)
    print("INT-03: Agent <-> FastAPI Integration Tests")
    print("=" * 60)

    test_root_endpoint()
    test_chat_create_intent()
    test_chat_search_intent()
    test_chat_report_intent()
    test_approval_approved()
    test_approval_rejected()

    print("=" * 60)
    print("All INT-03 integration tests passed.")
    print("=" * 60)
