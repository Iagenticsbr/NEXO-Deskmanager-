import sys, json, os
from dm_deploy import pull

d, fluxo, token = pull("8195")
os.makedirs("b1_live", exist_ok=True)
json.dump(fluxo, open("b1_live/8195_fluxo.json", "w", encoding="utf-8"), ensure_ascii=False)
print("tree paths:", len(fluxo["tree"].split(";")))
for b in fluxo["config"]:
    nm = b["name"]
    body = b.get("jsonata", "")
    open("b1_live/8195__%s.txt" % nm, "w", encoding="utf-8").write(body)
    print("%-32s %6d" % (nm, len(body)))
print("CONSTANTS:", [c["key"] for c in fluxo.get("constants", [])])
