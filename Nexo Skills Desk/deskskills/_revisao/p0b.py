import json
d = json.load(open("lista_maestros.json", encoding="utf-8"))
print(d["total"], d["rodape"], len(d["root"]))
