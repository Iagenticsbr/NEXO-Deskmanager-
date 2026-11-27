"""Mapeia os blocos do 8495: agrupa por CASE (acao), mede o tamanho (chars do jsonata)
de cada bloco, e soma por grupo funcional. Ajuda a decidir como partir em 2 Maestros
equilibrados abaixo do limite de 413.
"""
import json
from _dm_conn import login, api_post, HOST_ENV

t = login()
raw = api_post(t, "/Maestro", {"Chave": "8495"}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
tm = json.loads(raw)["TMaestro"]
fluxo = json.loads(tm["Fluxo"])

out = []
total = 0
sizes = {}
for b in fluxo["config"]:
    s = b.get("jsonata") or (b.get("request") if isinstance(b.get("request"), str) else json.dumps(b.get("request", "")))
    sz = len(s or "")
    sizes[b["name"]] = sz
    total += sz
out.append("TOTAL jsonata/request chars: %d | blocos: %d | tree_len=%d" % (total, len(fluxo["config"]), len(fluxo["tree"])))
out.append("")
# listar por tamanho
for name, sz in sorted(sizes.items(), key=lambda x: -x[1]):
    out.append("%6d  %s" % (sz, name))

# CASEs (acoes) presentes
out.append("")
out.append("CASEs (acoes):")
for b in fluxo["config"]:
    if b["name"].startswith("CASE_"):
        out.append("  %s -> %s" % (b["name"], b.get("statement", "")))

open("_8495_blocos.txt", "w", encoding="utf-8").write("\n".join(out))
print("ok - ver _8495_blocos.txt; total=%d" % total)
