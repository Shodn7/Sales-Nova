from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import date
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


def conversion_rate(db: Session):
    """
    Returns the win rate among closed leads: won / (won + lost).
    Unlike funnel_metrics' won_rate (won / all leads), this only
    considers leads that have reached a final, closed stage.
    """

    stage_counts = (
        db.query(Lead.status, func.count(Lead.id))
        .group_by(Lead.status)
        .all()
    )
    counts_map = {status: count for status, count in stage_counts}

    won_count = counts_map.get("won", 0)
    lost_count = counts_map.get("lost", 0)
    closed_count = won_count + lost_count

    rate = round(won_count / closed_count, 4) if closed_count else 0.0

    return {
        "won_count":         won_count,
        "lost_count":        lost_count,
        "closed_count":      closed_count,
        "conversion_rate":   rate,
    }


def won_lost_deals(db: Session):
    """
    Counts and sums Deal records by stage (won/lost), directly from the deals table.
    """

    deal_counts = (
        db.query(Deal.stage, func.count(Deal.id), func.sum(Deal.value))
        .filter(Deal.stage.in_(["won", "lost"]))
        .group_by(Deal.stage)
        .all()
    )
    stats = {
        stage: {"count": count, "value": round(value or 0.0, 2)}
        for stage, count, value in deal_counts
    }

    return {
        "won":  stats.get("won",  {"count": 0, "value": 0.0}),
        "lost": stats.get("lost", {"count": 0, "value": 0.0}),
    }


def monthly_performance_summary(db: Session):
    """
    Returns new leads per month (by Lead.created_at) and won deal value
    per month (by Deal.expected_close_date).
    """

    month_lead = func.to_char(Lead.created_at, "YYYY-MM")
    leads_by_month = (
        db.query(month_lead, func.count(Lead.id))
        .group_by(month_lead)
        .order_by(month_lead)
        .all()
    )

    month_deal = func.to_char(Deal.expected_close_date, "YYYY-MM")
    won_by_month = (
        db.query(month_deal, func.sum(Deal.value))
        .filter(Deal.stage == "won")
        .group_by(month_deal)
        .order_by(month_deal)
        .all()
    )
    leads_map = {month: count for month, count in leads_by_month if month}
    won_map = {month: round(value or 0.0, 2) for month, value in won_by_month if month}

    all_months = sorted(set(leads_map) | set(won_map))
    months = [
        {
            "month":     month,
            "new_leads": leads_map.get(month, 0),
            "won_value": won_map.get(month, 0.0),
        }
        for month in all_months
    ]

    return {"monthly_summary": months}


def owner_performance(db: Session):
    """
    Returns per-owner performance: total leads, won/lost deal counts,
    won value, and win rate. Helps a manager see who is closing deals.
    """

    lead_counts = (
        db.query(Lead.owner, func.count(Lead.id))
        .group_by(Lead.owner)
        .all()
    )

    deal_stats = (
        db.query(Lead.owner, Deal.stage, func.count(Deal.id), func.sum(Deal.value))
        .join(Deal, Deal.lead_id == Lead.id)
        .filter(Deal.stage.in_(["won", "lost"]))
        .group_by(Lead.owner, Deal.stage)
        .all()
    )

    owners = {owner: {"total_leads": count, "won_count": 0, "lost_count": 0, "won_value": 0.0}
              for owner, count in lead_counts}

    for owner, stage, count, value in deal_stats:
        if owner not in owners:
            continue
        if stage == "won":
            owners[owner]["won_count"] = count
            owners[owner]["won_value"] = round(value or 0.0, 2)
        elif stage == "lost":
            owners[owner]["lost_count"] = count

    performance = []
    for owner, stats in owners.items():
        closed = stats["won_count"] + stats["lost_count"]
        win_rate = round(stats["won_count"] / closed, 4) if closed else 0.0
        performance.append({
            "owner":        owner,
            "total_leads":  stats["total_leads"],
            "won_count":    stats["won_count"],
            "lost_count":   stats["lost_count"],
            "won_value":    stats["won_value"],
            "win_rate":     win_rate,
        })

    performance.sort(key=lambda p: p["won_value"], reverse=True)

    return {"owner_performance": performance}


def stale_deals(db: Session):
    """
    Returns open deals whose expected_close_date has already passed —
    deals at risk that a manager should follow up on.
    """

    today = date.today()

    overdue = (
        db.query(Deal, Lead.owner)
        .join(Lead, Deal.lead_id == Lead.id)
        .filter(Deal.stage == "open", Deal.expected_close_date < today)
        .order_by(Deal.expected_close_date)
        .all()
    )

    deals = [
        {
            "deal_id":              deal.id,
            "lead_id":              deal.lead_id,
            "owner":                owner,
            "value":                deal.value,
            "expected_close_date":  deal.expected_close_date.isoformat(),
            "days_overdue":         (today - deal.expected_close_date).days,
        }
        for deal, owner in overdue
    ]

    return {
        "stale_deal_count": len(deals),
        "stale_deals":      deals,
    }


def sales_velocity(db: Session):
    """
    Returns average and median days from lead creation to deal close
    (won or lost), based on Lead.created_at -> Deal.expected_close_date.
    Note: expected_close_date is the planned close date, used here as the
    closest available proxy for actual close time since deals have no
    separate closed_at field.
    """

    closed_deals = (
        db.query(Lead.created_at, Deal.expected_close_date, Deal.stage)
        .join(Deal, Deal.lead_id == Lead.id)
        .filter(Deal.stage.in_(["won", "lost"]), Deal.expected_close_date.isnot(None))
        .all()
    )

    durations = {"won": [], "lost": []}
    for created_at, close_date, stage in closed_deals:
        days = (close_date - created_at.date()).days
        if days >= 0:
            durations[stage].append(days)

    def stats(days_list):
        if not days_list:
            return {"count": 0, "avg_days": 0.0, "median_days": 0.0}
        sorted_days = sorted(days_list)
        n = len(sorted_days)
        median = sorted_days[n // 2] if n % 2 else (sorted_days[n // 2 - 1] + sorted_days[n // 2]) / 2
        return {
            "count":        n,
            "avg_days":     round(sum(sorted_days) / n, 1),
            "median_days":  round(median, 1),
        }

    return {
        "won":  stats(durations["won"]),
        "lost": stats(durations["lost"]),
    }


def lead_source_performance(db: Session):
    """
    Returns lead count, won deal count, won value, and conversion rate
    per lead source (call, email, referral, etc.).
    """

    lead_counts = (
        db.query(Lead.source, func.count(Lead.id))
        .group_by(Lead.source)
        .all()
    )

    won_stats = (
        db.query(Lead.source, func.count(Deal.id), func.sum(Deal.value))
        .join(Deal, Deal.lead_id == Lead.id)
        .filter(Deal.stage == "won")
        .group_by(Lead.source)
        .all()
    )
    won_map = {source: (count, round(value or 0.0, 2)) for source, count, value in won_stats}

    sources = []
    for source, total_leads in lead_counts:
        won_count, won_value = won_map.get(source, (0, 0.0))
        sources.append({
            "source":           source,
            "total_leads":      total_leads,
            "won_count":        won_count,
            "won_value":        won_value,
            "conversion_rate":  round(won_count / total_leads, 4) if total_leads else 0.0,
        })

    sources.sort(key=lambda s: s["won_value"], reverse=True)

    return {"lead_source_performance": sources}
