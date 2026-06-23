"""
Safe, read-only text-to-SQL analytics tool.

Lets the CRM agent answer ad-hoc analytical questions ("which open deals are
overdue and worth more than 400K?") by generating a single PostgreSQL SELECT,
validating that it is strictly read-only, executing it, and returning the rows.

The agent does NOT get to run arbitrary SQL — generate_sql() output is passed
through is_safe_select() which rejects anything that isn't a single SELECT.
"""

from __future__ import annotations

import re

import pandas as pd
from langchain_openai import ChatOpenAI
from sqlalchemy import text

from app.db.database import engine


SCHEMA_DESCRIPTION = """
Tables (PostgreSQL):

companies(id, name, industry, created_at)
contacts(id, name, email, phone, company_id -> companies.id)
leads(id, company_id -> companies.id, contact_id -> contacts.id,
      status, source, owner, created_at)
    -- leads.status is one of: new, qualified, proposal, negotiation, won, lost
deals(id, lead_id -> leads.id, value, stage, probability, expected_close_date)
    -- deals.stage is one of: open, won, lost
    -- value is a number (USD). probability is 0.0-1.0.
activities(id, lead_id -> leads.id, deal_id -> deals.id, activity_type, note, created_at)
    -- activity_type is one of: call, email, meeting, note
tasks(id, lead_id -> leads.id, title, due_date, status)
    -- tasks.status is one of: open, done
stage_history(id, lead_id -> leads.id, from_stage, to_stage, changed_at)
""".strip()

# Whole-word match on anything that could mutate data or run a second statement.
FORBIDDEN = re.compile(
    r"\b(insert|update|delete|drop|alter|create|truncate|grant|revoke|"
    r"attach|copy|merge|replace|vacuum|call|do|begin|commit)\b",
    re.IGNORECASE,
)


def is_safe_select(sql: str) -> bool:
    """True only for a single read-only SELECT/WITH statement."""
    cleaned = sql.strip().rstrip(";").strip()
    if not cleaned:
        return False
    # Must start with SELECT or a WITH ... SELECT CTE.
    if not re.match(r"^(select|with)\b", cleaned, re.IGNORECASE):
        return False
    # No statement chaining.
    if ";" in cleaned:
        return False
    # No mutating keywords anywhere.
    if FORBIDDEN.search(cleaned):
        return False
    return True


def generate_sql(question: str, llm: ChatOpenAI | None = None) -> str:
    """Ask the LLM for a single PostgreSQL SELECT answering `question`."""
    llm = llm or ChatOpenAI(model="gpt-4o-mini", temperature=0)

    prompt = f"""You are a PostgreSQL expert. Convert the user's question into ONE
read-only SQL SELECT statement for this schema.

{SCHEMA_DESCRIPTION}

Rules:
- Return ONLY the SQL, no prose, no markdown fences.
- A single SELECT (a leading WITH/CTE is allowed). Never INSERT/UPDATE/DELETE/DDL.
- Use CURRENT_DATE for "today"/"overdue"/"past due" comparisons.
- Always add a LIMIT (max 50) unless the question is a pure aggregate (COUNT/SUM/AVG).
- Join through foreign keys when the question needs company/contact names.
- "pipeline" / "open deals" means deals.stage = 'open'.
- If the question cannot be answered from this schema, return exactly: NO_QUERY

Question: {question}

SQL:"""

    raw = llm.invoke(prompt).content.strip()
    # Strip accidental markdown fences.
    raw = raw.replace("```sql", "").replace("```", "").strip()
    return raw


def run_analytical_query(question: str, llm: ChatOpenAI | None = None) -> dict:
    """
    Full flow: question -> SQL -> validate -> execute -> rows.

    Returns one of:
      {"ok": True,  "sql": str, "rows": [...], "row_count": int}
      {"ok": False, "reason": str, "sql": str | None}
    """
    sql = generate_sql(question, llm)

    if sql.strip().upper() == "NO_QUERY":
        return {"ok": False, "reason": "not_answerable_from_schema", "sql": None}

    if not is_safe_select(sql):
        return {"ok": False, "reason": "unsafe_or_non_select", "sql": sql}

    try:
        with engine.connect() as conn:
            df = pd.read_sql(text(sql), conn)
    except Exception as exc:  # noqa: BLE001 - surface DB errors to the agent cleanly
        return {"ok": False, "reason": f"sql_error: {exc}", "sql": sql}

    return {
        "ok": True,
        "sql": sql,
        "rows": df.to_dict(orient="records"),
        "row_count": int(len(df)),
    }


def format_query_result(result: dict, max_rows: int = 20) -> str:
    """Render run_analytical_query() output as compact text for an LLM prompt."""
    if not result.get("ok"):
        reason = result.get("reason", "unknown")
        if reason == "not_answerable_from_schema":
            return "No live query was run: the question can't be answered from the CRM schema."
        return f"Live query could not be completed ({reason})."

    rows = result["rows"]
    if not rows:
        return (
            f"Query ran successfully and returned 0 matching rows.\n"
            f"SQL: {result['sql']}\n"
            f"(This means there genuinely are no records matching the criteria — "
            f"not that the data is unavailable.)"
        )

    header = f"Query returned {result['row_count']} row(s). Showing up to {max_rows}:"
    lines = [header, f"SQL: {result['sql']}", ""]
    for row in rows[:max_rows]:
        parts = [f"{k}={v}" for k, v in row.items()]
        lines.append("- " + ", ".join(parts))
    return "\n".join(lines)
