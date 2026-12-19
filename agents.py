import json
import sys

import answer_text
import combined_check as cc
import model_router as mr


def router_agent(question):
    plan = mr.ask_model(question)
    return plan["op"], plan.get("args", {})


def data_agent(op, args):
    return mr.run(op, args)[-1]


def text_agent(term, question):
    return answer_text.answer(term, question)


def verifier_agent(claim):
    from concurrent.futures import ThreadPoolExecutor
    claim = {"claim": claim["text"], "quote": claim["quote"]}
    reasons = cc.gate(claim)
    if reasons:
        return False, "gate: " + ", ".join(reasons)
    facts = cc.parse(cc.ask(cc.SPLIT.format(claim=claim["claim"])), "facts") or [claim["claim"]]

    def check(fact):
        return cc.parse(cc.ask(cc.CHECK.format(fact=fact, quote=claim["quote"]), 60), "status") or "NOT_STATED"

    with ThreadPoolExecutor(max_workers=4) as pool:
        statuses = list(pool.map(check, facts))
    return all(s == "STATED" for s in statuses), "judge " + str(statuses)


def answer_question(question):
    op, args = router_agent(question)

    if op == "abstain":
        return {"answer": "Not in the documents", "path": "router: abstain"}

    if op != "count_text":
        return {"answer": str(data_agent(op, args)), "path": "data agent"}

    if question.lower().startswith("how many"):
        return {"answer": "Not in the documents", "path": "count question with text match"}

    term = args.get("term") or args.get("text") or question
    kept = []
    for claim in text_agent(term, question).get("claims", []):
        ok, reason = verifier_agent(claim)
        if ok:
            kept.append({"text": claim["text"], "odiNumber": claim["odiNumber"], "quote": claim["quote"]})

    if not kept:
        return {"answer": "Not in the documents", "path": "verifier rejected all claims"}
    return {"answer": "See claims", "claims": kept, "path": "text agent"}


if __name__ == "__main__":
    print(json.dumps(answer_question(sys.argv[1]), indent=2))
