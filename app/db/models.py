from sqlalchemy import Column, Integer, String, Float, Date, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from datetime import datetime
from app.db.database import Base


# --- Companies ---
class Company(Base):
    __tablename__ = "companies"

    id          = Column(Integer, primary_key=True, index=True)
    name        = Column(String, nullable=False)
    industry    = Column(String)
    created_at  = Column(DateTime, default=datetime.utcnow)

    # Relationships
    contacts    = relationship("Contact", back_populates="company")
    leads       = relationship("Lead", back_populates="company")


# --- Contacts ---
class Contact(Base):
    __tablename__ = "contacts"

    id          = Column(Integer, primary_key=True, index=True)
    name        = Column(String, nullable=False)
    email       = Column(String)
    phone       = Column(String)
    company_id  = Column(Integer, ForeignKey("companies.id"))

    # Relationships
    company     = relationship("Company", back_populates="contacts")
    leads       = relationship("Lead", back_populates="contact")


# --- Leads ---
class Lead(Base):
    __tablename__ = "leads"

    id          = Column(Integer, primary_key=True, index=True)
    company_id  = Column(Integer, ForeignKey("companies.id"))
    contact_id  = Column(Integer, ForeignKey("contacts.id"))
    status      = Column(String, default="new")       # new → qualified → proposal → negotiation → won → lost
    source      = Column(String)                       # call, email, referral, etc.
    owner       = Column(String)                       # salesperson name
    created_at  = Column(DateTime, default=datetime.utcnow)

    # Relationships
    company       = relationship("Company", back_populates="leads")
    contact       = relationship("Contact", back_populates="leads")
    deals         = relationship("Deal", back_populates="lead")
    activities    = relationship("Activity", back_populates="lead")
    tasks         = relationship("Task", back_populates="lead")
    stage_history = relationship("StageHistory", back_populates="lead")


# --- Deals ---
class Deal(Base):
    __tablename__ = "deals"

    id                  = Column(Integer, primary_key=True, index=True)
    lead_id             = Column(Integer, ForeignKey("leads.id"))
    value               = Column(Float)
    stage               = Column(String, default="open")   # open → won → lost
    probability         = Column(Float)                    # 0.0 - 1.0
    expected_close_date = Column(Date)

    # Relationships
    lead       = relationship("Lead", back_populates="deals")
    activities = relationship("Activity", back_populates="deal")


# --- Activities ---
class Activity(Base):
    __tablename__ = "activities"

    id            = Column(Integer, primary_key=True, index=True)
    lead_id       = Column(Integer, ForeignKey("leads.id"))
    deal_id       = Column(Integer, ForeignKey("deals.id"), nullable=True)
    activity_type = Column(String)   # call, email, meeting, note
    note          = Column(Text)
    created_at    = Column(DateTime, default=datetime.utcnow)

    # Relationships
    lead = relationship("Lead", back_populates="activities")
    deal = relationship("Deal", back_populates="activities")


# --- Tasks ---
class Task(Base):
    __tablename__ = "tasks"

    id       = Column(Integer, primary_key=True, index=True)
    lead_id  = Column(Integer, ForeignKey("leads.id"))
    title    = Column(String, nullable=False)
    due_date = Column(Date)
    status   = Column(String, default="open")   # open → done

    # Relationships
    lead = relationship("Lead", back_populates="tasks")


# --- Stage History ---
class StageHistory(Base):
    __tablename__ = "stage_history"

    id         = Column(Integer, primary_key=True, index=True)
    lead_id    = Column(Integer, ForeignKey("leads.id"))
    from_stage = Column(String)
    to_stage   = Column(String)
    changed_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    lead = relationship("Lead", back_populates="stage_history")