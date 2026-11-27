import json
f = json.load(open("live/8238.json", encoding="utf-8"))
out = []
for b in f["config"]:
    if b["name"] in ("BEGIN_init", "PARSE_Config", "IF_MiniApp", "TRUE_MiniApp", "FALSE_MiniApp"):
        out.append("### " + b["name"] + " " + json.dumps({k: v for k, v in b.items() if k not in ("jsonata", "name")}, ensure_ascii=False)[:900])
        j = b.get("jsonata", "")
        out.append(j[:1500])
# chaves de config sem valores
pc = next(b for b in f["config"] if b["name"] == "PARSE_Config")
open("p14_out.txt", "w", encoding="utf-8").write("\n".join(out))
