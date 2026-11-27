import json, glob, re
for fn in sorted(glob.glob("live/8*.json")):
    f = json.load(open(fn, encoding="utf-8"))
    for b in f["config"]:
        s = b.get("jsonata", "") or ""
        if "TablesMaestro28" in s or "_rows(H, 28)" in s or "range(1, 1600)" in s:
            print(fn, b["name"], "| TablesMaestro28:", s.count("TablesMaestro28"), "| _rows(H, 28):", s.count("_rows(H, 28)"))
