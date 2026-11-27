import json
from _dm_conn import login, api_post, HOST_ENV

t = login()
def dump(endpoint, label, n=100):
    raw = api_post(t, endpoint, {"Pesquisa": "", "Ativo": "1", "Ordem": []},
                   extra={"App": "Panel", "Mobile": "false"}, host=HOST_ENV)
    j = json.loads(raw)
    root = j.get("root", [])
    print("== %s total=%s ==" % (label, j.get("total")))
    if root:
        print("  KEYS:", list(root[0].keys()))
    for m in root[:n]:
        print("  ", json.dumps(m, ensure_ascii=False)[:220])

dump("/Maestro/lista", "MAESTROS")
