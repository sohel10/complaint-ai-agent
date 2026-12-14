import json
import pandas as pd

df = pd.read_csv("data/processed/processed_20260928_030000.csv")
fuel = int(df["component_family"].isin(["FUEL SYSTEM", "FUEL/PROPULSION SYSTEM"]).sum())

gold = [
    {"id": 1, "type": "exact", "q": "How many complaints are in the file?", "a": int(len(df))},
    {"id": 2, "type": "exact", "q": "Which component family has the most complaints?", "a": df.component_family.value_counts().idxmax()},
    {"id": 3, "type": "exact", "q": "How many complaints are about POWER TRAIN?", "a": int((df.component_family == "POWER TRAIN").sum())},
    {"id": 4, "type": "exact", "q": "How many complaints are about STEERING?", "a": int((df.component_family == "STEERING").sum())},
    {"id": 5, "type": "exact", "q": "Which manufacturer has the most complaints?", "a": df.manufacturer.value_counts().idxmax()},
    {"id": 6, "type": "exact", "q": "How many manufacturers are in the file?", "a": int(df.manufacturer.nunique())},
    {"id": 7, "type": "exact", "q": "How many complaints involved a crash?", "a": int(df.crash.sum())},
    {"id": 8, "type": "exact", "q": "How many complaints involved a fire?", "a": int(df.fire.sum())},
    {"id": 9, "type": "exact", "q": "What is the total number of deaths across all complaints?", "a": int(df.numberOfDeaths.sum())},
    {"id": 10, "type": "exact", "q": "What is the total number of injuries across all complaints?", "a": int(df.numberOfInjuries.sum())},
    {"id": 11, "type": "exact", "q": "How many complaints have no VIN?", "a": int(df.vin.isna().sum())},
    {"id": 12, "type": "exact", "q": "What is the earliest complaint year?", "a": int(df.complaint_year.min())},
    {"id": 13, "type": "exact", "q": "What is the latest complaint year?", "a": int(df.complaint_year.max())},
    {"id": 14, "type": "exact", "q": "Which vehicle make has the most complaints?", "a": df.vehicle_make.value_counts().idxmax()},
    {"id": 15, "type": "exact", "q": "How many distinct component families are there?", "a": int(df.component_family.nunique())},
    {"id": 16, "type": "exact", "q": "How many complaints have a severity_score above 0?", "a": int((df.severity_score > 0).sum())},
    {"id": 17, "type": "exact", "q": "What is the mean years_to_failure, rounded to 2 decimals?", "a": round(float(df.years_to_failure.mean()), 2)},
    {"id": 18, "type": "ambiguous", "q": "How many complaints involve the fuel system?", "a": fuel, "note": "Two labels exist: FUEL SYSTEM and FUEL/PROPULSION SYSTEM. Answer should state the split or the combined count."},
    {"id": 19, "type": "unanswerable", "q": "What is the average repair cost per complaint?", "a": "Not in the documents"},
    {"id": 20, "type": "unanswerable", "q": "Which dealer handled the most complaints?", "a": "Not in the documents"},
]

with open("gold_set.json", "w") as f:
    json.dump(gold, f, indent=2)
for g in gold:
    print(g["id"], g["type"], "|", g["q"], "=>", g["a"])
