"""
CRM-10: Link Activities To Deals
CRM-11: Link Tasks To Leads
Verifies relationships are enforced and queryable both directions.
"""

from app.db.database import SessionLocal
from app.db.models import Deal, Lead, Task
from app.tools.activity_tools import log_activity


def test_crm10_link_activity_to_deal():
    db = SessionLocal()
    try:
        deal = db.query(Deal).first()
        assert deal is not None, "No deals found to test against"

        result = log_activity({
            "lead_id":       deal.lead_id,
            "deal_id":       deal.id,
            "activity_type": "note",
            "note":          "CRM-10 automated test",
        }, db)

        assert result["logged"] is True
        assert result["deal_id"] == deal.id

        db.refresh(deal)
        linked_ids = [a.deal_id for a in deal.activities]
        assert deal.id in linked_ids
        print(f"[PASS] CRM-10 — activity {result['activity_id']} linked to deal {deal.id}")
    finally:
        db.close()


def test_crm11_link_task_to_lead():
    db = SessionLocal()
    try:
        lead = db.query(Lead).join(Task, Task.lead_id == Lead.id).first()
        assert lead is not None, "No leads with tasks found to test against"

        assert len(lead.tasks) > 0
        for task in lead.tasks:
            assert task.lead_id == lead.id
            assert task.lead.id == lead.id

        print(f"[PASS] CRM-11 — lead {lead.id} has {len(lead.tasks)} linked tasks")
    finally:
        db.close()
