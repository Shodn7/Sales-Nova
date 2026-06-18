from sqlalchemy.orm import Session
from app.db.models import Activity
from datetime import datetime


def save_summary(lead_id: int, summary_type: str, summary: str, db: Session) -> dict:
    """
    Save a meeting or email summary as an activity.
    summary_type: 'meeting' or 'email'
    """
    activity = Activity(
        lead_id=lead_id,
        activity_type=summary_type,
        note=summary,
        created_at=datetime.utcnow(),
    )
    db.add(activity)
    db.commit()
    db.refresh(activity)

    return {
        "saved":        True,
        "summary_id":   activity.id,
        "lead_id":      activity.lead_id,
        "type":         activity.activity_type,
        "summary":      activity.note,
        "created_at":   str(activity.created_at),
    }


def get_summaries(lead_id: int, db: Session, summary_type: str = None) -> dict:
    """
    Retrieve meeting/email summaries for a lead.
    If summary_type is None, returns both meetings and emails.
    """
    query = db.query(Activity).filter(Activity.lead_id == lead_id)

    if summary_type:
        query = query.filter(Activity.activity_type == summary_type)
    else:
        query = query.filter(Activity.activity_type.in_(["meeting", "email"]))

    summaries = query.order_by(Activity.created_at.desc()).all()

    if not summaries:
        return {"found": False, "lead_id": lead_id, "summaries": []}

    return {
        "found":     True,
        "lead_id":   lead_id,
        "count":     len(summaries),
        "summaries": [
            {
                "summary_id": s.id,
                "type":       s.activity_type,
                "summary":    s.note,
                "created_at": str(s.created_at),
            }
            for s in summaries
        ],
    }
