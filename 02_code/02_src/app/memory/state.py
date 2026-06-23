from typing import Optional


class SessionState:
    def __init__(self):
        self.current_lead: Optional[dict] = None
        self.pending_update: Optional[dict] = None
        self.approval_state: Optional[dict] = None
        self.current_report_request: Optional[str] = None

    def set_lead(self, lead: dict):
        self.current_lead = lead

    def set_pending_update(self, update: dict):
        self.pending_update = update

    def set_approval_state(self, state: dict):
        self.approval_state = state

    def set_report_request(self, request: str):
        self.current_report_request = request

    def clear(self):
        self.current_lead = None
        self.pending_update = None
        self.approval_state = None
        self.current_report_request = None

    def to_dict(self) -> dict:
        return {
            "current_lead":           self.current_lead,
            "pending_update":         self.pending_update,
            "approval_state":         self.approval_state,
            "current_report_request": self.current_report_request,
        }
