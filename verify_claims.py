import json
import re
import sys

import pandas as pd

df = pd.read_csv("data/processed/processed_20260928_030000.csv")
summaries = dict(zip(df.odiNumber.astype(str), df.summary.fillna("").astype(str)))
FLAG_WORDS = {"multiple", "many", "all", "every", "always", "never", "only", "red", "twice", "each"}

def norm(s):
    return re.sub(r"\s+", " ", s).strip().lower()

data = json.load(open(sys.argv[1]))
claims = data.get("claims", [])
kept = 0
for c in claims:
    oid = str(c.get("odiNumber", ""))
    quote = c.get("quote", "")
    text = c.get("text", "")
    src = summaries.get(oid)
    problems = []
    if src is None:
        problems.append("unknown ID")
    elif norm(quote) not in norm(src):
        problems.append("quote not in complaint")
    for n in set(re.findall(r"\d+", text)):
        if src is None or n not in src:
            problems.append(f"number {n} not in complaint")
    for w in set(re.findall(r"[a-z]+", text.lower())):
        if w in FLAG_WORDS and w not in norm(quote):
            problems.append(f"'{w}' not in quote")
    status = "KEEP" if not problems else "DROP"
    print(status, oid, "|", "; ".join(problems) or "ok")
    if not problems:
        kept += 1
print(f"{kept}/{len(claims)} claims kept")
