import json
import re
from datetime import date, timedelta
from app.llm.openai_client import chat_with_gpt


BASE_ENTITIES = {
    "lead_id": None,
    "deal_id": None,
    "company": None,
    "contact": None,
    "interest": None,
    "budget": None,
    "stage": None,
    "next_action": None,
    "activity_type": None,
    "due_date": None,
    "task_title": None,
}


def extract_entities(user_input: str) -> dict:
    text = user_input.strip()
    lower = text.lower()

    # Fast rule for: create task for lead 100026 due 2026-07-01 [optional title]
    task_match = re.search(
        r"(?:create|add)\s+task(?:\s+(?P<title>.+?))?\s+for\s+lead\s+(?P<lead_id>\d+)\s+due\s+(?P<due_date>\d{4}-\d{2}-\d{2})",
        lower,
    )
    if task_match:
        return {
            **BASE_ENTITIES,
            "lead_id":    int(task_match.group("lead_id")),
            "due_date":   task_match.group("due_date"),
            "task_title": task_match.group("title").strip() if task_match.group("title") else None,
        }

    # Fast rule for: move deal 100025 to negotiation / update deal 100025 to negotiation
    deal_match = re.search(
        r"(?:move|update|change)\s+deal\s+(?P<deal_id>\d+)\s+to\s+(?P<stage>[a-zA-Z_ -]+)$",
        lower,
    )
    if deal_match:
        return {
            **BASE_ENTITIES,
            "deal_id": int(deal_match.group("deal_id")),
            "stage":   deal_match.group("stage").strip(),
        }
    # Fast rule for: update deal 100025 value 70000
    deal_value_match = re.search(
        r"(?:update|change|modify)\s+deal\s+(?P<deal_id>\d+)\s+value\s+(?P<value>\d+)",
        lower,
    )
    if deal_value_match:
        return {
            **BASE_ENTITIES,
            "deal_id": int(deal_value_match.group("deal_id")),
            "budget": int(deal_value_match.group("value")),
        }
    
    # Fast rule for: update lead 100026 to qualified
    lead_id_match = re.search(r"lead\s+(\d+)", lower)
    stage_match = re.search(r"\bto\s+([a-zA-Z_ -]+)$", lower)

    if lower.startswith(("update lead", "move lead", "change lead")) and lead_id_match:
        return {
            **BASE_ENTITIES,
            "lead_id": int(lead_id_match.group(1)),
            "stage":   stage_match.group(1).strip() if stage_match else None,
        }

    today = date.today().isoformat()

    prompt = f"""Today's date is {today}.

Extract CRM entities from the following message and return a JSON object with these fields:
- lead_id
- company
- contact
- interest
- budget
- stage
- next_action
- activity_type
- due_date
- task_title

Rules:
- Return only valid JSON, no extra text.
- If a field is not mentioned, set its value to null.
- For update messages like "update X at Y to qualified", X is contact, Y is company, and qualified is stage.
- For "update lead 100026 to qualified", lead_id is 100026 and stage is qualified.
- due_date is for follow-up tasks. Resolve any relative date ("tomorrow", "next Monday", "in 3 days", "end of the month")
  to an absolute date in YYYY-MM-DD format, using today's date above as the reference point.
- task_title is the short description of the task, if mentioned (e.g. "send proposal"). Otherwise null.

Examples:
Message: "Add Sara from TechCorp, interested in AI training, budget 15000, schedule a demo"
Output: {{"lead_id": null, "company": "TechCorp", "contact": "Sara", "interest": "AI training", "budget": 15000, "stage": null, "next_action": "schedule a demo", "activity_type": null, "due_date": null, "task_title": null}}

Message: "Log a call with Ahmed at GlobalBank, deal is in negotiation"
Output: {{"lead_id": null, "company": "GlobalBank", "contact": "Ahmed", "interest": null, "budget": null, "stage": "negotiation", "next_action": null, "activity_type": "call", "due_date": null, "task_title": null}}

Message: "New lead from Riyadh Tech, contact is Mona, around 50k budget"
Output: {{"lead_id": null, "company": "Riyadh Tech", "contact": "Mona", "interest": null, "budget": 50000, "stage": null, "next_action": null, "activity_type": null, "due_date": null, "task_title": null}}

Message: "update shahad_final_2026_test_999999 at future_company_999999 to qualified"
Output: {{"lead_id": null, "company": "future_company_999999", "contact": "shahad_final_2026_test_999999", "interest": null, "budget": null, "stage": "qualified", "next_action": null, "activity_type": null, "due_date": null, "task_title": null}}

Message: "update lead 100026 to qualified"
Output: {{"lead_id": 100026, "company": null, "contact": null, "interest": null, "budget": null, "stage": "qualified", "next_action": null, "activity_type": null, "due_date": null, "task_title": null}}

Message: "create task for lead 100026 due tomorrow"
Output: {{"lead_id": 100026, "company": null, "contact": null, "interest": null, "budget": null, "stage": null, "next_action": null, "activity_type": null, "due_date": "{(date.today() + timedelta(days=1)).isoformat()}", "task_title": null}}

Message: "{user_input}"
"""
    result = chat_with_gpt(prompt).strip()
    result = result.replace("```json", "").replace("```", "").strip()
    return {**BASE_ENTITIES, **json.loads(result)}
