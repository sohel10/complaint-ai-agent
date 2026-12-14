import json
import subprocess

pairs = [
    ("door", "What do complaints say about doors?"),
    ("mirror", "What do complaints say about side mirrors?"),
    ("suspension", "What do complaints say about suspension problems?"),
    ("ABS", "What do complaints say about the ABS system?"),
    ("clutch", "What do complaints say about the clutch?"),
    ("exhaust", "What do complaints say about exhaust smoke?"),
    ("oil leak", "What do complaints say about oil leaks?"),
    ("wiper", "What do complaints say about windshield wipers?"),
    ("horn", "What do complaints say about the horn?"),
    ("sunroof", "What do complaints say about sunroofs?"),
]

rows = []
for term, q in pairs:
    out = subprocess.run(["python", "answer_text.py", term, q], capture_output=True, text=True).stdout
    try:
        data = json.loads(out)
    except Exception:
        continue
    for c in data.get("claims", []):
        rows.append({"id": len(rows) + 1, "claim": c["text"], "quote": c["quote"], "odiNumber": str(c["odiNumber"])})

json.dump(rows, open("fresh2_claims.json", "w"), indent=2)
print(len(rows), "claims")
for r in rows:
    print(f"#{r['id']} CLAIM: {r['claim']}")
    print(f"    QUOTE: {r['quote']}")
