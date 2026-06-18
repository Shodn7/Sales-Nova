import json
from app.llm.openai_client import chat_with_gpt

def extract_entities(user_input: str) -> dict:
    prompt = f"""Extract CRM entities from the following message and return a JSON object with these fields:
- company
- contact
- interest
- budget
- stage
- next_action
- activity_type

Rules:
- Return only valid JSON, no extra text.
- If a field is not mentioned, set its value to null.

Examples:
Message: "Add Sara from TechCorp, interested in AI training, budget 15000, schedule a demo"
Output: {{"company": "TechCorp", "contact": "Sara", "interest": "AI training", "budget": 15000, "stage": null, "next_action": "schedule a demo", "activity_type": null}}

Message: "Log a call with Ahmed at GlobalBank, deal is in negotiation"
Output: {{"company": "GlobalBank", "contact": "Ahmed", "interest": null, "budget": null, "stage": "negotiation", "next_action": null, "activity_type": "call"}}

Message: "New lead from Riyadh Tech, contact is Mona, around 50k budget"
Output: {{"company": "Riyadh Tech", "contact": "Mona", "interest": null, "budget": 50000, "stage": null, "next_action": null, "activity_type": null}}

Message: "{user_input}"
"""
    result = chat_with_gpt(prompt).strip()
    result = result.replace("```json", "").replace("```", "").strip()
    return json.loads(result)
