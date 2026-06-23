from sqlalchemy.orm import Session
from app.db.models import Task
from datetime import date


def create_task(data: dict, db: Session):
    """
    Creates a follow-up task for a lead.
    data = {
        "lead_id": int,
        "title": str,
        "due_date": str (optional) "YYYY-MM-DD",
        "status": str (optional) default "open",
    }
    """

    due_date = None
    if data.get("due_date"):
        due_date = date.fromisoformat(data["due_date"])

    task = Task(
        lead_id=data["lead_id"],
        title=data["title"],
        due_date=due_date,
        status=data.get("status", "open"),
    )
    db.add(task)
    db.commit()
    db.refresh(task)

    return {
        "created":  True,
        "task_id":  task.id,
        "lead_id":  task.lead_id,
        "title":    task.title,
        "due_date": str(task.due_date),
        "status":   task.status,
    }


def update_task(task_id: int, data: dict, db: Session):
    """
    Updates an existing task.
    data = {
        "title": str (optional),
        "due_date": str (optional),
        "status": str (optional),
    }
    """

    task = db.query(Task).filter(Task.id == task_id).first()

    if not task:
        return {"updated": False, "message": f"Task {task_id} not found"}

    if data.get("title"):
        task.title = data["title"]
    if data.get("due_date"):
        task.due_date = date.fromisoformat(data["due_date"])
    if data.get("status"):
        task.status = data["status"]

    db.commit()

    return {
        "updated":  True,
        "task_id":  task.id,
        "title":    task.title,
        "due_date": str(task.due_date),
        "status":   task.status,
    }