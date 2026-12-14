import json
import pandas as pd

df = pd.read_csv("data/processed/processed_20260928_030000.csv")
df["fire"] = df["fire"].astype(bool)
df["crash"] = df["crash"].astype(bool)
top_model = df["vehicle_model"].str.lower().value_counts().index[0]

items = [
    {"id": 301, "q": "How many complaints were filed in 2019?", "type": "count",
     "a": int((df.complaint_year == 2019).sum())},
    {"id": 302, "q": "How many complaints are about the ELECTRICAL SYSTEM component?", "type": "count",
     "a": int((df.component_family == "ELECTRICAL SYSTEM").sum())},
    {"id": 303, "q": "How many complaints mention airbag in the summary?", "type": "text_count",
     "a": int(df.summary.str.lower().str.contains("airbag", regex=False).sum())},
    {"id": 304, "q": "How many complaints involved a fire?", "type": "count",
     "a": int(df.fire.sum())},
    {"id": 305, "q": "What is the average severity_score? Give 2 decimal places.", "type": "avg",
     "a": round(float(df.severity_score.mean()), 2)},
    {"id": 306, "q": f"How many complaints are for the model {top_model}?", "type": "count",
     "a": int((df.vehicle_model.str.lower() == top_model).sum())},
    {"id": 307, "q": "Which manufacturer has the fewest complaints?", "type": "fewest",
     "a": df.manufacturer.value_counts().idxmin()},
    {"id": 308, "q": "What is the average number of injuries per complaint? Give 3 decimal places.", "type": "avg",
     "a": round(float(df.numberOfInjuries.mean()), 3)},
    {"id": 309, "q": "How many complaints were filed in 2024?", "type": "count",
     "a": int((df.complaint_year == 2024).sum())},
    {"id": 310, "q": "What is the average repair cost for these complaints?", "type": "unanswerable",
     "a": "Not in the documents"},
]

json.dump(items, open("heldout_set_v3.json", "w"), indent=2)
print("wrote", len(items), "items to heldout_set_v3.json")
for it in items:
    print(it["id"], it["type"], it["a"])
