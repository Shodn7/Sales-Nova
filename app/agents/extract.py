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

Message: "{user_input}"
"""
    result = chat_with_gpt(prompt).strip()
    result = result.replace("```json", "").replace("```", "").strip()
    return json.loads(result)
