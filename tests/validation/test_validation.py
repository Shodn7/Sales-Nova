from app.validation.validate import validate_entities, validate_required_fields

# === VAL-01: Base Validation ===
print("=== VAL-01: Base Validation ===")

v1 = validate_entities({"contact": "Ahmed", "company": "GulfTech", "stage": "proposal"}, current_stage="qualified")
assert v1["valid"] == True
print("Valid entities:", v1)

v2 = validate_entities({"company": "GulfTech"}, current_stage="qualified")
assert v2["valid"] == False
print("Missing contact:", v2)

v3 = validate_entities({"contact": "Ahmed", "company": "GulfTech", "stage": "won"}, current_stage="new")
assert v3["valid"] == False
print("Bad transition:", v3)

print("VAL-01 passed ✅\n")

# === VAL-02: Required Fields ===
print("=== VAL-02: Required Lead Fields ===")

# Lead
r1 = validate_required_fields({"contact": "Ahmed", "company": "GulfTech"}, "lead")
assert r1["valid"] == True
print("Lead valid:", r1)

r2 = validate_required_fields({"contact": "Ahmed"}, "lead")
assert r2["valid"] == False
print("Lead missing company:", r2)

r3 = validate_required_fields({}, "lead")
assert r3["valid"] == False
print("Lead missing all:", r3)

# Deal
r4 = validate_required_fields({"value": 5000, "stage": "open"}, "deal")
assert r4["valid"] == True
print("Deal valid:", r4)

r5 = validate_required_fields({"value": 5000}, "deal")
assert r5["valid"] == False
print("Deal missing stage:", r5)

# Task
r6 = validate_required_fields({"title": "Send proposal", "due_date": "2026-06-20"}, "task")
assert r6["valid"] == True
print("Task valid:", r6)

r7 = validate_required_fields({"title": "Send proposal"}, "task")
assert r7["valid"] == False
print("Task missing due_date:", r7)

print("\nVAL-02 passed ✅")
print("\nAll validation tests passed ✅")
