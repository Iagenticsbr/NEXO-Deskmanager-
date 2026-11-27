import json, re
f = json.load(open("live/8195.json", encoding="utf-8"))
b = next(x for x in f["config"] if x["name"] == "PARSE_Listar")
s = b["jsonata"]
open("p26_listar.py.txt", "w", encoding="utf-8").write(s)
print(len(s))
print([c for c in f["constants"] if "INDICE" in c["key"]])
for m in re.finditer(r"timeout=|time\.sleep|TablesMaestro28|indice|chaveOperador|chave_operador", s):
    print(m.start(), s[max(0, m.start()-60): m.start()+100].replace("\n", " "))
