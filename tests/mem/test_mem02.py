from app.memory.memory import ConversationContextManager

ctx = ConversationContextManager()

# Set a lead in context
ctx.set_lead({"contact": "Ahmed", "company": "GulfTech", "status": "new"})

print("=== MEM-02: Conversation Context Manager ===")
tests = [
    "move him to qualified",
    "send him a proposal",
    "what is his current stage?",
]

for msg in tests:
    resolved = ctx.resolve(msg)
    print(f"Input:    {msg}")
    print(f"Resolved: {resolved}")
    print()

# Test without lead context
ctx.clear()
msg = "move him to qualified"
resolved = ctx.resolve(msg)
print(f"No context - Input:    {msg}")
print(f"No context - Resolved: {resolved}")

assert resolved == msg, "Without context, input should be returned unchanged"

print("\nAll tests passed ✅")
