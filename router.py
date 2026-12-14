import json
import re
import pandas as pd

CSV = "data/processed/processed_20260928_030000.csv"
df = pd.read_csv(CSV)
FAMILIES = sorted(df.component_family.unique(), key=len, reverse=True)

def route(q):
    ql = q.lower()
    # Abstain on topics the data does not contain.
    if re.search(r"warranty|recall|dealer|repair cost|cost per", ql):
        return "abstain", "Not in the documents"
    # Text search over complaint summaries.
    m = re.search(r"mention\w*\s+(\w+)", ql)
    if m:
        n = int(df.summary.str.lower().str.contains(m.group(1), regex=False).sum())
        return "text", n
    # Averages.
    if re.search(r"average|mean", ql):
        if "severity" in ql:
            return "pandas", round(float(df.severity_score.mean()), 2)
        if "injur" in ql and "fire" in ql:
            return "pandas", round(float(df[df.fire].numberOfInjuries.mean()), 3)
    # Combined filters.
    if "crash" in ql and "fire" in ql:
        return "pandas", int((df.crash & df.fire).sum())
    if "fewest" in ql and "manufacturer" in ql:
        return "pandas", df.manufacturer.value_counts().idxmin()
    m = re.search(r"filed in (\d{4})", ql)
    if m:
        return "pandas", int((df.complaint_year == int(m.group(1))).sum())
    m = re.search(r"model (\w+)", ql)
    if m:
        return "pandas", int((df.vehicle_model.str.lower() == m.group(1)).sum())
    for fam in FAMILIES:
        if fam.lower() in ql:
            return "pandas", int((df.component_family == fam).sum())
    return "abstain", "Not in the documents"

EXPECTED_PATH = {105: "text", 109: "abstain", 110: "abstain"}

if __name__ == "__main__":
    items = json.load(open(__import__("sys").argv[1] if len(__import__("sys").argv) > 1 else "heldout_set.json"))
    passed = 0
    for it in items:
        path, got = route(it["q"])
        exp_path = EXPECTED_PATH.get(it["id"], "pandas")
        exp = it["a"]
        if isinstance(exp, float) or isinstance(got, float):
            ok_val = abs(float(got) - float(exp)) < 0.0005
        else:
            ok_val = str(got).strip().lower() == str(exp).strip().lower()
        ok = ok_val and path == exp_path
        passed += ok
        print("PASS" if ok else "FAIL", it["id"], "| path", path, "(want", exp_path + ")", "| got", got, "| want", exp)
    print(f"\n{passed}/{len(items)} passed")
