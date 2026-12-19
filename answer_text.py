import json
import os
import re
import sys

import boto3
import pandas as pd

DATA = "data/processed/processed_20260928_030000.csv"


def find_complaints(df, term, limit=5):
    words = term.lower().split()
    summaries = df.summary.fillna("").str.lower()
    hits = summaries.apply(
        lambda s: sum(s.count(w) for w in words) if all(w in s for w in words) else 0
    )
    top = df.assign(hits=hits)
    return top[top.hits > 0].sort_values("hits", ascending=False).head(limit)


def answer(term, question):
    df = pd.read_csv(DATA)
    top = find_complaints(df, term)
    evidence = "\n".join(f"[{r.odiNumber}] {str(r.summary)}" for _, r in top.iterrows())

    prompt = f"""Answer the question using ONLY the complaints below.
Return one JSON object and nothing else, in this form:
{{"claims": [{{"text": "<one factual sentence>", "odiNumber": "<ID>", "quote": "<exact words copied from that complaint>"}}]}}
Rules:
- Every quote must be copied exactly from the complaint with that odiNumber.
- Use only the complaint IDs listed below.
- If the complaints do not answer the question, return {{"claims": []}}.

Question: {question}

Complaints:
{evidence}
"""

    client = boto3.client("bedrock-runtime", region_name=os.environ.get("AWS_REGION", "us-east-1"))
    resp = client.converse(
        modelId=os.environ["BEDROCK_MODEL_ID"],
        messages=[{"role": "user", "content": [{"text": prompt}]}],
        inferenceConfig={"temperature": 0, "maxTokens": 800},
    )
    reply = resp["output"]["message"]["content"][0]["text"]
    m = re.search(r"\{.*\}", reply, re.S)
    try:
        return json.loads(m.group(0))
    except Exception:
        return {"raw_reply": reply}


if __name__ == "__main__":
    result = answer(sys.argv[1], sys.argv[2])
    if "raw_reply" in result:
        print("RAW REPLY:", result["raw_reply"])
    else:
        print(json.dumps(result, indent=2))
