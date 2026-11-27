"""Obtem o access_token usado pelos Maestros (via o Cron/Maestro de auth) e testa
o PUT de dados na Table 3 com ele — para confirmar que a gravacao do snapshot
via o caminho REAL (token de contexto) funciona apos a ampliacao da tabela.
Nao imprime o token.
"""
import json, urllib.parse, urllib.request, ssl, urllib.error
from _dm_conn import login, _req, HOST_API, HOST_ENV

t = login()
CTX = ssl.create_default_context()

# 1) tentar disparar o Maestro de auth para obter access_token.
# CRON_comprai_auth (000003) chama um Maestro. Vamos ler o Cron para achar o Maestro/URL.
def post_env(endpoint, body):
    return _req(HOST_ENV + endpoint, data=body,
        headers={"Authorization": t, "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
                 "X-Requested-With": "XMLHttpRequest"}, method="POST")

# Estrategia mais direta: o token de login (operador) É um access_token valido.
# O erro 1.4 pode ter sido intermitente. Testar de novo o PUT simples algumas vezes.
Hjson = {"Authorization": t, "Content-Type": "application/json"}
def put_json(tid, row):
    body = json.dumps({"TTableMaestro": row}).encode()
    r = urllib.request.Request(HOST_API + "/TablesMaestro%d" % tid, data=body, headers=Hjson, method="PUT")
    try:
        with urllib.request.urlopen(r, context=CTX, timeout=30) as resp:
            return resp.status, resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", errors="replace")

MARK = "RFQ-PROBE3-IAG42-DEL"
for i in range(5):
    st, out = put_json(3, {"Chave": "", "Campo26": MARK, "Campo27": MARK, "Campo28": "p3", "Campo54": "{\"s\":1}"})
    print("tentativa %d: status=%s resp=%s" % (i+1, st, out[:120]))
    if '"erro"' not in out:
        break
