from app.memory.state import SessionState
from app.llm.openai_client import chat_with_gpt


class ConversationContextManager:
    def __init__(self):
        self.session = SessionState()
        self.history: list[dict] = []

    def add_message(self, role: str, content: str):
        self.history.append({"role": role, "content": content})

    def resolve(self, user_input: str) -> str:
        """
        Resolve follow-up messages using current_lead context.
        e.g. 'move him to qualified' → resolved with current lead name.
        """
        if not self.session.current_lead:
            return user_input

        lead = self.session.current_lead
        context = (
            f"Current lead in context: {lead.get('contact')} from {lead.get('company')} "
            f"(status: {lead.get('status', 'unknown')})."
        )

        prompt = (
            f"{context}\n"
            f"The user said: \"{user_input}\"\n"
            f"Rewrite this as a full clear instruction using the lead's name and company. "
            f"Return only the rewritten instruction, nothing else."
        )

        return chat_with_gpt(prompt)

    def set_lead(self, lead: dict):
        self.session.set_lead(lead)

    def get_lead(self) -> dict:
        return self.session.current_lead

    def clear(self):
        self.session.clear()
        self.history = []
