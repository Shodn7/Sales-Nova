REQUIRED_FIELDS = ["contact", "company"]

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
