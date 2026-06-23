from app.tools.search_lead import search_lead
from app.tools.create_lead import create_lead
from app.llm.openai_client import chat_with_gpt


def match_or_create_lead(entities: dict, db):
    """
    Search for existing lead before creating.
    If multiple matches found, ask one clarification question.
    """
    contact = entities.get("contact") or ""
    company = entities.get("company") or ""

    query = contact or company
    if not query:
        return {"status": "error", "message": "No contact or company provided."}

    search_result = search_lead(query, db)

    # No match at all — create new lead
    if not search_result["found"]:
        data = {
            "contact_name": contact or "Unknown",
            "company_name": company or "Unknown",
            "status": entities.get("stage") or "new",
            "source": "agent",
            "owner": "unassigned",
            "deal_value": entities.get("budget"),
            "note": entities.get("next_action"),
        }
        return create_lead(data, db)

    # Filter matches to same company only (if company was provided)
    all_leads = search_result["leads"]
    if company:
        same_company = [
            l for l in all_leads
            if company.lower() in l["company_name"].lower()
        ]
    else:
        same_company = all_leads

    # No match in same company — safe to create
    if not same_company:
        data = {
            "contact_name": contact or "Unknown",
            "company_name": company or "Unknown",
            "status": entities.get("stage") or "new",
            "source": "agent",
            "owner": "unassigned",
            "deal_value": entities.get("budget"),
            "note": entities.get("next_action"),
        }
        return create_lead(data, db)

    # Exactly one match in same company — duplicate
    if len(same_company) == 1:
        lead = same_company[0]
        return {
            "status": "found",
            "created": False,
            "message": f"Lead already exists for {lead['contact_name']} at {lead['company_name']}",
            "lead_id": lead.get("lead_id") or lead.get("id"),
            "lead": lead,
        }

    # Multiple matches in same company — ask clarification
    leads_summary = "\n".join(
        f"- {l['contact_name']} at {l['company_name']} (status: {l['status']})"
        for l in same_company
    )

    question = chat_with_gpt(
        f"Multiple leads found for '{query}':\n{leads_summary}\n"
        f"Ask the user ONE short clarification question to identify the right lead.\n\n"
        f"Examples:\n"
        f"- Found: Sara at TechCorp (new), Sara at TechCorp (proposal) → Ask: 'Did you mean the active Sara lead or the proposal stage one?'\n"
        f"- Found: Ahmed (new), Ahmed (closed-won) → Ask: 'Is this Ahmed the active lead or the closed deal?'\n"
        f"- Found: Mona at Acme (proposal), Mona at Acme (negotiation) → Ask: 'Which Mona deal — proposal or negotiation stage?'"
    )

    return {
        "status": "clarification_needed",
        "message": question,
        "leads": same_company,
    }
