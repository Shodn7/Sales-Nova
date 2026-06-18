"""
TEST-02: Tool Tests
Verifies TOOL-01 through TOOL-07 each return the expected dict output.
"""

import pytest
from app.db.database import SessionLocal
from app.tools.search_lead import search_lead
from app.tools.create_lead import create_lead
from app.tools.create_tools import create_company, create_contact
from app.tools.deal_tools import create_deal, update_deal
from app.tools.activity_tools import log_activity
from app.tools.task_tools import create_task, update_task
from app.tools.lead_history import get_lead_history

TEST_COMPANY = "TEST02_TestCorp"
TEST_CONTACT = "TEST02_TestUser"


@pytest.fixture(scope="module")
def lead_id():
    db = SessionLocal()
    try:
        result = create_lead({
            "contact_name": TEST_CONTACT,
            "company_name": TEST_COMPANY,
            "status":       "new",
            "source":       "test_tools",
            "owner":        "test",
            "deal_value":   5000,
            "note":         "Created by TEST-02 tool tests",
        }, db)
        return result["lead_id"]
    finally:
        db.close()


def test_tool01_search_lead():
    db = SessionLocal()
    try:
        result = search_lead(TEST_COMPANY, db)
        assert isinstance(result, dict)
        assert "found" in result
        print(f"[PASS] TOOL-01 search_lead — found={result['found']}")
    finally:
        db.close()


def test_tool02_create_lead(lead_id):
    assert isinstance(lead_id, int)
    print(f"[PASS] TOOL-02 create_lead — lead_id={lead_id}")


def test_tool03_create_company_and_contact():
    db = SessionLocal()
    try:
        company_result = create_company({"name": "TEST02_DirectCorp", "industry": "Tech"}, db)
        assert isinstance(company_result, dict)
        assert "company_id" in company_result
        print(f"[PASS] TOOL-03 create_company — company_id={company_result['company_id']}")

        contact_result = create_contact({
            "name":       "TEST02_DirectUser",
            "company_id": company_result["company_id"],
            "email":      "test02@test.com",
        }, db)
        assert isinstance(contact_result, dict)
        assert "contact_id" in contact_result
        print(f"[PASS] TOOL-03 create_contact — contact_id={contact_result['contact_id']}")
    finally:
        db.close()


def test_tool04_create_and_update_deal(lead_id):
    db = SessionLocal()
    try:
        result = create_deal({
            "lead_id":     lead_id,
            "value":       10000,
            "stage":       "proposal",
            "probability": 0.5,
        }, db)
        assert isinstance(result, dict)
        assert result.get("created")
        deal_id = result["deal_id"]
        print(f"[PASS] TOOL-04 create_deal — deal_id={deal_id}")

        update_result = update_deal(deal_id, {"stage": "negotiation", "value": 12000}, db)
        assert isinstance(update_result, dict)
        assert update_result.get("updated")
        assert update_result["stage"] == "negotiation"
        print(f"[PASS] TOOL-04 update_deal — stage={update_result['stage']}")
    finally:
        db.close()


def test_tool05_log_activity(lead_id):
    db = SessionLocal()
    try:
        result = log_activity({
            "lead_id":       lead_id,
            "activity_type": "call",
            "note":          "TEST-02 test call logged",
        }, db)
        assert isinstance(result, dict)
        assert result.get("logged")
        assert result["activity_id"] is not None
        print(f"[PASS] TOOL-05 log_activity — activity_id={result['activity_id']}")
    finally:
        db.close()


def test_tool06_create_and_update_task(lead_id):
    db = SessionLocal()
    try:
        result = create_task({
            "lead_id":  lead_id,
            "title":    "TEST-02 Follow-up call",
            "due_date": "2026-07-01",
            "status":   "open",
        }, db)
        assert isinstance(result, dict)
        assert result.get("created")
        task_id = result["task_id"]
        print(f"[PASS] TOOL-06 create_task — task_id={task_id}")

        update_result = update_task(task_id, {"status": "done"}, db)
        assert isinstance(update_result, dict)
        assert update_result.get("updated")
        assert update_result["status"] == "done"
        print(f"[PASS] TOOL-06 update_task — status={update_result['status']}")
    finally:
        db.close()


def test_tool07_lead_history(lead_id):
    db = SessionLocal()
    try:
        result = get_lead_history(lead_id, db)
        assert isinstance(result, dict)
        assert result.get("found")
        assert result["lead_id"] == lead_id
        assert isinstance(result["activities"], list)
        assert isinstance(result["deals"], list)
        assert isinstance(result["tasks"], list)
        print(
            f"[PASS] TOOL-07 get_lead_history — "
            f"activities={len(result['activities'])}, deals={len(result['deals'])}, tasks={len(result['tasks'])}"
        )
    finally:
        db.close()
