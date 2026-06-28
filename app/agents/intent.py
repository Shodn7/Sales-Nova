from app.llm.openai_client import chat_with_gpt

VALID_INTENTS = {
    "create",
    "update",
    "search",
    "report",
    "email",
    "activity",
    "history",
    "task",
    "unknown",
}


def detect_intent(user_input: str) -> str:
    text = user_input.lower().strip()

    # ── Report/dashboard/pipeline check (must run before general read-only) ──
    if "report" in text or "pipeline" in text or "dashboard" in text:
        print("INTENT RESULT: report")
        return "report"

    # ── Read-only patterns (MUST run before any write-detection rules) ──
    # Any query that reads/inspects/reviews data — never write
    if any(text.startswith(w) for w in [
        "review", "show", "list", "tell", "what", "who", "how",
        "which", "describe", "summarize", "summarise", "display",
        "fetch", "get", "retrieve", "look", "check", "inspect",
        "view", "pull", "read", "give me", "can you",
    ]):
        return "search"

    # Review/show combined with nouns → search
    if any(phrase in text for phrase in [
        "review lead", "review deal", "review the", "review my", "review our",
        "show lead", "show deal", "show me", "show the",
        "list lead", "list deal", "list all", "list the",
        "what is", "what are", "what's", "who is",
        "how many", "how much", "how do",
        "look up", "lookup", "check on", "check the",
    ]):
        return "search"

    # Fast deterministic rules before LLM
    if text.startswith(("create task", "add task")):
        print("INTENT RESULT: task")
        return "task"

    if any(phrase in text for phrase in [
        "log a call",
        "call with lead",
        "meeting with lead",
        "log activity",
        "activity for lead",
        "note for lead",
        "add note",
    ]):
        print("INTENT RESULT: activity")
        return "activity"

    if text.startswith("email ") or "send email" in text or "follow-up email" in text:
        print("INTENT RESULT: email")
        return "email"

    if "history" in text or "lead history" in text:
        print("INTENT RESULT: history")
        return "history"

    if text.startswith("add ") or "new lead" in text or "create lead" in text:
        print("INTENT RESULT: create")
        return "create"

    if text.startswith("update ") or text.startswith("move ") or "change stage" in text:
        print("INTENT RESULT: update")
        return "update"

    if text.startswith("find ") or text.startswith("show lead") or text.startswith("search "):
        print("INTENT RESULT: search")
        return "search"

    if "report" in text or "pipeline" in text or "dashboard" in text:
        print("INTENT RESULT: report")
        return "report"

    prompt = f"""Classify the following user message into exactly one of these intents:
create, update, search, report, email, activity, history, task, unknown

Rules:
- Reply with only the intent word, nothing else.
- Use activity for logging calls, meetings, notes, or interactions.
- Use email only for email drafting/sending/logging.
- Use task for creating follow-up tasks/reminders.
- If unsure, reply with: unknown

Examples:
User: "Add a new lead, Sara from TechCorp, budget 20k" → create
User: "Find all leads from Acme" → search
User: "Move Sara's deal to negotiation stage" → update
User: "Send a follow-up email to the client" → email
User: "Log a call with lead 100026 about qualification discussion" → activity
User: "Add a meeting note for lead 100026" → activity
User: "Show history for lead 100026" → history
User: "Create task for lead 100026 due 2026-07-01" → task
User: "Show me this month's pipeline report" → report
User: "What do you think about the weather?" → unknown

User message: "{user_input}"
"""
    result = chat_with_gpt(prompt).strip().lower()
    print("INTENT RESULT:", result)

    return result if result in VALID_INTENTS else "unknown"
