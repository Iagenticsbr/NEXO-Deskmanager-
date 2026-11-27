"""Diagnostico: por que o PUT em /TablesMaestro3 (dados) retornou erro 1.4?
Compara o header/contexto. O PARSE_GerarRFQ usa requests.put com headers
{Authorization, Content-Type: application/json} e json={TTableMaestro: row}.
Vamos replicar EXATAMENTE isso (o probe antigo usava o mesmo). Testa criar+apagar.
"""
import json, urllib.parse, urllib.request, ssl
from _dm_conn import login, _req, HOST_API

t = login()
CTX = ssl.create_default_context()
Hjson = {"Authorization": t, "Content-Type": "application/json"}

def put_json(tid, row):
    body = json.dumps({"TTableMaestro": row}).encode()
    r = urllib.request.Request(HOST_API + "/TablesMaestro%d" % tid, data=body, headers=Hjson, method="PUT")
    try:
        with urllib.request.urlopen(r, context=CTX, timeout=30) as resp:
            return resp.status, resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", errors="replace")

def lista(tid, q=""):
    body = "Dados=" + urllib.parse.quote(json.dumps({"Pesquisa": q, "Ativo": "1"})) + "&App=Panel"
    return json.loads(_req(HOST_API + "/TablesMaestro%d/lista" % tid, data=body,
        headers={"Authorization": t, "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
                 "X-Requested-With": "XMLHttpRequest"}, method="POST"))

import urllib.error
MARK = "RFQ-PROBE2-IAG42-DEL"
st, out = put_json(3, {"Chave": "", "Campo26": MARK, "Campo27": MARK, "Campo28": "probe2",
                       "Campo54": "{\"probe\":\"snap\"}"})
print("PUT status=%s resp=%s" % (st, out[:200]))
found = [x for x in lista(3, MARK).get("root", []) if str(x.get("Campo26")) == MARK]
if found:
    reg = found[0]
    print("Campo54 gravado? ->", repr(reg.get("Campo54")))
    # apagar
    body = json.dumps({"Chave": str(reg.get("Chave"))}).encode()
    r = urllib.request.Request(HOST_API + "/TablesMaestro3", data=body, headers=Hjson, method="DELETE")
    with urllib.request.urlopen(r, context=CTX, timeout=30) as resp:
        print("DELETE:", resp.read().decode()[:60])
else:
    print("registro nao encontrado")
