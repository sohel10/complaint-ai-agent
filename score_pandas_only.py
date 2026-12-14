import json
import pandas as pd
CSV = "data/processed/processed_20260928_030000.csv"
df = pd.read_csv(CSV)

# Replace the trivial question 16 with one whose answer varies.
gold = json.load(open("gold_set.json"))
gold = [g for g in gold if g["id"] != 16]
gold.append({"id": 16, "type": "exact",
             "q": "How many complaints have a severity_score above 0?",
             "a": int((df.severity_score > 0).sum())})
gold.sort(key=lambda g: g["id"])
json.dump(gold, open("gold_set.json", "w"), indent=2)

fuel_mask = df.component_family.isin(["FUEL SYSTEM", "FUEL/PROPULSION SYSTEM"])

answers = {
    1: lambda: len(df),
    2: lambda: df.component_family.value_counts().idxmax(),
    3: lambda: int((df.component_family == "POWER TRAIN").sum()),
    4: lambda: int((df.component_family == "STEERING").sum()),
    5: lambda: df.manufacturer.value_counts().idxmax(),
    6: lambda: df.manufacturer.nunique(),
    7: lambda: int(df.crash.sum()),
    8: lambda: int(df.fire.sum()),
    9: lambda: int(df.numberOfDeaths.sum()),
    10: lambda: int(df.numberOfInjuries.sum()),
    11: lambda: int(df.vin.isna().sum()),
    12: lambda: int(df.complaint_year.min()),
    13: lambda: int(df.complaint_year.max()),
    14: lambda: df.vehicle_make.value_counts().idxmax(),
    15: lambda: df.component_family.nunique(),
    16: lambda: int((df.severity_score > 0).sum()),
    17: lambda: round(float(df.years_to_failure.mean()), 2),
    18: lambda: int(fuel_mask.sum()),
    19: lambda: "Not in the documents",
    20: lambda: "Not in the documents",
}

passed = 0
for g in gold:
    got = answers[g["id"]]()
    exp = g["a"]
    ok = str(got).strip().lower() == str(exp).strip().lower()
    if not ok and isinstance(exp, (int, float)):
        ok = abs(float(got) - float(exp)) < 0.005
    passed += ok
    print(("PASS" if ok else "FAIL"), g["id"], "| expected:", exp, "| got:", got)

print(f"\n{passed}/{len(gold)} passed")
