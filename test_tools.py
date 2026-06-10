from app.db.database import SessionLocal
from app.tools.activity_tools import log_activity

db = SessionLocal()

result = log_activity({
    "lead_id": 1,
    "activity_type": "call",
    "note": "Discussed AI bootcamp for 25 employees, budget around 80K USD",
}, db)
print(result)

db.close()