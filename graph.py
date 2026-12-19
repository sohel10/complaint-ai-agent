import answer_vin
import json
import sys
from typing import TypedDict

from langgraph.graph import END, START, StateGraph

import agents

MAX_ATTEMPTS = 2
STOP = {"what", "which", "complaints", "complaint", "describe", "problems", "problem", "about",
        "with", "have", "that", "this", "does", "there", "their", "where", "when", "report",
        "reported", "involve", "involved"}


class State(TypedDict, total=False):
    question: str
    op: str
    args: dict
    term: str
    tried: list
    attempts: int
    claims: list
    answer: str
    path: str
    chart_components: list
    chart_years: list
    severity: dict
    chart_components: list
    chart_years: list
    severity: dict


def route_node(s):
    vin = answer_vin.extract_vin(s["question"])
    if vin:
        return {"op": "vin", "args": {"vin": vin}, "term": vin, "tried": [], "attempts": 0, "claims": []}
    op, args = agents.router_agent(s["question"])
    term = args.get("term") or args.get("text") or s["question"]
    return {"op": op, "args": args, "term": term, "tried": [], "attempts": 0, "claims": []}


def vin_node(s):
    result = answer_vin.lookup(s["args"]["vin"])
    return {"answer": result["answer"], "path": "vin agent", "attempts": 1,
            "chart_components": result.get("chart_components", []),
            "chart_years": result.get("chart_years", []),
            "severity": result.get("severity", {})}


def data_node(s):
    return {"answer": str(agents.data_agent(s["op"], s["args"])), "path": "data agent"}


def text_node(s):
    term = s["term"]
    claims = agents.text_agent(term, s["question"]).get("claims", [])
    return {"claims": claims, "tried": s["tried"] + [term], "attempts": s["attempts"] + 1}


def verify_node(s):
    from concurrent.futures import ThreadPoolExecutor
    claims = s.get("claims", [])
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(agents.verifier_agent, claims))
    kept = [
        {"text": c["text"], "odiNumber": c["odiNumber"], "quote": c["quote"]}
        for c, (ok, _) in zip(claims, results) if ok
    ]
    return {"claims": kept}


def next_term(s):
    tried = [t.lower() for t in s["tried"]]
    words = [w.strip('.,?"\'').lower() for w in s["question"].split()]
    options = [w for w in words if len(w) > 3 and w not in STOP and not any(w in t for t in tried)]
    return max(options, key=len) if options else None


def retry_node(s):
    return {"term": next_term(s)}


def finish_node(s):
    return {"answer": "See claims", "path": f"text agent, attempt {s['attempts']}, term '{s['term']}'"}


def abstain_node(s):
    if s.get("op") == "count_text":
        path = "count question with text match"
    elif s.get("op") == "abstain":
        path = "router: abstain"
    else:
        path = f"no supported claims after {s.get('attempts', 0)} attempt(s)"
    return {"answer": "Not in the documents", "path": path}


def after_route(s):
    if s["op"] == "vin":
        return "vin"
    if s["op"] == "abstain":
        return "abstain"
    if s["op"] != "count_text":
        return "data"
    if s["question"].lower().startswith("how many"):
        return "abstain"
    return "text"


def after_verify(s):
    if s.get("claims"):
        return "finish"
    if s["attempts"] < MAX_ATTEMPTS and next_term(s):
        return "retry"
    return "abstain"


builder = StateGraph(State)
builder.add_node("route", route_node)
builder.add_node("data", data_node)
builder.add_node("text", text_node)
builder.add_node("verify", verify_node)
builder.add_node("retry", retry_node)
builder.add_node("finish", finish_node)
builder.add_node("abstain", abstain_node)
builder.add_node("vin", vin_node)
builder.add_edge(START, "route")
builder.add_conditional_edges("route", after_route, {"abstain": "abstain", "data": "data", "text": "text", "vin": "vin"})
builder.add_edge("text", "verify")
builder.add_conditional_edges("verify", after_verify, {"finish": "finish", "retry": "retry", "abstain": "abstain"})
builder.add_edge("retry", "text")
builder.add_edge("vin", END)
builder.add_edge("data", END)
builder.add_edge("finish", END)
builder.add_edge("abstain", END)
app = builder.compile()


def answer_question_graph(question):
    out = app.invoke({"question": question})
    result = {"answer": out["answer"], "path": out["path"], "attempts": out.get("attempts", 0),
              "terms_tried": out.get("tried", []),
              "chart_components": out.get("chart_components", []),
              "chart_years": out.get("chart_years", []),
              "severity": out.get("severity", {})}
    if out.get("claims"):
        result["claims"] = out["claims"]
    return result


if __name__ == "__main__":
    print(json.dumps(answer_question_graph(sys.argv[1]), indent=2))
