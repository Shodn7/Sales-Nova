from sqlalchemy.orm import Session
from sqlalchemy import func
from app.db.models import Lead, Deal


def pipeline_report(db: Session):
    """
    Returns lead counts by stage and total pipeline value per stage.
    """

    STAGES = ["new", "qualified", "proposal", "negotiation", "won", "lost"]

    # Lead counts by stage
    stage_counts = (
        db.query(Lead.status, func.count(Lead.id))
        .group_by(Lead.status)
        .all()
    )
    counts_map = {status: count for status, count in stage_counts}

    # Open deal value per lead stage (join Deal → Lead)
    stage_values = (
        db.query(Lead.status, func.sum(Deal.value))
        .join(Deal, Deal.lead_id == Lead.id)
        .filter(Deal.stage == "open")
        .group_by(Lead.status)
        .all()
    )
    values_map = {status: round(total, 2) for status, total in stage_values if total}

    # Total pipeline value across all open deals
    total_pipeline = db.query(func.sum(Deal.value)).filter(Deal.stage == "open").scalar() or 0.0

    stages = []
    for stage in STAGES:
        stages.append({
            "stage":            stage,
            "lead_count":       counts_map.get(stage, 0),
            "pipeline_value":   values_map.get(stage, 0.0),
        })

    return {
        "pipeline_by_stage":        stages,
        "total_pipeline_value":     round(total_pipeline, 2),
    }


def funnel_metrics(db: Session):
    """
    Returns conversion rates across the lead funnel:
    qualified/total, won/total, proposal/qualified.
    """

    stage_counts = (
        db.query(Lead.status, func.count(Lead.id))
        .group_by(Lead.status)
        .all()
    )
    counts_map = {status: count for status, count in stage_counts}

    total_leads = sum(counts_map.values())
    qualified_count = counts_map.get("qualified", 0)
    proposal_count = counts_map.get("proposal", 0)
    won_count = counts_map.get("won", 0)

    def rate(numerator, denominator):
        return round(numerator / denominator, 4) if denominator else 0.0

    return {
        "total_leads":                  total_leads,
        "qualified_rate":                rate(qualified_count, total_leads),
        "won_rate":                      rate(won_count, total_leads),
        "proposal_to_qualified_rate":    rate(proposal_count, qualified_count),
    }


def dashboard_metrics(db: Session):
    """
    Returns chart-ready labels/values for Streamlit dashboards,
    built on top of pipeline_report data.
    """

    pipeline = pipeline_report(db)
    stages = pipeline["pipeline_by_stage"]

    return {
        "lead_count_chart": {
            "labels": [s["stage"] for s in stages],
            "values": [s["lead_count"] for s in stages],
        },
        "pipeline_value_chart": {
            "labels": [s["stage"] for s in stages],
            "values": [s["pipeline_value"] for s in stages],
        },
        "total_pipeline_value": pipeline["total_pipeline_value"],
    }
