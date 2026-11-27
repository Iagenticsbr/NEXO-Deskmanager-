import json
from _dm_conn import login, api_post, HOST_ENV

t = login()

def busca(term):
    raw = api_post(t, "/Maestro/lista", {"Pesquisa": term, "Ativo": "1", "Ordem": []},
                   extra={"App": "Panel", "Mobile": "false"}, host=HOST_ENV)
    j = json.loads(raw)
    return j.get("root", [])

seen = {}
for term in ["", "Nexo", "RC", "RFQ", "Master", "Alcada", "Config", "Spend", "Home", "MIA", "Portal", "Compras", "Central"]:
    for m in busca(term):
        seen[m["Chave"]] = m.get("Nome")

print("TOTAL_UNICOS", len(seen))
for c in sorted(seen):
    print("  ", c, "|", seen[c])
