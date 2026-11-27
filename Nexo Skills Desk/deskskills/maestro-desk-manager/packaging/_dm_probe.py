import json
from _dm_conn import login, api_post, HOST_ENV

t = login()
# Listar Maestros
raw = api_post(t, "/Maestro/lista", {"Pesquisa": "", "Ativo": "1", "Ordem": []},
               extra={"App": "Panel", "Mobile": "false"}, host=HOST_ENV)
try:
    j = json.loads(raw)
    print("TOTAL_MAESTROS", j.get("total"))
    for m in j.get("root", []):
        print("M", m.get("Chave"), "|", m.get("Nome"), "| Publicado", m.get("Publicado"))
except Exception as e:
    print("ERRO_PARSE", e)
    print(raw[:500])
