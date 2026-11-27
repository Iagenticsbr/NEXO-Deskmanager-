import sys, json
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
from _dm_conn import login, api_post, HOST_ENV
t = login()
raw = api_post(t, "/Maestro/lista", {}, extra={"App": "Panel", "Mobile": "false"}, host=HOST_ENV)
open("lista_maestros.json", "w", encoding="utf-8").write(raw)
d = json.loads(raw)
print(type(d).__name__, list(d.keys())[:10] if isinstance(d, dict) else len(d))
rows = d.get("root") or d.get("Dados") or d.get("lista") or d if isinstance(d, dict) else d
print(str(d)[:1500])
