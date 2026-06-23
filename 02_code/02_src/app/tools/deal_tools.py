from sqlalchemy.orm import Session
from app.db.models import Deal
from datetime import date


def create_deal(data: dict, db: Session):
    """
    Creates a new deal linked to a lead.
    data = {
        "lead_id": int,
        "value": float,
        "stage": str (optional),
        "probability": float (optional),
        "expected_close_date": str (optional) "YYYY-MM-DD",
    }
    """

    close_date = None
    if data.get("expected_close_date"):
        close_date = date.fromisoformat(data["expected_close_date"])

    deal = Deal(
        lead_id=data["lead_id"],
        value=data["value"],
        stage=data.get("stage", "open"),
        probability=data.get("probability", 0.2),
        expected_close_date=close_date,
    )
    db.add(deal)
    db.commit()
    db.refresh(deal)

    return {
        "created": True,
        "deal_id": deal.id,
        "lead_id": deal.lead_id,
        "value":   deal.value,
        "stage":   deal.stage,
    }


def update_deal(deal_id: int, data: dict, db: Session):
    """
    Updates an existing deal.
    data = {
        "value": float (optional),
        "stage": str (optional),
        "probability": float (optional),
        "expected_close_date": str (optional),
    }
    """

    deal = db.query(Deal).filter(Deal.id == deal_id).first()

    if not deal:
        return {"updated": False, "message": f"Deal {deal_id} not found"}

    if data.get("value"):
        deal.value = data["value"]
    if data.get("stage"):
        deal.stage = data["stage"]
    if data.get("probability"):
        deal.probability = data["probability"]
    if data.get("expected_close_date"):
        deal.expected_close_date = date.fromisoformat(data["expected_close_date"])

    db.commit()

    return {
        "updated":  True,
        "deal_id":  deal.id,
        "value":    deal.value,
        "stage":    deal.stage,
    }