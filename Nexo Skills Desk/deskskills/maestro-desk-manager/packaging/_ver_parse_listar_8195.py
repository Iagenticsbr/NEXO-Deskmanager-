"""Le o Fluxo atual do Maestro 8195 e imprime o codigo completo do bloco
PARSE_Listar (para entender como ele monta rfqs / rcs_sem_rfq e como le a Table 3)."""
import json
from _dm_conn import login, api_post, HOST_ENV

t = login()
raw = api_post(t, "/Maestro", {"Chave": "8195"}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
fluxo = json.loads(json.loads(raw)["TMaestro"]["Fluxo"])

for b in fluxo["config"]:
    if b["name"] == "PARSE_Listar":
        print(b.get("jsonata", ""))
        break
else:
    print("Bloco PARSE_Listar nao encontrado. Blocos disponiveis:")
    print([b["name"] for b in fluxo["config"]])
