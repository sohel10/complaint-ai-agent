"""VIN lookup path – pull all complaints for a specific VIN, summarise with Haiku."""
import re, pandas as pd, json, boto3

DATA = "data/processed/processed_20260928_030000.csv"
_df = None

def _load():
    global _df
    if _df is None:
        _df = pd.read_csv(DATA, low_memory=False)
    return _df

VIN_RE = re.compile(r'\b[A-HJ-NPR-Z0-9]{11,17}\b', re.IGNORECASE)

def extract_vin(question: str):
    m = VIN_RE.search(question)
    return m.group(0).upper() if m else None

def lookup(vin: str):
    df = _load()
    rows = df[df['vin'].str.upper() == vin.upper()] if 'vin' in df.columns else pd.DataFrame()
    if rows.empty:
        return {"answer": f"No complaints found for VIN {vin}.", "vin": vin, "count": 0, "claims": []}

    summaries = rows['summary'].dropna().tolist()
    count = len(summaries)

    # send up to 10 complaint summaries to Haiku for a readable summary
    sample = summaries[:10]
    prompt = (
        f"Here are {min(count, 10)} of {count} NHTSA complaints for VIN {vin}.\n\n"
        + "\n---\n".join(sample)
        + "\n\nSummarise the main problems reported for this vehicle. "
        "For each problem, include the ODI number and a short quote."
    )

    client = boto3.client("bedrock-runtime", region_name="us-east-1")
    resp = client.converse(
        modelId="us.anthropic.claude-haiku-4-5-20251001-v1:0",
        messages=[{"role": "user", "content": [{"text": prompt}]}],
        inferenceConfig={"maxTokens": 512, "temperature": 0}
    )
    answer = resp["output"]["message"]["content"][0]["text"]
    # chart data from filtered rows
    comp_counts = rows["component_family"].value_counts().head(10)
    chart_components = [{"name": str(k), "count": int(v)} for k, v in comp_counts.items()]
    year_counts = rows["complaint_year"].value_counts().sort_index()
    chart_years = [{"year": int(k), "count": int(v)} for k, v in year_counts.items()]
    severity = {
        "crashes": int(rows["crash"].sum()),
        "fires": int(rows["fire"].sum()),
        "injuries": int(rows["numberOfInjuries"].sum()),
        "deaths": int(rows["numberOfDeaths"].sum()),
    }
    return {"answer": answer, "vin": vin, "count": count, "claims": [],
            "chart_components": chart_components, "chart_years": chart_years, "severity": severity}
