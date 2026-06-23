from sqlalchemy.orm import Session
from app.db.models import Lead, Contact, Company, Deal, Activity, Task, StageHistory


def get_lead_history(lead_id: int, db: Session):
    """
    Returns full history of a lead:
    - Lead details
    - Contact & company info
    - All activities
    - All deals
    - All tasks
    - Stage history
    """

    lead = db.query(Lead).filter(Lead.id == lead_id).first()

    if not lead:
        return {"found": False, "message": f"No lead found with id {lead_id}"}

    # Activities
    activities = []
    for a in lead.activities:
        activities.append({
            "type":       a.activity_type,
            "note":       a.note,
            "created_at": str(a.created_at),
        })

    # Deals
    deals = []
    for d in lead.deals:
        deals.append({
            "value":       d.value,
            "stage":       d.stage,
            "probability": d.probability,
            "close_date":  str(d.expected_close_date),
        })

    # Tasks
    tasks = []
    for t in lead.tasks:
        tasks.append({
            "title":    t.title,
            "due_date": str(t.due_date),
            "status":   t.status,
        })

    # Stage History
    stages = []
    for s in lead.stage_history:
        stages.append({
            "from":       s.from_stage,
            "to":         s.to_stage,
            "changed_at": str(s.changed_at),
        })

    return {
        "found":         True,
        "lead_id":       lead.id,
        "contact":       lead.contact.name,
        "company":       lead.company.name,
        "status":        lead.status,
        "owner":         lead.owner,
        "source":        lead.source,
        "created_at":    str(lead.created_at),
        "activities":    activities,
        "deals":         deals,
        "tasks":         tasks,
        "stage_history": stages,
    }