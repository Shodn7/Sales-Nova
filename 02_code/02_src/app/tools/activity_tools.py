from sqlalchemy.orm import Session
from app.db.models import Activity
from datetime import datetime


def log_activity(data: dict, db: Session):
    """
    Logs a sales activity (call, email, meeting, note) for a lead.
    Optionally links the activity to a specific deal.
    data = {
        "lead_id": int,
        "deal_id": int (optional),
        "activity_type": str,  # call / email / meeting / note
        "note": str,
    }
    """

    activity = Activity(
        lead_id=data["lead_id"],
        deal_id=data.get("deal_id"),
        activity_type=data.get("activity_type", "note"),
        note=data.get("note", ""),
        created_at=datetime.utcnow(),
    )
    db.add(activity)
    db.commit()
    db.refresh(activity)

    return {
        "logged": True,
        "activity_id":   activity.id,
        "lead_id":       activity.lead_id,
        "deal_id":       activity.deal_id,
        "activity_type": activity.activity_type,
        "note":          activity.note,
        "created_at":    str(activity.created_at),
    }
