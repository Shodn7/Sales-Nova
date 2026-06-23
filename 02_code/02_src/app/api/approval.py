from fastapi import APIRouter
from pydantic import BaseModel
from app.tools.create_lead import create_lead
from app.db.database import SessionLocal

router = APIRouter()


class ApprovalRequest(BaseModel):
    approved: bool
    contact: str
    company: str
    stage: str = "new"
    budget: float = None
    next_action: str = None


class ApprovalResponse(BaseModel):
    status: str
    result: dict


@router.post("/approval", response_model=ApprovalResponse)
def handle_approval(request: ApprovalRequest):
    """
    Handles the approve/reject decision for a pending CRM action.

    Examples:
    - {"approved": true, "contact": "Sara", "company": "TechCorp"} → writes lead to DB
    - {"approved": false, "contact": "Sara", "company": "TechCorp"} → rejects, nothing written
    """
    if not request.approved:
        return ApprovalResponse(
            status="rejected",
            result={"message": "User rejected the changes. Nothing was written to DB."}
        )

    db = SessionLocal()
    try:
        result = create_lead({
            "contact_name": request.contact,
            "company_name": request.company,
            "status":       request.stage,
            "source":       "api",
            "owner":        "unassigned",
            "deal_value":   request.budget,
            "note":         request.next_action,
        }, db)
    finally:
        db.close()

    return ApprovalResponse(status="approved", result=result)
