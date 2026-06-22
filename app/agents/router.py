from app.tools.create_lead import create_lead, update_lead_status
from app.tools.search_lead import search_lead
from app.tools.lead_history import get_lead_history
from app.tools.activity_tools import log_activity
from app.tools.deal_tools import create_deal, update_deal
from app.tools.task_tools import create_task, update_task
from app.tools.dashboard_metrics import get_dashboard_metrics


def route_action(intent: str, entities: dict, db) -> dict:
    """
    Map validated intent + entities to the correct tool and arguments.

    Examples:
    - intent="create", entities={"contact": "Sara", "company": "TechCorp", "budget": 15000} → create_lead()
    - intent="search", entities={"company": "Acme"} → search_lead("Acme")
    - intent="update", entities={"deal_id": 5, "stage": "negotiation"} → update_deal(5, ...)
    """

    if intent == "create":
        return create_lead({
            "contact_name": entities.get("contact", "Unknown"),
            "company_name": entities.get("company", "Unknown"),
            "status":       entities.get("stage", "new"),
            "source":       entities.get("activity_type", "agent"),
            "owner":        "unassigned",
            "deal_value":   entities.get("budget"),
            "note":         entities.get("next_action"),
        }, db)

    elif intent == "search":
        query = entities.get("contact") or entities.get("company") or ""
        if not query:
            return {"error": "No contact or company provided for search."}
        return search_lead(query, db)

    elif intent == "update":
        lead_id = entities.get("lead_id")
        deal_id = entities.get("deal_id")

        if lead_id and entities.get("stage"):
            return update_lead_status(
                lead_id=int(lead_id),
                status=entities.get("stage"),
                db=db,
            )

        if deal_id:
            update_payload = {}

            if entities.get("stage"):
                update_payload["stage"] = entities.get("stage")

            if entities.get("budget") is not None:
                update_payload["value"] = entities.get("budget")

            return update_deal(int(deal_id), update_payload, db)

        return {"error": "No lead_id or deal_id provided for update."}

    elif intent == "task":
        lead_id = entities.get("lead_id")
        due_date = entities.get("due_date")
        if not lead_id or not due_date:
            return {"error": "Both lead_id and due_date are required to create a task."}

        return create_task({
            "lead_id":  int(lead_id),
            "title":    entities.get("task_title") or "Follow-up task",
            "due_date": due_date,
        }, db)

    elif intent == "report":
        return get_dashboard_metrics(db)
    
    elif intent == "activity":
        lead_id = entities.get("lead_id")
        if not lead_id:
            return {"error": "No lead_id provided for activity."}

        return log_activity({
            "lead_id": lead_id,
            "activity_type": entities.get("activity_type") or "note",
            "note": entities.get("next_action") or "Activity logged from chat.",
        }, db)
    
    elif intent == "email":
        return log_activity({
            "lead_id":       entities.get("lead_id"),
            "activity_type": "email",
            "note":          entities.get("next_action", "Email sent"),
        }, db)

    elif intent == "history":
        lead_id = entities.get("lead_id")
        if not lead_id:
            return {"error": "No lead_id provided for history."}
        return get_lead_history(lead_id, db)

    else:
        return {"error": f"Unknown intent: '{intent}'. No tool matched."}
