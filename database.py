from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

# --- Database URL ---
DATABASE_URL = "sqlite:///./crm.db"

# --- Engine ---
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False}  # مطلوب لـ SQLite فقط
)

# --- Session ---
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

# --- Base للـ Models ---
Base = declarative_base()


# --- DB Session للاستخدام في FastAPI ---
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# --- تهيئة قاعدة البيانات (إنشاء الجداول) ---
def init_db():
    from app.db import models  # import هنا لتجنب circular import
    Base.metadata.create_all(bind=engine)
    print("✅ Database initialized successfully")


if __name__ == "__main__":
    init_db()
