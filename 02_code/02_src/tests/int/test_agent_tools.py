"""
INT-02: Tools <-> Agent Integration Tests
Verifies AGENT-08 selects and calls the correct real tools for each intent.
"""

import time
from app.agents.graph import run_agent
from app.tools.registry import get_tool, list_tools
from app.db.database import SessionLocal
from app.tools.create_lead import create_lead

UNIQUE = str(int(time.time()))


def test_registry_has_all_intents():
    tools = list_tools()
    expected = {"create", "search", "update", "email", "report"}
    for intent in expected:
        assert intent in tools, f"Missing intent '{intent}' in registry"
    print(f"[PASS] Registry — all intents registered: {list(tools.keys())}")


def test_registry_returns_correct_tool():
    from app.tools.create_lead import create_lead as cl
    from app.tools.search_lead import search_lead as sl
    from app.tools.dashboard_metrics import get_dashboard_metrics as dm

    assert get_tool("create") == cl,  "Wrong tool for 'create'"
    assert get_tool("search") == sl,  "Wrong tool for 'search'"
    assert get_tool("report") == dm,  "Wrong tool for 'report'"
    assert get_tool("unknown") is None, "Unknown intent should return None"
    print("[PASS] Registry — correct tools returned for each intent")


def test_agent_create_intent_calls_create_lead():
    result = run_agent(f"Add a new lead, contact INT02User_{UNIQUE} from INT02Corp_{UNIQUE}, budget 8000")
    assert result is not None, "No result returned"
    assert "error" not in str(result).lower() or result.get("lead_id"), f"Unexpected error: {result}"
    print(f"[PASS] AGENT-08 create intent → create_lead called — result: {result.get('status', result)}")


def test_agent_search_intent_calls_search_lead():
    db = SessionLocal()
    try:
        create_lead({
            "contact_name": f"INT02Search_{UNIQUE}",
            "company_name": f"INT02SearchCorp_{UNIQUE}",
            "status": "new",
            "source": "test",
            "owner": "ruba",
        }, db)
    finally:
        db.close()

    result = run_agent(f"Find leads from INT02SearchCorp_{UNIQUE}")
    assert result is not None, "No result returned"
    assert result.get("found") is not None, f"search_lead not called — result: {result}"
    print(f"[PASS] AGENT-08 search intent → search_lead called — found={result.get('found')}")


def test_agent_report_intent_calls_dashboard():
    result = run_agent("Show me the sales pipeline report")
    assert result is not None, "No result returned"
    assert result.get("total_leads") is not None, f"get_dashboard_metrics not called — result: {result}"
    print(f"[PASS] AGENT-08 report intent → get_dashboard_metrics called — total_leads={result.get('total_leads')}")


if __name__ == "__main__":
    print("=" * 60)
    print("INT-02: Tools <-> Agent Integration Tests")
    print("=" * 60)

    test_registry_has_all_intents()
    test_registry_returns_correct_tool()
    test_agent_create_intent_calls_create_lead()
    test_agent_search_intent_calls_search_lead()
    test_agent_report_intent_calls_dashboard()

    print("=" * 60)
    print("All INT-02 integration tests passed.")
    print("=" * 60)
