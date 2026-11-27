import json
from _dm_conn import login, api_post, HOST_ENV

t = login()
out = {}
for endpoint, label in [("/Maestro/lista","maestros"),("/TablesCMaestro/lista","tables"),
                        ("/EmbedMaestro/lista","embeds"),("/CronMaestro/lista","crons")]:
    raw = api_post(t, endpoint, {"Pesquisa": "", "Ativo": "1", "Ordem": []},
                   extra={"App": "Panel", "Mobile": "false"}, host=HOST_ENV)
    j = json.loads(raw)
    out[label] = j.get("root", [])

with open("_inventario.json", "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=2)
print("SAVED", {k: len(v) for k, v in out.items()})
