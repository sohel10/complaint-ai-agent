import json
import re
import subprocess

import pandas as pd

df = pd.read_csv("data/processed/processed_20260928_030000.csv")
summaries = dict(zip(df.odiNumber.astype(str), df.summary.fillna("").str.lower()))
items = json.load(open("text_heldout.json"))
passed = 0
for it in items:
    out = subprocess.run(["python", "supervisor.py", it["q"]], capture_output=True, text=True).stdout.strip()
    first = out.splitlines()[0] if out else "(no output)"
    if it["type"] == "count":
        ok = first == str(it["a"])
    elif it["type"] == "unanswerable":
        ok = out.startswith("Not in the documents")
    else:
        ids = re.findall(r"\[complaint (\d+)\]", out)
        ok = bool(ids) and any(any(k in summaries.get(i, "") for k in it["need"]) for i in ids)
    passed += ok
    print("PASS" if ok else "FAIL", it["id"], "|", first[:100])
print(f"{passed}/{len(items)} passed")
