import json, time
from _dm_conn import login, api_post, raw_put, HOST_ENV

t = login()
raw = api_post(t, "/Maestro", {"Chave": "8195"}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
d = json.loads(raw)
tm = d["TMaestro"]
print("Fluxo atual len:", len(tm["Fluxo"]))

fluxo_teste = {
    "config": [
        {"name": "BEGIN_init", "response_model": []},
        {"name": "PARSE_Teste", "jsonata": "#python,resultado!\ndef logica(memoria):\n return {\"teste\": \"ok123\"}\nresultado = logica(memoria)\n", "response_model": {"teste": ""}},
    ],
    "tree": "BEGIN_init;BEGIN_init.PARSE_Teste;",
    "constants": [],
    "cron": [],
}
tm["Fluxo"] = json.dumps(fluxo_teste, ensure_ascii=False)
body = json.dumps({"TMaestro": tm}, ensure_ascii=False)
print("body len:", len(body))
form = {"Dados": body, "Menu": "FluxoMConstrutor", "App": "Ticket"}
out = raw_put(t, "/Maestro", form, host=HOST_ENV)
print("PUT:", out[:150])
time.sleep(2)
raw2 = api_post(t, "/Maestro", {"Chave": "8195"}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
d2 = json.loads(raw2)
print("Fluxo len apos:", len(d2["TMaestro"]["Fluxo"]))
print("conteudo:", d2["TMaestro"]["Fluxo"][:200])
