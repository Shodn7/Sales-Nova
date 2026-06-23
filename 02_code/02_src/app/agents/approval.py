from app.workflow.approval import request_approval
from app.tools.create_lead import create_lead


def approval_before_write(entities: dict, db) -> dict:
    """
    Show proposed lead data to user before writing to DB.
    Only writes if user approves.
    """
    proposed = {
        "contact":     entities.get("contact", "Unknown"),
        "company":     entities.get("company", "Unknown"),
        "stage":       entities.get("stage", "new"),
        "budget":      entities.get("budget"),
        "next_action": entities.get("next_action"),
    }

    result = request_approval(proposed)

    if not result["approved"]:
        return {"status": "rejected", "message": "User rejected the changes. Nothing was written to DB."}

    data = {
        "contact_name": proposed["contact"],
        "company_name": proposed["company"],
        "status":       proposed["stage"],
        "source":       "agent",
        "owner":        "unassigned",
        "deal_value":   proposed["budget"],
        "note":         proposed["next_action"],
    }

    return create_lead(data, db)
