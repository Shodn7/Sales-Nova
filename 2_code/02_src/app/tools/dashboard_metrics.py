from sqlalchemy.orm import Session
from app.db.models import Lead, Deal, Activity, Task


def get_dashboard_metrics(db: Session):
    """
    Returns pipeline summary and key sales metrics.
    """

    # Lead counts by status
    total_leads      = db.query(Lead).count()
    new_leads        = db.query(Lead).filter(Lead.status == "new").count()
    qualified_leads  = db.query(Lead).filter(Lead.status == "qualified").count()
    proposal_leads   = db.query(Lead).filter(Lead.status == "proposal").count()
    negotiation_leads= db.query(Lead).filter(Lead.status == "negotiation").count()
    won_leads        = db.query(Lead).filter(Lead.status == "won").count()
    lost_leads       = db.query(Lead).filter(Lead.status == "lost").count()

    # Deal metrics
    all_deals        = db.query(Deal).all()
    total_pipeline   = sum(d.value for d in all_deals if d.stage == "open")
    total_won_value  = sum(d.value for d in all_deals if d.stage == "won")
    total_lost_value = sum(d.value for d in all_deals if d.stage == "lost")

    # Conversion rate
    conversion_rate = round((won_leads / total_leads) * 100, 2) if total_leads > 0 else 0

    # Open tasks
    open_tasks = db.query(Task).filter(Task.status == "open").count()

    # Total activities
    total_activities = db.query(Activity).count()

    return {
        "total_leads":       total_leads,
        "by_status": {
            "new":         new_leads,
            "qualified":   qualified_leads,
            "proposal":    proposal_leads,
            "negotiation": negotiation_leads,
            "won":         won_leads,
            "lost":        lost_leads,
        },
        "deals": {
            "total_pipeline_value": round(total_pipeline, 2),
            "total_won_value":      round(total_won_value, 2),
            "total_lost_value":     round(total_lost_value, 2),
        },
        "conversion_rate_percent": conversion_rate,
        "open_tasks":              open_tasks,
        "total_activities":        total_activities,
    }