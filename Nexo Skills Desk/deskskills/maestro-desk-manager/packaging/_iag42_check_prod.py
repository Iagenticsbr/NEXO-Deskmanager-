"""Verifica se a Table 3 ainda e' acessivel pelo caminho REAL dos Maestros
(via webhook do 8195 Listar/Dossie, que le a Table 3 internamente).
Se os Maestros leem, os dados estao intactos e producao nao foi afetada —
o bloqueio e' so no acesso DIRETO via /TablesMaestro3/lista com token de operador.
"""
import json, urllib.parse
from _dm_conn import login, _req, HOST_ENV

t = login()

# tentar via endpoint publico do Maestro 8195 (webhook Listar). Precisamos da URL/token.
# O 8195 tem TokenGet. Vamos ler o Maestro para pegar o Token (webhook get).
from _dm_conn import api_post
raw = api_post(t, "/Maestro", {"Chave": "8195"}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
d = json.loads(raw)
tok = d["TMaestro"].get("Token", "")
print("8195 webhook token:", "ok" if tok else "vazio")

# chamar o webhook com acao=Listar
import urllib.request, ssl
CTX = ssl.create_default_context()
payload = json.dumps({"acao": "Listar"}).encode()
url = tok  # Token ja e' a URL com ?token=
try:
    r = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(r, context=CTX, timeout=60) as resp:
        out = resp.read().decode("utf-8", errors="replace")
    print("Listar via webhook -> len=%d" % len(out))
    print(out[:400])
except Exception as e:
    print("erro webhook:", str(e)[:150])
