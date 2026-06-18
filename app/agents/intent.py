from app.llm.openai_client import chat_with_gpt

VALID_INTENTS = {"create", "update", "search", "report", "email", "unknown"}

def detect_intent(user_input: str) -> str:
    prompt = f"""Classify the following user message into exactly one of these intents:
create, update, search, report, email, unknown

Rules:
- Reply with only the intent word, nothing else.
- If unsure, reply with: unknown

Examples:
User: "Add a new lead, Sara from TechCorp, budget 20k" → create
User: "Find all leads from Acme" → search
User: "Move Sara's deal to negotiation stage" → update
User: "Send a follow-up email to the client" → email
User: "Show me this month's pipeline report" → report
User: "What do you think about the weather?" → unknown

User message: "{user_input}"
"""
    result = chat_with_gpt(prompt).strip().lower()
    return result if result in VALID_INTENTS else "unknown"
