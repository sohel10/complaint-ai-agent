import answer_vin
import json
import os
import re
import sys
import boto3
import pandas as pd

CSV = "data/processed/processed_20260928_030000.csv"
df = pd.read_csv(CSV)
MODEL_ID = os.environ["BEDROCK_MODEL_ID"]
client = boto3.client("bedrock-runtime", region_name=os.environ.get("AWS_REGION", "us-east-1"))

OPS = """
count_year(year: int) - complaints filed in that year
count_family(family: str) - complaints in a component family, exact name from the list below
count_model(model: str) - complaints for a vehicle model, lowercase
count_crash() - complaints with a crash
count_crash_and_fire() - complaints with both crash and fire
count_fire() - complaints with a fire
avg_severity(decimals: int) - average severity_score
avg_injuries(decimals: int) - average number of injuries per complaint
avg_injuries_fire(decimals: int) - average injuries among complaints with a fire
fewest_manufacturer() - manufacturer with the fewest complaints
count_text(term: str) - complaints whose summary contains the term
abstain() - the question cannot be answered from this data
"""
FAMILIES = sorted(df.component_family.unique())

PROMPT = """You route questions about a vehicle complaint dataset to one operation.
Choose exactly one operation from this list:
{ops}
Component families: {families}
Output rules:
- Reply with one JSON object and nothing else. No code block, no explanation.
- The object must have exactly two keys: "op" and "args".
- If the question cannot be answered from the list (for example, it asks about a field that does not exist), use {{"op": "abstain", "args": {{}}}}.

Question: {q}"""

def ask_model(q):
    prompt = PROMPT.format(ops=OPS, families=", ".join(FAMILIES), q=q)
    resp = client.converse(
        modelId=MODEL_ID,
        messages=[{"role": "user", "content": [{"text": prompt}]}],
        inferenceConfig={"temperature": 0, "maxTokens": 200},
    )
    text = resp["output"]["message"]["content"][0]["text"]
    m = re.search(r"\{.*\}", text, re.S)
    try:
        return json.loads(m.group(0)) if m else {"op": "abstain", "args": {}}
    except json.JSONDecodeError:
        print("RAW MODEL REPLY:", repr(text))
        raise

def run(op, args):
    b = lambda s: df[s]
    if op == "count_year": return "pandas", int((df.complaint_year == int(args["year"])).sum())
    if op == "count_family": return "pandas", int((df.component_family == args["family"]).sum())
    if op == "count_model": return "pandas", int((df.vehicle_model.str.lower() == args["model"].lower()).sum())
    if op == "count_crash": return "pandas", int(df.crash.sum())
    if op == "count_crash_and_fire": return "pandas", int((df.crash & df.fire).sum())
    if op == "count_fire": return "pandas", int(df.fire.sum())
    if op == "avg_severity": return "pandas", round(float(df.severity_score.mean()), int(args["decimals"]))
    if op == "avg_injuries": return "pandas", round(float(df.numberOfInjuries.mean()), int(args["decimals"]))
    if op == "avg_injuries_fire": return "pandas", round(float(df[df.fire].numberOfInjuries.mean()), int(args["decimals"]))
    if op == "fewest_manufacturer": return "pandas", df.manufacturer.value_counts().idxmin()
    if op == "count_text": return "text", int(df.summary.str.lower().str.contains(args["term"].lower(), regex=False).sum())
    return "abstain", "Not in the documents"

def route(q):
    vin = answer_vin.extract_vin(q)
    if vin:
        result = answer_vin.lookup(vin)
        result["path"] = "vin"
        result["attempts"] = 1
        return result
    try:
        out = ask_model(q)
        return run(out.get("op", "abstain"), out.get("args", {}))
    except Exception as e:
        return "error", str(e)

if __name__ == "__main__":
    items = json.load(open(sys.argv[1]))
    TYPE_PATH = {"text_count": "text", "unanswerable": "abstain"}
    passed = 0
    for it in items:
        path, got = route(it["q"])
        want_path = TYPE_PATH.get(it["type"], "pandas")
        exp = it["a"]
        try:
            ok_val = abs(float(got) - float(exp)) < 0.0005
        except (TypeError, ValueError):
            ok_val = str(got).strip().lower() == str(exp).strip().lower()
        ok = ok_val and path == want_path
        passed += ok
        print("PASS" if ok else "FAIL", it["id"], "| path", path, "(want", want_path + ")", "| got", got, "| want", exp)
    print(f"\n{passed}/{len(items)} passed")
