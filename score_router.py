import json
import sys
from router import route

items = json.load(open(sys.argv[1]))
TYPE_PATH = {"text_count": "text", "unanswerable": "abstain"}
passed = 0
for it in items:
    path, got = route(it["q"])
    want_path = TYPE_PATH.get(it["type"], "pandas")
    exp = it["a"]
    try:
        ok_val = abs(float(got) - float(exp)) < 0.0005
    except (TypeError, ValueError):
        ok_val = str(got).strip().lower() == str(exp).strip().lower()
    ok = ok_val and path == want_path
    passed += ok
    print("PASS" if ok else "FAIL", it["id"], "| path", path, "(want", want_path + ")", "| got", got, "| want", exp)
print(f"\n{passed}/{len(items)} passed")
