import json, re
for ch in ["8784", "8704", "8162", "8195", "8197", "8276"]:
    f = json.load(open("live/%s.json" % ch, encoding="utf-8"))
    print("=====", ch, "blocos:", len(f["config"]))
    print("  nomes:", [b["name"] for b in f["config"]])
    acts = set()
    for b in f["config"]:
        for k in ("jsonata", "condition", "expression"):
            v = b.get(k)
            if isinstance(v, str):
                acts.update(re.findall(r"acao['\"]?\s*[=:]+\s*['\"]([A-Za-z_ ]+)['\"]", v))
        if b["name"].startswith("CASE_") or b["name"].startswith("IF_"):
            pass
    print("  acoes:", sorted(acts))
    cases = [b["name"] for b in f["config"] if b["name"].startswith("CASE_")]
    print("  cases:", cases)
