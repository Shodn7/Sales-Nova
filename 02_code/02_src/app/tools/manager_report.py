"""
Manager briefing report.

Gathers pipeline, funnel, owner-performance and stale-deal data from report_tools,
formats a readable report, and asks the LLM for a short executive summary. The
report text can be shown in chat and/or emailed via app.tools.email_tool.
"""

from __future__ import annotations

from datetime import date

from langchain_openai import ChatOpenAI

from app.db.database import SessionLocal
from app.tools.report_tools import (
    pipeline_report,
    funnel_metrics,
    owner_performance,
    stale_deals,
)


def gather_report_data() -> dict:
    """Pull all the raw numbers for the manager report in one DB session."""
    db = SessionLocal()
    try:
        return {
            "pipeline": pipeline_report(db),
            "funnel":   funnel_metrics(db),
            "owners":   owner_performance(db)["owner_performance"],
            "stale":    stale_deals(db),
        }
    finally:
        db.close()


def generate_ai_summary(data: dict, llm: ChatOpenAI | None = None) -> str:
    """Ask the LLM for a short executive summary of the report data."""
    llm = llm or ChatOpenAI(model="gpt-4o-mini", temperature=0.3)

    funnel = data["funnel"]
    pipeline = data["pipeline"]
    top_owners = data["owners"][:3]
    stale_count = data["stale"]["stale_deal_count"]

    prompt = (
        "You are a sales operations analyst. Write a concise executive summary "
        "(3-4 sentences) for a sales manager based on these figures. Be specific, "
        "use the numbers, and end with one clear recommended action.\n\n"
        f"Total leads: {funnel['total_leads']:,}\n"
        f"Total open pipeline value: ${pipeline['total_pipeline_value']:,.0f}\n"
        f"Qualified rate: {funnel['qualified_rate']*100:.1f}%\n"
        f"Won rate: {funnel['won_rate']*100:.1f}%\n"
        f"Top owners by won value: "
        + "; ".join(f"{o['owner']} (${o['won_value']:,.0f}, win rate {o['win_rate']*100:.0f}%)" for o in top_owners)
        + f"\nStale/overdue open deals: {stale_count}\n"
    )
    return llm.invoke(prompt).content.strip()


def build_manager_report(include_ai_summary: bool = True) -> dict:
    """
    Build the full manager report.

    Returns {"subject": str, "body": str, "data": dict}.
    `body` is plain text suitable for both chat display and email.
    """
    data = gather_report_data()

    pipeline = data["pipeline"]
    funnel = data["funnel"]
    owners = data["owners"][:5]
    stale = data["stale"]

    today = date.today().isoformat()
    lines = [
        f"SalesNova — Manager Briefing ({today})",
        "=" * 44,
        "",
        "PIPELINE SUMMARY",
        f"  Total leads:           {funnel['total_leads']:,}",
        f"  Open pipeline value:   ${pipeline['total_pipeline_value']:,.0f}",
        f"  Qualified rate:        {funnel['qualified_rate']*100:.1f}%",
        f"  Won rate:              {funnel['won_rate']*100:.1f}%",
        "",
        "  Leads by stage:",
    ]
    for s in pipeline["pipeline_by_stage"]:
        lines.append(f"    - {s['stage']:<12} {s['lead_count']:>6,} leads   (${s['pipeline_value']:,.0f})")

    lines += ["", "TOP PERFORMERS (by won value)"]
    for i, o in enumerate(owners, 1):
        lines.append(
            f"  {i}. {o['owner']:<18} ${o['won_value']:,.0f}  "
            f"(won {o['won_count']}, lost {o['lost_count']}, win rate {o['win_rate']*100:.0f}%)"
        )

    lines += ["", "DEALS AT RISK"]
    if stale["stale_deal_count"] == 0:
        lines.append("  None — no open deals are past their expected close date.")
    else:
        lines.append(f"  {stale['stale_deal_count']} open deal(s) past expected close date:")
        for d in stale["stale_deals"][:10]:
            lines.append(
                f"    - Deal {d['deal_id']} (owner {d['owner']}): "
                f"${d['value']:,.0f}, {d['days_overdue']} days overdue"
            )

    if include_ai_summary:
        try:
            summary = generate_ai_summary(data)
            lines += ["", "EXECUTIVE SUMMARY", "  " + summary.replace("\n", "\n  ")]
        except Exception:
            pass  # summary is a nice-to-have; never block the report on an LLM error

    return {
        "subject": f"SalesNova Manager Briefing — {today}",
        "body": "\n".join(lines),
        "data": data,
    }
