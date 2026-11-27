"""Descobre quantas colunas (CampoNN) a Table 000003 (RFQ_Compras) realmente suporta,
testando um PUT idempotente que grava um valor de teste em Campo54 num registro
NOVO e depois o remove — NAO, melhor: apenas consulta a definicao via /colunas se
existir, senao inspeciona um registro e reporta o maior CampoNN.
Aqui so INSPECIONA (nao grava). Reporta o maior Campo em uso e sugere o proximo livre.
"""
import json, urllib.parse
from _dm_conn import login, _req, HOST_API

t = login()
def post(endpoint, payload):
    body = "Dados=" + urllib.parse.quote(json.dumps(payload)) + "&App=Panel"
    return _req(HOST_API + endpoint, data=body,
        headers={"Authorization": t, "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
                 "X-Requested-With": "XMLHttpRequest"}, method="POST")

# tentar endpoint de definicao de colunas do TablesMaestro
for ep in ["/TablesCMaestro", "/TablesCMaestro/lista"]:
    try:
        r = post(ep, {"Pesquisa": "", "Ativo": "1"})
        j = json.loads(r)
        # procurar a table 000003
        rows = j.get("root", j if isinstance(j, list) else [])
        print("== %s ==" % ep)
        print(json.dumps(j, ensure_ascii=False)[:800])
        print()
    except Exception as e:
        print("%s -> ERRO %s" % (ep, str(e)[:100]))
