"""
REPORT-01 to REPORT-04: Reporting Tools Tests
Verifies pipeline report, funnel metrics, dashboard metrics, and manager summary.
"""

from app.db.database import SessionLocal
from app.tools.report_tools import (
    pipeline_report,
    funnel_metrics,
    dashboard_metrics,
    conversion_rate,
    won_lost_deals,
    monthly_performance_summary,
    owner_performance,
    stale_deals,
    sales_velocity,
    lead_source_performance,
)
from app.agents.manager_summary import generate_manager_summary

EXPECTED_STAGES = {"new", "qualified", "proposal", "negotiation", "won", "lost"}


def test_report01_pipeline_report():
    db = SessionLocal()
    try:
        result = pipeline_report(db)
        assert "pipeline_by_stage" in result
        assert "total_pipeline_value" in result

        stages = result["pipeline_by_stage"]
        assert {s["stage"] for s in stages} == EXPECTED_STAGES
        for stage in stages:
            assert "lead_count" in stage
            assert "pipeline_value" in stage
            assert stage["lead_count"] >= 0
            assert stage["pipeline_value"] >= 0

        assert result["total_pipeline_value"] >= 0
        print(f"[PASS] REPORT-01 pipeline_report — total={result['total_pipeline_value']}")
    finally:
        db.close()


def test_report02_funnel_metrics():
    db = SessionLocal()
    try:
        result = funnel_metrics(db)
        assert "total_leads" in result
        assert "qualified_rate" in result
        assert "won_rate" in result
        assert "proposal_to_qualified_rate" in result

        assert result["total_leads"] >= 0
        assert 0 <= result["qualified_rate"] <= 1
        assert 0 <= result["won_rate"] <= 1
        assert result["proposal_to_qualified_rate"] >= 0
        print(f"[PASS] REPORT-02 funnel_metrics — qualified_rate={result['qualified_rate']}")
    finally:
        db.close()


def test_report03_dashboard_metrics():
    db = SessionLocal()
    try:
        result = dashboard_metrics(db)
        assert "lead_count_chart" in result
        assert "pipeline_value_chart" in result
        assert "total_pipeline_value" in result

        for chart_key in ("lead_count_chart", "pipeline_value_chart"):
            chart = result[chart_key]
            assert "labels" in chart and "values" in chart
            assert len(chart["labels"]) == len(chart["values"])
            assert set(chart["labels"]) == EXPECTED_STAGES

        print(f"[PASS] REPORT-03 dashboard_metrics — total={result['total_pipeline_value']}")
    finally:
        db.close()


def test_report04_manager_summary():
    db = SessionLocal()
    try:
        result = generate_manager_summary(db)
        assert "report" in result
        assert "summary" in result
        assert isinstance(result["summary"], str)
        assert len(result["summary"]) > 0
        print(f"[PASS] REPORT-04 manager_summary — summary length={len(result['summary'])}")
    finally:
        db.close()


def test_rep05_conversion_rate():
    db = SessionLocal()
    try:
        result = conversion_rate(db)
        assert "won_count" in result
        assert "lost_count" in result
        assert "closed_count" in result
        assert "conversion_rate" in result

        assert result["closed_count"] == result["won_count"] + result["lost_count"]
        assert 0 <= result["conversion_rate"] <= 1
        print(f"[PASS] REP-05 conversion_rate — rate={result['conversion_rate']}")
    finally:
        db.close()


def test_rep07_won_lost_deals():
    db = SessionLocal()
    try:
        result = won_lost_deals(db)
        assert "won" in result
        assert "lost" in result

        for key in ("won", "lost"):
            assert "count" in result[key]
            assert "value" in result[key]
            assert result[key]["count"] >= 0
            assert result[key]["value"] >= 0
        print(f"[PASS] REP-07 won_lost_deals — won={result['won']}, lost={result['lost']}")
    finally:
        db.close()


def test_rep08_monthly_performance_summary():
    db = SessionLocal()
    try:
        result = monthly_performance_summary(db)
        assert "monthly_summary" in result

        months = result["monthly_summary"]
        assert len(months) > 0
        for entry in months:
            assert "month" in entry
            assert "new_leads" in entry
            assert "won_value" in entry
            assert entry["new_leads"] >= 0
            assert entry["won_value"] >= 0

        month_labels = [m["month"] for m in months]
        assert month_labels == sorted(month_labels)
        print(f"[PASS] REP-08 monthly_performance_summary — {len(months)} months")
    finally:
        db.close()


def test_owner_performance():
    db = SessionLocal()
    try:
        result = owner_performance(db)
        assert "owner_performance" in result

        rows = result["owner_performance"]
        assert len(rows) > 0
        for row in rows:
            assert "owner" in row
            assert "total_leads" in row
            assert "won_count" in row
            assert "lost_count" in row
            assert "won_value" in row
            assert "win_rate" in row
            assert 0 <= row["win_rate"] <= 1

        values = [row["won_value"] for row in rows]
        assert values == sorted(values, reverse=True)
        print(f"[PASS] owner_performance — {len(rows)} owners")
    finally:
        db.close()


def test_stale_deals():
    db = SessionLocal()
    try:
        result = stale_deals(db)
        assert "stale_deal_count" in result
        assert "stale_deals" in result
        assert result["stale_deal_count"] == len(result["stale_deals"])

        for deal in result["stale_deals"]:
            assert "deal_id" in deal
            assert "owner" in deal
            assert "value" in deal
            assert "expected_close_date" in deal
            assert "days_overdue" in deal
            assert deal["days_overdue"] > 0
        print(f"[PASS] stale_deals — {result['stale_deal_count']} overdue deals")
    finally:
        db.close()


def test_sales_velocity():
    db = SessionLocal()
    try:
        result = sales_velocity(db)
        assert "won" in result
        assert "lost" in result

        for key in ("won", "lost"):
            assert "count" in result[key]
            assert "avg_days" in result[key]
            assert "median_days" in result[key]
            assert result[key]["count"] >= 0
            assert result[key]["avg_days"] >= 0
            assert result[key]["median_days"] >= 0
        print(f"[PASS] sales_velocity — won={result['won']}, lost={result['lost']}")
    finally:
        db.close()


def test_lead_source_performance():
    db = SessionLocal()
    try:
        result = lead_source_performance(db)
        assert "lead_source_performance" in result

        rows = result["lead_source_performance"]
        assert len(rows) > 0
        for row in rows:
            assert "source" in row
            assert "total_leads" in row
            assert "won_count" in row
            assert "won_value" in row
            assert "conversion_rate" in row
            assert 0 <= row["conversion_rate"] <= 1

        values = [row["won_value"] for row in rows]
        assert values == sorted(values, reverse=True)
        print(f"[PASS] lead_source_performance — {len(rows)} sources")
    finally:
        db.close()
