from sqlalchemy.orm import Session
from app.db.models import Lead, Contact, Company, Deal, Activity, Task
from datetime import datetime


def create_lead(data: dict, db: Session):
    """
    Creates a new lead with contact, company, deal, and activity.
    data = {
        "contact_name": str,
        "company_name": str,
        "status": str,
        "source": str,
        "owner": str,
        "deal_value": float (optional),
        "note": str (optional),
    }
    """

    # --- Check if company exists, if not create it ---
    company = db.query(Company).filter(
        Company.name.ilike(data["company_name"])
    ).first()

    if not company:
        company = Company(name=data["company_name"])
        db.add(company)
        db.flush()

    # --- Check if contact exists, if not create it ---
    contact = db.query(Contact).filter(
        Contact.name.ilike(data["contact_name"])
    ).first()

    if not contact:
        contact = Contact(
            name=data["contact_name"],
            company_id=company.id,
        )
        db.add(contact)
        db.flush()

    # --- Check for duplicate lead ---
    existing = db.query(Lead).filter(
        Lead.company_id == company.id,
        Lead.contact_id == contact.id,
    ).first()

    if existing:
        return {
            "created": False,
            "message": f"Lead already exists for {data['contact_name']} at {data['company_name']}",
            "lead_id": existing.id,
        }

    # --- Create Lead ---
    lead = Lead(
        company_id=company.id,
        contact_id=contact.id,
        status=data.get("status", "new"),
        source=data.get("source", "unknown"),
        owner=data.get("owner", "unassigned"),
        created_at=datetime.utcnow(),
    )
    db.add(lead)
    db.flush()

    # --- Create Deal if value provided ---
    if data.get("deal_value"):
        deal = Deal(
            lead_id=lead.id,
            value=data["deal_value"],
            stage="open",
            probability=0.2,
        )
        db.add(deal)

    # --- Log Activity if note provided ---
    if data.get("note"):
        activity = Activity(
            lead_id=lead.id,
            activity_type="note",
            note=data["note"],
            created_at=datetime.utcnow(),
        )
        db.add(activity)

    db.commit()

    return {
        "created": True,
        "message": f"Lead created for {data['contact_name']} at {data['company_name']}",
        "lead_id": lead.id,
        "status":  lead.status,
    }


def update_lead_status(lead_id: int, status: str, db: Session):
    lead = db.query(Lead).filter(Lead.id == lead_id).first()

    if not lead:
        return {
            "updated": False,
            "error": f"Lead ID {lead_id} not found",
        }

    old_status = lead.status
    lead.status = status
    db.commit()

    return {
        "updated": True,
        "lead_id": lead.id,
        "old_status": old_status,
        "new_status": lead.status,
        "message": f"Lead {lead.id} updated from {old_status} to {lead.status}",
    }