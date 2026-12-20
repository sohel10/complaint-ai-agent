# Complaint AI Agent

A grounded question-answering system over 10,476 NHTSA vehicle safety complaints. The system answers count/average queries with pandas (never the LLM), retrieves text claims with source verification, and looks up any vehicle by VIN — all orchestrated by a multi-agent supervisor built on LangGraph.

**Live demo:** React dashboard with real-time agent trace, claim cards, and VIN analytics charts.

![Evaluation pipeline blueprint](docs/images/pipeline_blueprint.png)

**Agent demo:** trace, claim cards, and VIN charts

![Agent demo](docs/images/agent_demo.gif)

---

## Multi-Agent Architecture

Five specialized agents coordinate through a LangGraph supervisor graph:

| Agent | Role |
|---|---|
| **Router** | Claude Haiku (AWS Bedrock) classifies the question into one of four paths |
| **Data Agent** | Pandas computes counts and averages directly from CSV — the model never does arithmetic |
| **Text Agent** | Keyword search finds matching complaints, Haiku writes claims with complaint IDs and exact quotes |
| **VIN Agent** | Extracts VIN from the question, pulls that vehicle's complaint history, summarizes with quotes |
| **Verifier** | Code gate + LLM judge — rejects claims that add numbers, vehicles, or places not in the quote |

The supervisor retries failed text queries (up to 2 attempts) and abstains when the data cannot answer.

---

## Verification Pipeline

Every text claim passes through two independent checks:

1. **Code gate** — Rejects if the claim names a number, vehicle, or place not found in the source quote
2. **LLM judge** — Splits the claim into atomic facts and checks each against the quote; a claim passes only if every fact is fully stated

**Validation results (frozen):**

| Metric | Result |
|---|---|
| Data path accuracy | 20/20 exact match |
| Text precision | 88% (15/17 accepted claims correct) |
| Text recall | 60% (strict by design — rejects paraphrases) |
| Router accuracy | 10/10 on held-out set |

The two incorrect acceptances were causal claims ("because," "nearly caused") where the quote describes but doesn't explicitly state causation.

---

## Tech Stack

- **Backend:** FastAPI + Uvicorn
- **Frontend:** React (Vite 5) + Recharts
- **LLM:** Claude Haiku 4.5 via AWS Bedrock Converse API
- **Orchestration:** LangGraph 1.2 (state machine with conditional edges)
- **Monitoring:** Prometheus metrics + Grafana dashboards
- **Data:** 10,476 NHTSA complaints (CSV, not stored in repo)

---

## Features

### Ask Tab (Primary Interface)
- Real-time agent trace animation showing each step (routing → extraction → verification → answer)
- Claim cards with source quotes and pass/fail indicators
- Retry/attempt indicator for failed verifications
- VIN query charts: component breakdown, complaint timeline, severity summary (Recharts)

### Monitoring Tab
- System health cards: average latency, verified answers, abstentions, retries
- Recent queries table with path, timing, and status

### Production Monitoring
- `/health` — checks CSV loaded (row count) + Bedrock client reachable
- `/metrics` — Prometheus-format endpoint exposing:
  - `agent_requests_total` (by path: data/text/vin/abstain)
  - `agent_request_seconds` (latency histogram with p50/p95)
  - `agent_errors_total`
  - `agent_verify_pass_total` / `agent_verify_fail_total`
- Grafana dashboard with 4 panels: request rate, latency percentiles, error rate, verification pass/fail

---

## Project Structure

```
complaint_agent/
├── api.py                  # FastAPI backend with Prometheus metrics
├── graph.py                # LangGraph supervisor (state machine)
├── model_router.py         # Bedrock Haiku router
├── answer_text.py          # Keyword search + claim generation
├── answer_vin.py           # VIN lookup with chart data
├── combined_check.py       # Code gate + LLM judge
├── verify_claims.py        # Quote and number verification
├── monitoring/
│   └── prometheus.yml      # Prometheus scrape config
├── frontend/
│   └── src/
│       ├── App.jsx         # React dashboard (Ask + Monitoring tabs)
│       └── App.css         # Dark editorial theme
├── heldout_set_v2.json     # Test sets (not in repo)
├── heldout_set_v3.json
└── text_heldout.json
```

---

## How to Run

### Prerequisites
- Python 3.10+, Node.js 18+
- AWS credentials configured for Bedrock (`us-east-1`)
- NHTSA complaint CSV in `data/processed/`

### Backend
```bash
pip install -r requirements.txt
uvicorn api:app --host 0.0.0.0 --port 8000
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173`

### Monitoring (optional)
```bash
docker run -d --name prometheus -p 9090:9090 \
  -v $(pwd)/monitoring/prometheus.yml:/etc/prometheus/prometheus.yml \
  prom/prometheus

docker run -d --name grafana -p 3000:3000 grafana/grafana
```

---

## Design Decisions

- **No embeddings, no chunks** — plain keyword search over all 10,476 rows. The model sees at most 5 short complaints per query.
- **Pandas handles all arithmetic** — the LLM routes and summarizes but never computes counts or averages.
- **Strict verification over coverage** — 88% precision at the cost of 60% recall, appropriate for a safety domain where wrong answers carry real risk.
- **Verification rate as drift proxy** — no trained model to drift, but the pass/fail ratio on the LLM judge serves as a behavioral monitoring signal.

---

## Known Limits

- Two causal claims slipped through verification (quote describes but doesn't state causation)
- Strict matching rejects valid paraphrases, reducing recall
- Validation sets are small and single-annotator
- Any prompt, gate, or judge change requires a new test set labeled before the run