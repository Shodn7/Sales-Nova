from fastapi import APIRouter
from pydantic import BaseModel
from app.agents.graph import run_agent

router = APIRouter()


class ChatRequest(BaseModel):
    message: str


class ChatResponse(BaseModel):
    status: str
    result: dict


@router.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest):
    """
    Receives a user message, runs it through AGENT-08 pipeline,
    and returns the result or a pending action.

    Examples:
    - {"message": "Add Sara from TechCorp, budget 20k"} → create lead
    - {"message": "Find leads from Acme"} → search result
    - {"message": "Show sales report"} → dashboard metrics
    """
    result = run_agent(request.message)

    if result.get("status") == "clarification_needed":
        return ChatResponse(status="pending", result=result)

    if result.get("status") == "validation_error":
        return ChatResponse(status="validation_error", result=result)

    return ChatResponse(status="ok", result=result)
