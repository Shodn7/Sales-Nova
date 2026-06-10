from pathlib import Path

knowledge_dir = Path("data/knowledge_base")

files = list(knowledge_dir.glob("*.txt"))

print(f"Found {len(files)} knowledge files:\n")

for file in files:
    text = file.read_text(encoding="utf-8")
    print(f"- {file.name}: {len(text)} characters")