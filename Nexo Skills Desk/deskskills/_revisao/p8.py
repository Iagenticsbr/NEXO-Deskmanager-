import json
f = json.load(open("live/8784.json", encoding="utf-8"))
out = []
for b in f["config"]:
    if b["name"] in ("PARSE_SalvarComprador", "PARSE_RemoverComprador"):
        out.append("######## " + b["name"])
        out.append(b.get("jsonata", "")[:7000])
open("p8_out.txt", "w", encoding="utf-8").write("\n".join(out))
g = json.load(open("live/8238.json", encoding="utf-8"))
print([b["name"] for b in g["config"]])
