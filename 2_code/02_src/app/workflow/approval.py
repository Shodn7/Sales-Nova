def request_approval(proposed_changes: dict) -> dict:
    """
    Show proposed changes to the user and ask for approve/reject.
    Returns the user's decision and the changes.
    """
    print("\n--- Proposed Changes ---")
    for key, value in proposed_changes.items():
        print(f"  {key}: {value}")
    print("------------------------")

    decision = input("Approve changes? (yes/no): ").strip().lower()

    if decision in ("yes", "y"):
        return {"approved": True, "changes": proposed_changes}
    else:
        return {"approved": False, "changes": proposed_changes}
