from typing import TypedDict, Optional
from langgraph.graph import StateGraph, END

from app.agents.intent import detect_intent
from app.agents.extract import extract_entities
from app.agents.match import match_or_create_lead
from app.validation.validate import validate_entities
from app.agents.router import route_action
from app.tools.rag_tools import search_knowledge
from app.db.database import SessionLocal


# --- State ---
class AgentState(TypedDict):
    user_input:   str
    intent:       Optional[str]
    entities:     Optional[dict]
    match_result: Optional[dict]
    validation:   Optional[dict]
    rag_context:  Optional[str]
    approval:     Optional[dict]
    result:       Optional[dict]
    error:        Optional[str]


# --- Nodes ---
def intake_node(state: AgentState) -> AgentState:
    state["intent"] = detect_intent(state["user_input"])
    return state


def extract_node(state: AgentState) -> AgentState:
    state["entities"] = extract_entities(state["user_input"])
    return state


def search_node(state: AgentState) -> AgentState:
    intent = state.get("intent")

    if intent in ("activity", "email", "report", "task"):
        state["match_result"] = None
        return state

    db = SessionLocal()
    try:
        state["match_result"] = match_or_create_lead(state["entities"], db)
    finally:
        db.close()
    return state


def validation_node(state: AgentState) -> AgentState:
    current_stage = None
    if state.get("match_result") and state["match_result"].get("lead"):
        current_stage = state["match_result"]["lead"].get("status")
    state["validation"] = validate_entities(state["entities"], current_stage)
    return state


def rag_node(state: AgentState) -> AgentState:
    query = state.get("user_input", "")
    state["rag_context"] = search_knowledge(query, k=2)
    return state


def clarify_node(state: AgentState) -> AgentState:
    if state["match_result"].get("status") == "clarification_needed":
        state["result"] = {
            "status": "clarification_needed",
            "message": state["match_result"]["message"],
        }
    return state


def approval_node(state: AgentState) -> AgentState:
    entities = state["entities"]
    proposed = {
        "contact":     entities.get("contact", "Unknown"),
        "company":     entities.get("company", "Unknown"),
        "stage":       entities.get("stage", "new"),
        "budget":      entities.get("budget"),
        "next_action": entities.get("next_action"),
    }
    state["approval"] = {"approved": True, "changes": proposed}
    return state


def commit_node(state: AgentState) -> AgentState:
    if state.get("approval") and not state["approval"]["approved"]:
        state["result"] = {"status": "rejected", "message": "Changes rejected by user."}
        return state

    match_result = state.get("match_result")
    if state.get("intent") == "create" and match_result and ("created" in match_result or match_result.get("status") == "found"):
        state["result"] = match_result
        return state

    db = SessionLocal()
    try:
        state["result"] = route_action(state["intent"], state["entities"], db)
    finally:
        db.close()
    return state


# --- Routing ---
def route_after_validation(state: AgentState) -> str:
    if not state["validation"]["valid"]:
        return "error"
    match_result = state.get("match_result") or {}
    if match_result.get("status") == "clarification_needed":
        return "clarify"
    return "rag"


def route_after_search(state: AgentState) -> str:
    intent = state.get("intent")

    if intent in ("search", "report", "history", "activity", "email"):
        return "commit"

    return "validation"


# --- Build Graph ---
def build_graph():
    graph = StateGraph(AgentState)

    graph.add_node("intake",     intake_node)
    graph.add_node("extract",    extract_node)
    graph.add_node("search",     search_node)
    graph.add_node("validation", validation_node)
    graph.add_node("rag",        rag_node)
    graph.add_node("clarify",    clarify_node)
    graph.add_node("approval",   approval_node)
    graph.add_node("commit",     commit_node)

    graph.set_entry_point("intake")
    graph.add_edge("intake",  "extract")
    graph.add_edge("extract", "search")

    graph.add_conditional_edges("search", route_after_search, {
        "commit":     "commit",
        "validation": "validation",
    })

    graph.add_conditional_edges("validation", route_after_validation, {
        "error":   END,
        "clarify": "clarify",
        "rag":     "rag",
    })

    graph.add_edge("rag",     "approval")
    graph.add_edge("approval", "commit")
    graph.add_edge("clarify",  END)
    graph.add_edge("commit",   END)

    return graph.compile()


app = build_graph()


def run_agent(user_input: str) -> dict:
    state = app.invoke({"user_input": user_input})
    if state.get("validation") and not state["validation"]["valid"]:
        return {"status": "validation_error", "errors": state["validation"]["errors"]}
    return state.get("result", {"status": "no_result"})
