from fastapi import FastAPI
from app.api.chat import router as chat_router
from app.api.approval import router as approval_router

app = FastAPI(
    title="SalesNova CRM API",
    description="AI-powered CRM assistant API — powered by AGENT-08 LangGraph pipeline",
    version="1.0.0",
)

app.include_router(chat_router, prefix="/api", tags=["Chat"])
app.include_router(approval_router, prefix="/api", tags=["Approval"])


@app.get("/")
def root():
    return {"message": "SalesNova CRM API is running"}
