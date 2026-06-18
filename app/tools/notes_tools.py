from sqlalchemy.orm import Session
from app.db.models import Activity
from datetime import datetime


def save_note(lead_id: int, note: str, db: Session) -> dict:
    activity = Activity(
        lead_id=lead_id,
        activity_type="note",
        note=note,
        created_at=datetime.utcnow(),
    )
    db.add(activity)
    db.commit()
    db.refresh(activity)

    return {
        "saved":      True,
        "note_id":    activity.id,
        "lead_id":    activity.lead_id,
        "note":       activity.note,
        "created_at": str(activity.created_at),
    }


def get_notes(lead_id: int, db: Session) -> dict:
    notes = (
        db.query(Activity)
        .filter(Activity.lead_id == lead_id, Activity.activity_type == "note")
        .order_by(Activity.created_at.desc())
        .all()
    )

    if not notes:
        return {"found": False, "lead_id": lead_id, "notes": []}

    return {
        "found":   True,
        "lead_id": lead_id,
        "count":   len(notes),
        "notes":   [{"note_id": n.id, "note": n.note, "created_at": str(n.created_at)} for n in notes],
    }
