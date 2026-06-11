from sqlalchemy.orm import Session
from app.db.models import Company, Contact


def create_company(data: dict, db: Session):
    """
    Creates a new company or returns existing one.
    data = {
        "name": str,
        "industry": str (optional),
    }
    """

    # Check if company already exists
    company = db.query(Company).filter(
        Company.name.ilike(data["name"])
    ).first()

    if company:
        return {
            "created": False,
            "message": f"Company '{data['name']}' already exists",
            "company_id": company.id,
        }

    company = Company(
        name=data["name"],
        industry=data.get("industry", "Unknown"),
    )
    db.add(company)
    db.commit()
    db.refresh(company)

    return {
        "created": True,
        "message": f"Company '{data['name']}' created",
        "company_id": company.id,
    }


def create_contact(data: dict, db: Session):
    """
    Creates a new contact or returns existing one.
    data = {
        "name": str,
        "company_id": int,
        "email": str (optional),
        "phone": str (optional),
    }
    """

    # Check if contact already exists
    contact = db.query(Contact).filter(
        Contact.name.ilike(data["name"]),
        Contact.company_id == data["company_id"],
    ).first()

    if contact:
        return {
            "created": False,
            "message": f"Contact '{data['name']}' already exists",
            "contact_id": contact.id,
        }

    contact = Contact(
        name=data["name"],
        company_id=data["company_id"],
        email=data.get("email"),
        phone=data.get("phone"),
    )
    db.add(contact)
    db.commit()
    db.refresh(contact)

    return {
        "created": True,
        "message": f"Contact '{data['name']}' created",
        "contact_id": contact.id,
    }