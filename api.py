import json
import os
import time
from datetime import datetime, timezone

import pandas as pd
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from graph import answer_question_graph

DATA = "data/processed/processed_20260928_030000.csv"
LOG = "logs/requests.jsonl"
os.makedirs("logs", exist_ok=True)

app = FastAPI(title="Complaint agent", version="1.2")
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173"], allow_methods=["*"], allow_headers=["*"])


class Question(BaseModel):
    question: str


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/ask")
def ask_endpoint(body: Question):
    start = time.time()
    result = answer_question_graph(body.question)
    entry = {
        "time": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "question": body.question,
        "answer": result.get("answer"),
        "path": result.get("path"),
        "claims": len(result.get("claims", [])),
        "attempts": result.get("attempts", 0),
        "terms_tried": result.get("terms_tried", []),
        "ms": round((time.time() - start) * 1000),
    }
    with open(LOG, "a") as f:
        f.write(json.dumps(entry) + "\n")
    return result


@app.get("/requests")
def recent_requests(limit: int = 20):
    if not os.path.exists(LOG):
        return []
    lines = open(LOG).read().splitlines()[-limit:]
    return [json.loads(line) for line in reversed(lines)]


@app.get("/summary")
def summary():
    df = pd.read_csv(DATA, usecols=["component_family", "complaint_year", "crash", "fire", "numberOfDeaths", "numberOfInjuries"])
    comp = df.component_family.value_counts().head(10)
    years = df.complaint_year.value_counts().sort_index()
    return {
        "total": int(len(df)),
        "crashes": int(df.crash.sum()),
        "fires": int(df.fire.sum()),
        "deaths": int(df.numberOfDeaths.sum()),
        "injuries": int(df.numberOfInjuries.sum()),
        "components": [{"name": k, "count": int(v)} for k, v in comp.items()],
        "years": [{"year": int(k), "count": int(v)} for k, v in years.items()],
    }
