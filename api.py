import json
import os
import time
from datetime import datetime, timezone

import pandas as pd
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from graph import answer_question_graph
from prometheus_client import Counter, Histogram, Gauge, generate_latest, CONTENT_TYPE_LATEST
from starlette.responses import Response

# Prometheus metrics
REQUEST_COUNT = Counter("agent_requests_total", "Total requests", ["path"])
REQUEST_LATENCY = Histogram("agent_request_seconds", "Request latency", buckets=[0.5, 1, 2, 3, 5, 10, 15])
ERROR_COUNT = Counter("agent_errors_total", "Total errors")
VERIFY_PASS = Counter("agent_verify_pass_total", "Claims that passed verification")
VERIFY_FAIL = Counter("agent_verify_fail_total", "Claims that failed verification")

DATA = "data/processed/processed_20260928_030000.csv"
LOG = "logs/requests.jsonl"
os.makedirs("logs", exist_ok=True)

app = FastAPI(title="Complaint agent", version="1.2")
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173"], allow_methods=["*"], allow_headers=["*"])


class Question(BaseModel):
    question: str




@app.post("/ask")
def ask_endpoint(body: Question):
    start = time.time()
    result = answer_question_graph(body.question)
    # record prometheus metrics
    elapsed = time.time() - start
    REQUEST_LATENCY.observe(elapsed)
    REQUEST_COUNT.labels(path=result.get("path", "unknown")).inc()
    for c in result.get("claims", []):
        if c.get("passed"): VERIFY_PASS.inc()
        else: VERIFY_FAIL.inc()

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


@app.get("/metrics")
def metrics():
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)

@app.get("/health")
def health():
    import pandas as pd
    checks = {}
    # check CSV
    try:
        df = pd.read_csv("data/processed/processed_20260928_030000.csv")
        checks["csv"] = {"status": "ok", "rows": len(df)}
    except Exception as e:
        checks["csv"] = {"status": "error", "detail": str(e)}
    # check Bedrock
    try:
        import boto3
        client = boto3.client("bedrock-runtime", region_name="us-east-1")
        checks["bedrock"] = {"status": "ok"}
    except Exception as e:
        checks["bedrock"] = {"status": "error", "detail": str(e)}
    overall = all(c["status"] == "ok" for c in checks.values())
    return {"status": "healthy" if overall else "degraded", "checks": checks}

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
        "severity": [{"name": k, "crashes": int(g.crash.sum()), "fires": int(g.fire.sum())} for k, g in df.groupby("component_family") if k in comp.index][:10],
    }
