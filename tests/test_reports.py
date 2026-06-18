"""
REPORT-01 to REPORT-04: Reporting Tools Tests
Verifies pipeline report, funnel metrics, dashboard metrics, and manager summary.
"""

from app.db.database import SessionLocal
from app.tools.report_tools import pipeline_report, funnel_metrics, dashboard_metrics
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
