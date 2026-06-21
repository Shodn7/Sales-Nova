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


VALID_DEAL_STAGES = ["open", "won", "lost"]


def validate_deal_value(data: dict) -> dict:
    """
    VAL-03: Validate deal value format.
    - value must exist, be a number, and be greater than 0
    - stage must be one of: open, won, lost
    - probability must be between 0.0 and 1.0 if provided
    """
    errors = []

    value = data.get("value")
    if value is None:
        errors.append("Deal value is required")
    elif not isinstance(value, (int, float)):
        errors.append("Deal value must be a number")
    elif value <= 0:
        errors.append("Deal value must be greater than 0")

    stage = data.get("stage")
    if stage and stage not in VALID_DEAL_STAGES:
        errors.append(f"Invalid deal stage '{stage}'. Allowed: {VALID_DEAL_STAGES}")

    probability = data.get("probability")
    if probability is not None:
        if not isinstance(probability, (int, float)):
            errors.append("Probability must be a number")
        elif not (0.0 <= probability <= 1.0):
            errors.append("Probability must be between 0.0 and 1.0")

    if errors:
        return {"valid": False, "errors": errors}

    return {"valid": True, "errors": []}


def validate_followup_date(data: dict) -> dict:
    """
    VAL-04: Validate follow-up date format and logic.
    - due_date must exist
    - must be a valid date format (YYYY-MM-DD)
    - must not be in the past
    """
    from datetime import date

    errors = []

    due_date = data.get("due_date")
    if not due_date:
        errors.append("Follow-up date is required")
    else:
        if isinstance(due_date, str):
            try:
                parsed = date.fromisoformat(due_date)
                if parsed < date.today():
                    errors.append(f"Follow-up date '{due_date}' is in the past")
            except ValueError:
                errors.append(f"Invalid date format '{due_date}'. Use YYYY-MM-DD")
        elif isinstance(due_date, date):
            if due_date < date.today():
                errors.append(f"Follow-up date is in the past")
        else:
            errors.append("Follow-up date must be a string (YYYY-MM-DD) or date object")

    if errors:
        return {"valid": False, "errors": errors}

    return {"valid": True, "errors": []}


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

    new_stage = entities.get("stage")
    lead_id = entities.get("lead_id")
    deal_id = entities.get("deal_id")
    due_date = entities.get("due_date")

    # Update by lead_id or deal_id, or task creation by lead_id: does not require contact/company
    if lead_id or deal_id:
        if not new_stage and not due_date:
            errors.append("Missing required field: 'stage' or 'due_date'")
    else:
        # Create/update by name requires contact + company
        for field in REQUIRED_FIELDS:
            if not entities.get(field):
                errors.append(f"Missing required field: '{field}'")

    # Check invalid stage transition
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
