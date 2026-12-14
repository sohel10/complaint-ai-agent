import json
import subprocess

items = json.load(open("supervisor_tests.json"))
passed = 0
for it in items:
    out = subprocess.run(["python", "supervisor.py", it["q"]], capture_output=True, text=True).stdout.strip()
    first = out.splitlines()[0] if out else "(no output)"
    if it["type"] == "count":
        ok = first == str(it["a"])
    elif it["type"] == "unanswerable":
        ok = out.startswith("Not in the documents")
    else:
        ok = "[complaint " in out
    passed += ok
    print("PASS" if ok else "FAIL", it["id"], "|", first[:100])
print(f"{passed}/{len(items)} passed")
