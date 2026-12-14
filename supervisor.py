import json
import subprocess
import sys

import model_router as mr

q = sys.argv[1]
out = mr.ask_model(q)
op = out.get("op", "abstain")
args = out.get("args", {})
is_count_question = q.lower().startswith("how many")

if op == "abstain":
    print("Not in the documents")
    sys.exit()

if op != "count_text" or is_count_question:
    if op == "count_text" and is_count_question:
        _, answer = mr.run(op, args)
        print(answer)
        sys.exit()
    if op != "count_text":
        if is_count_question and op not in mr.OPS_NUMERIC if hasattr(mr, "OPS_NUMERIC") else False:
            pass
        _, answer = mr.run(op, args)
        print(answer)
        sys.exit()

term = args.get("term", "")
gen = subprocess.run(["python", "answer_text.py", term, q], capture_output=True, text=True)
try:
    data = json.loads(gen.stdout)
except Exception:
    print("Not in the documents (model reply could not be read)")
    sys.exit()

with open("_tmp_answer.json", "w") as f:
    json.dump(data, f)
ver = subprocess.run(["python", "verify_claims.py", "_tmp_answer.json"], capture_output=True, text=True).stdout
keep_ids = {line.split()[1] for line in ver.splitlines() if line.startswith("KEEP")}
claims = [c for c in data.get("claims", []) if str(c.get("odiNumber")) in keep_ids]

if not claims or is_count_question:
    print("Not in the documents")
    sys.exit()

for c in claims:
    print(f"- {c['text']} [complaint {c['odiNumber']}]")
    print(f"  quote: \"{c['quote']}\"")
