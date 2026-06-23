from app.tools.create_lead import create_lead
from app.tools.search_lead import search_lead
from app.tools.deal_tools import update_deal
from app.tools.activity_tools import log_activity
from app.tools.lead_history import get_lead_history
from app.tools.dashboard_metrics import get_dashboard_metrics

TOOL_REGISTRY = {
    "create":  create_lead,
    "search":  search_lead,
    "update":  update_deal,
    "email":   log_activity,
    "history": get_lead_history,
    "report":  get_dashboard_metrics,
}


def get_tool(intent: str):
    """Return the tool function for a given intent, or None if not found."""
    return TOOL_REGISTRY.get(intent)


def list_tools():
    """Return all registered intent → tool mappings."""
    return {intent: fn.__name__ for intent, fn in TOOL_REGISTRY.items()}
