import json
from sqlalchemy.orm import Session
from app.tools.report_tools import pipeline_report
from app.llm.openai_client import chat_with_gpt


def generate_manager_summary(db: Session):
    """
    Builds a short manager-facing summary from the pipeline report using the LLM.
    """

    report = pipeline_report(db)

    prompt = (
        "Here is the current sales pipeline report in JSON:\n"
        f"{json.dumps(report, ensure_ascii=False)}\n\n"
        "Write a short summary (3-5 sentences) for a sales manager highlighting "
        "the pipeline health, the strongest/weakest stages, and total pipeline value."
    )

    summary = chat_with_gpt(prompt)

    return {
        "report":  report,
        "summary": summary,
    }
