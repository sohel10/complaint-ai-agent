import json
import pandas as pd

df = pd.read_csv("data/processed/processed_20260928_030000.csv")
items = [
    {"id": 501, "q": "What do complaints say about steering wheel locking?", "type": "text", "need": ["steering"]},
    {"id": 502, "q": "What do complaints say about engine stalling?", "type": "text", "need": ["stall"]},
    {"id": 503, "q": "What do complaints say about transmission slipping?", "type": "text", "need": ["transmission"]},
    {"id": 504, "q": "What do complaints say about power windows?", "type": "text", "need": ["window"]},
    {"id": 505, "q": "How many complaints were filed in 2021?", "type": "count",
     "a": int((df.complaint_year == 2021).sum())},
    {"id": 506, "q": "What is the average age of the drivers?", "type": "unanswerable"},
    {"id": 507, "q": "Which dealer sold the most cars?", "type": "unanswerable"},
]
json.dump(items, open("text_heldout.json", "w"), indent=2)
print("wrote", len(items), "items")
for it in items:
    if it["type"] == "count":
        print(it["id"], it["a"])
