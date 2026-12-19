import json
import os
import re

import boto3

COMMON = {"I", "OEM", "A", "The", "At", "When", "After", "Total", "Brakes", "Opening", "Window",
          "Battery", "Engine", "Car", "Vehicle", "Brake", "Steering", "Airbag", "Fire",
          "Transmission", "Power", "Front", "Rear", "Passenger", "Driver", "Owner", "Seat"}
PLACES = ["intersection", "parking lot", "garage", "driveway", "freeway", "highway", "interstate", "street", "roadway", "stop sign", "red light"]
WORDNUM = {"one": "1", "two": "2", "three": "3", "four": "4", "five": "5", "six": "6", "seven": "7",
           "eight": "8", "nine": "9", "ten": "10", "eleven": "11", "twelve": "12", "twenty": "20",
           "thirty": "30", "forty": "40", "fifty": "50", "hundred": "100"}
client = boto3.client("bedrock-runtime", region_name=os.environ.get("AWS_REGION", "us-east-1"))
MODEL = os.environ.get("BEDROCK_MODEL_ID", "")


def strip_commas(s):
    return re.sub(r"(?<=\d),(?=\d)", "", s)


def gate(c):
    claim = strip_commas(c["claim"])
    quote = strip_commas(c["quote"]).lower()
    missing = []
    for n in set(re.findall(r"\d+(?:\.\d+)?", claim)):
        if not re.search(rf"(?<![\d.]){re.escape(n)}(?![\d])", quote):
            missing.append("number " + n)
    first = claim.split()[0]
    for tok in set(re.findall(r"\b[A-Z][A-Za-z]+\b|\b\d+[A-Z][A-Za-z0-9]*\b", claim)):
        if tok in COMMON or (tok == first and tok[0].isupper()):
            continue
        if tok.lower() not in quote:
            missing.append("named " + tok)
    for w, d in WORDNUM.items():
        if re.search(rf"\b{w}\b", claim.lower()) and not re.search(rf"\b{w}\b", quote) \
                and not re.search(rf"(?<![\d.]){d}(?![\d])", quote):
            missing.append("word " + w)
    for p in PLACES:
        if re.search(rf"\b{p}\b", claim.lower()) and not re.search(rf"\b{p}\b", quote):
            missing.append("place " + p)
    return missing


SPLIT = """Split the claim into its separate factual statements. Each statement must be one fact that can be checked on its own.
Reply with one JSON object only: {{"facts": ["...", "..."]}}

Claim: {claim}"""

CHECK = """Does the quote state this fact? Use only the quote, not general knowledge.
STATED = the quote states the fact with the same detail.
PARTIAL = the quote states part of the fact but not all of it.
NOT_STATED = the quote does not state the fact.
Reply with one JSON object only: {{"status": "STATED"}} or {{"status": "PARTIAL"}} or {{"status": "NOT_STATED"}}

Fact: {fact}
Quote: {quote}"""


def ask(prompt, max_tokens=300):
    r = client.converse(
        modelId=MODEL,
        messages=[{"role": "user", "content": [{"text": prompt}]}],
        inferenceConfig={"temperature": 0, "maxTokens": max_tokens},
    )
    return r["output"]["message"]["content"][0]["text"]


def parse(reply, key):
    m = re.search(r"\{.*\}", reply, re.S)
    try:
        return json.loads(m.group(0))[key]
    except Exception:
        return None


def main():
    claims = json.load(open("fresh_claims.json"))
    labels = {1:"N",2:"N",3:"N",4:"N",5:"N",6:"Y",7:"N",8:"Y",9:"N",10:"Y",11:"N",12:"Y",13:"Y",14:"Y",15:"Y",16:"N",17:"N",18:"N",19:"N",20:"N",21:"N",22:"Y",23:"N",24:"Y",25:"Y",26:"N",27:"Y",28:"N",29:"Y",30:"Y",31:"Y",32:"N",33:"Y",34:"N",35:"N",36:"N",37:"N",38:"Y",39:"N",40:"Y",41:"N",42:"N",43:"N",44:"N",45:"N"}
    agree = 0
    misses = []
    for c in claims:
        g = gate(c)
        if g:
            verdict, source = "NOT_SUPPORTED", "gate: " + ", ".join(g)
        else:
            facts = parse(ask(SPLIT.format(claim=c["claim"])), "facts") or [c["claim"]]
            statuses = [parse(ask(CHECK.format(fact=f, quote=c["quote"]), 60), "status") or "NOT_STATED" for f in facts]
            verdict = "SUPPORTED" if all(s == "STATED" for s in statuses) else "NOT_SUPPORTED"
            source = "judge " + str(statuses)
        want = "SUPPORTED" if labels[c["id"]] == "Y" else "NOT_SUPPORTED"
        ok = verdict == want
        agree += ok
        if not ok:
            misses.append(c["id"])
        print("MATCH" if ok else "MISS", c["id"], "| combined:", verdict, "| hand:", want, "|", source)
    print(f"\n{agree}/{len(claims)} agree")
    print("misses:", misses)


if __name__ == "__main__":
    main()
