REQUIRED_FIELDS = ["contact", "company"]

LEAD_REQUIRED_FIELDS = {
    "contact": "Contact name is required",
    "company": "Company name is required",
}

DEAL_REQUIRED_FIELDS = {
    "value":    "Deal value is required",
    "stage":    "Deal stage is required",
}

TASK_REQUIRED_FIELDS = {
    "title":    "Task title is required",
    "due_date": "Task due date is required",
}


def validate_required_fields(data: dict, field_type: str = "lead") -> dict:
    """
    VAL-02: Validate required fields for lead, deal, or task.
    field_type: 'lead', 'deal', or 'task'
    """
    field_map = {
        "lead": LEAD_REQUIRED_FIELDS,
        "deal": DEAL_REQUIRED_FIELDS,
        "task": TASK_REQUIRED_FIELDS,
    }

    required = field_map.get(field_type, LEAD_REQUIRED_FIELDS)
    errors = []

    for field, message in required.items():
        if not data.get(field):
            errors.append(message)

    if errors:
        return {"valid": False, "field_type": field_type, "errors": errors}

    return {"valid": True, "field_type": field_type, "errors": []}


VALID_TRANSITIONS = {
    "new":         ["qualified", "lost"],
    "qualified":   ["proposal", "lost"],
    "proposal":    ["negotiation", "lost"],
    "negotiation": ["won", "lost"],
    "won":         [],
    "lost":        [],
}


def validate_entities(entities: dict, current_stage: str = None) -> dict:
    errors = []

    # Check missing critical fields
    for field in REQUIRED_FIELDS:
        if not entities.get(field):
            errors.append(f"Missing required field: '{field}'")

    # Check invalid stage transition
    new_stage = entities.get("stage")
    if new_stage and current_stage:
        allowed = VALID_TRANSITIONS.get(current_stage, [])
        if new_stage != current_stage and new_stage not in allowed:
            errors.append(
                f"Invalid stage transition: '{current_stage}' → '{new_stage}'. "
                f"Allowed: {allowed if allowed else 'none (final stage)'}"
            )

    if errors:
        return {"valid": False, "errors": errors}

    return {"valid": True, "errors": []}
