import json, re
f = json.load(open("live/8784.json", encoding="utf-8"))
b = next(x for x in f["config"] if x["name"] == "PARSE_DelegarAprovacaoIndicada")
s = b["jsonata"]
i = s.find("TablesMaestro21")
out = []
for m in re.finditer("TablesMaestro21", s):
    out.append(s[max(0, m.start()-900): m.start()+300])
open("p21_out.txt", "w", encoding="utf-8").write("\n=======\n".join(out))
