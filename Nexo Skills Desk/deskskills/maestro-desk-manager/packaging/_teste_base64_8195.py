import json, time, base64, urllib.parse
from _dm_conn import login, api_post, raw_put, HOST_ENV

t = login()

fluxo_teste = {
    "config": [
        {"name": "BEGIN_init", "response_model": []},
        {"name": "PARSE_Teste", "jsonata": "#python,resultado!\ndef logica(memoria):\n return {\"teste\": \"ok456\"}\nresultado = logica(memoria)\n", "response_model": {"teste": ""}},
    ],
    "tree": "BEGIN_init;BEGIN_init.PARSE_Teste;",
    "constants": [],
    "cron": [],
}
fjson = json.dumps(fluxo_teste, ensure_ascii=False)
fb64 = base64.b64encode(urllib.parse.quote(fjson).encode()).decode()
dados2 = json.dumps({"TMaestro": {"Chave": "008195", "Fluxo": fb64, "Panel": "FluxoMConstrutor"}}, ensure_ascii=False)
body2 = "Dados=" + urllib.parse.quote(dados2) + "&Menu=FluxoMConstrutor&App=Ticket"
print("body2 len:", len(body2.encode()))

out = raw_put(t, "/Maestro", body2, host=HOST_ENV) if False else None
# raw_put espera dict form, nao string -- usar _req direto
from _dm_conn import _req
out = _req(HOST_ENV + "/Maestro", data=body2, headers={"Authorization": t, "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"}, method="PUT")
print("PUT:", out[:150])
time.sleep(2)
raw2 = api_post(t, "/Maestro", {"Chave": "8195"}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
d2 = json.loads(raw2)
print("Fluxo len apos:", len(d2["TMaestro"]["Fluxo"]))
print("conteudo:", repr(d2["TMaestro"]["Fluxo"][:200]))
