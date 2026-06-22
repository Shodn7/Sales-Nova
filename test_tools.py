from app.db.database import SessionLocal
from app.tools.task_tools import create_task, update_task

db = SessionLocal()

# Test create task
result = create_task({
    "lead_id": 1,
    "title": "Send proposal to GulfTech",
    "due_date": "2026-06-20",
}, db)
print("Create Task:", result)

# Test update task
result2 = update_task(result["task_id"], {
    "status": "done",
}, db)
print("Update Task:", result2)

db.close()