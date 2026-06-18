"""
INT-01: Database <-> Tools Integration Tests
Verifies every tool reads/writes real SQLite records.
"""

from app.db.database import SessionLocal
from app.tools.search_lead import search_lead
from app.tools.create_lead import create_lead
from app.tools.create_tools import create_company, create_contact
from app.tools.deal_tools import create_deal, update_deal
from app.tools.activity_tools import log_activity
from app.tools.task_tools import create_task, update_task
from app.tools.lead_history import get_lead_history

TEST_COMPANY = "INT01_TestCorp"
TEST_CONTACT = "INT01_TestUser"


def test_tool01_search_lead():
    db = SessionLocal()
    try:
        result = search_lead("INT01_TestCorp", db)
        assert isinstance(result, dict), "Expected dict result"
        assert "found" in result, "Missing 'found' key"
        print(f"[PASS] TOOL-01 search_lead — found={result['found']}")
    finally:
        db.close()


def test_tool02_create_lead():
    db = SessionLocal()
    try:
        result = create_lead({
            "contact_name": TEST_CONTACT,
            "company_name": TEST_COMPANY,
            "status":       "new",
            "source":       "integration_test",
            "owner":        "ruba",
            "deal_value":   5000,
            "note":         "Created by INT-01 integration test",
        }, db)
        assert isinstance(result, dict), "Expected dict result"
        assert result.get("created") or result.get("lead_id"), "Lead not created or found"
        assert "lead_id" in result, "Missing lead_id"
        print(f"[PASS] TOOL-02 create_lead — lead_id={result['lead_id']}, created={result.get('created')}")
        return result["lead_id"]
    finally:
        db.close()


def test_tool03_create_company_and_contact():
    db = SessionLocal()
    try:
        company_result = create_company({"name": "INT01_DirectCorp", "industry": "Tech"}, db)
        assert "company_id" in company_result, "Missing company_id"
        print(f"[PASS] TOOL-03 create_company — company_id={company_result['company_id']}")

        contact_result = create_contact({
            "name":       "INT01_DirectUser",
            "company_id": company_result["company_id"],
            "email":      "int01@test.com",
        }, db)
        assert "contact_id" in contact_result, "Missing contact_id"
        print(f"[PASS] TOOL-03 create_contact — contact_id={contact_result['contact_id']}")
    finally:
        db.close()


def test_tool04_create_and_update_deal(lead_id: int):
    db = SessionLocal()
    try:
        result = create_deal({
            "lead_id":     lead_id,
            "value":       10000,
            "stage":       "proposal",
            "probability": 0.5,
        }, db)
        assert result.get("created"), f"Deal not created: {result}"
        deal_id = result["deal_id"]
        print(f"[PASS] TOOL-04 create_deal — deal_id={deal_id}")

        update_result = update_deal(deal_id, {"stage": "negotiation", "value": 12000}, db)
        assert update_result.get("updated"), f"Deal not updated: {update_result}"
        assert update_result["stage"] == "negotiation", "Stage not updated"
        print(f"[PASS] TOOL-04 update_deal — stage={update_result['stage']}, value={update_result['value']}")
    finally:
        db.close()


def test_tool05_log_activity(lead_id: int):
    db = SessionLocal()
    try:
        result = log_activity({
            "lead_id":       lead_id,
            "activity_type": "call",
            "note":          "INT-01 test call logged",
        }, db)
        assert result.get("logged"), f"Activity not logged: {result}"
        assert result["activity_id"] is not None, "Missing activity_id"
        print(f"[PASS] TOOL-05 log_activity — activity_id={result['activity_id']}, type={result['activity_type']}")
    finally:
        db.close()


def test_tool06_create_and_update_task(lead_id: int):
    db = SessionLocal()
    try:
        result = create_task({
            "lead_id":  lead_id,
            "title":    "INT-01 Follow-up call",
            "due_date": "2026-07-01",
            "status":   "open",
        }, db)
        assert result.get("created"), f"Task not created: {result}"
        task_id = result["task_id"]
        print(f"[PASS] TOOL-06 create_task — task_id={task_id}")

        update_result = update_task(task_id, {"status": "done"}, db)
        assert update_result.get("updated"), f"Task not updated: {update_result}"
        assert update_result["status"] == "done", "Status not updated"
        print(f"[PASS] TOOL-06 update_task — status={update_result['status']}")
    finally:
        db.close()


def test_tool07_lead_history(lead_id: int):
    db = SessionLocal()
    try:
        result = get_lead_history(lead_id, db)
        assert result.get("found"), f"Lead history not found: {result}"
        assert result["lead_id"] == lead_id, "Wrong lead returned"
        assert isinstance(result["activities"], list), "activities should be a list"
        assert isinstance(result["deals"], list), "deals should be a list"
        assert isinstance(result["tasks"], list), "tasks should be a list"
        print(f"[PASS] TOOL-07 get_lead_history — activities={len(result['activities'])}, deals={len(result['deals'])}, tasks={len(result['tasks'])}")
    finally:
        db.close()


if __name__ == "__main__":
    print("=" * 60)
    print("INT-01: Database <-> Tools Integration Tests")
    print("=" * 60)

    test_tool01_search_lead()
    lead_id = test_tool02_create_lead()
    test_tool03_create_company_and_contact()
    test_tool04_create_and_update_deal(lead_id)
    test_tool05_log_activity(lead_id)
    test_tool06_create_and_update_task(lead_id)
    test_tool07_lead_history(lead_id)

    print("=" * 60)
    print("All INT-01 integration tests passed.")
    print("=" * 60)
