import json
import os
import re
import sys

import boto3
import pandas as pd

df = pd.read_csv("data/processed/processed_20260928_030000.csv")
term = sys.argv[1].lower()
question = sys.argv[2]
words = term.split()

summaries = df.summary.fillna("").str.lower()
df["hits"] = summaries.apply(
    lambda s: sum(s.count(w) for w in words) if all(w in s for w in words) else 0
)
top = df[df.hits > 0].sort_values("hits", ascending=False).head(5)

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
    print(json.dumps(json.loads(m.group(0)), indent=2))
except Exception:
    print("RAW REPLY:", reply)
