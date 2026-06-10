from app.llm.openai_client import chat_with_gpt

VALID_INTENTS = {"create", "update", "search", "report", "email", "unknown"}

def detect_intent(user_input: str) -> str:
    prompt = f"""Classify the following user message into exactly one of these intents:
create, update, search, report, email, unknown

Rules:
- Reply with only the intent word, nothing else.
- If unsure, reply with: unknown

User message: "{user_input}"
"""
    result = chat_with_gpt(prompt).strip().lower()
    return result if result in VALID_INTENTS else "unknown"
