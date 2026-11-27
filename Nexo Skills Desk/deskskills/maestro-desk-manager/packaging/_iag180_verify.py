import json
from _dm_conn import login, api_post, HOST_ENV

M = "Para falar com o comprador, basta responder a este e-mail."
t = login()
for chave, bloco in [("8451", "PARSE_Provisionar_Fornecedor"), ("8495", "PARSE_EnviarNegociacao")]:
    raw = api_post(t, "/Maestro", {"Chave": chave},
                   extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
    fluxo = json.loads(json.loads(raw)["TMaestro"]["Fluxo"])
    b = next(x for x in fluxo["config"] if x["name"] == bloco)
    src = b.get("jsonata", "")
    print("%s / %s -> instrucao_presente=%s (ocorrencias=%d)" % (
        chave, bloco, M in src, src.count(M)))
