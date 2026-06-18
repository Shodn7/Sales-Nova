from sqlalchemy.orm import Session
from app.db.models import Lead, Contact, Company


def search_lead(query: str, db: Session):
    """
    Search for leads by contact name or company name.
    Returns a list of matching leads with their details.
    """
    results = (
        db.query(Lead)
        .join(Company, Lead.company_id == Company.id)
        .join(Contact, Lead.contact_id == Contact.id)
        .filter(
            Company.name.ilike(f"%{query}%") |
            Contact.name.ilike(f"%{query}%")
        )
        .limit(10)
        .all()
    )

    if not results:
        return {"found": False, "message": f"No leads found for '{query}'"}

    leads = []
    for lead in results:
        leads.append({
            "lead_id":      lead.id,
            "contact_name": lead.contact.name,
            "company_name": lead.company.name,
            "status":       lead.status,
            "source":       lead.source,
            "owner":        lead.owner,
            "created_at":   str(lead.created_at),
        })

    return {"found": True, "count": len(leads), "leads": leads}