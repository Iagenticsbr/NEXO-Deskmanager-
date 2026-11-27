"""Testa se a Table 000003 (RFQ_Compras) aceita um campo novo p/ snapshot (Campo54),
criando um registro de teste DESCARTAVEL, relendo e APAGANDO em seguida.
Nao toca em nenhuma RFQ real. Reporta ate qual CampoNN a tabela persiste.
"""
import json, urllib.parse
from _dm_conn import login, _req, HOST_API

t = login()
H = {"Authorization": t, "Content-Type": "application/json"}

def put(tid, row):
    import urllib.request, ssl
    body = json.dumps({"TTableMaestro": row}).encode()
    r = urllib.request.Request(HOST_API + "/TablesMaestro%d" % tid, data=body,
        headers=H, method="PUT")
    with urllib.request.urlopen(r, context=ssl.create_default_context(), timeout=30) as resp:
        return resp.read().decode("utf-8", errors="replace")

def lista(tid, q=""):
    body = "Dados=" + urllib.parse.quote(json.dumps({"Pesquisa": q, "Ativo": "1"})) + "&App=Panel"
    return json.loads(_req(HOST_API + "/TablesMaestro%d/lista" % tid, data=body,
        headers={"Authorization": t, "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
                 "X-Requested-With": "XMLHttpRequest"}, method="POST"))

def delete(tid, chave):
    import urllib.request, ssl
    body = json.dumps({"Chave": str(chave)}).encode()
    r = urllib.request.Request(HOST_API + "/TablesMaestro%d" % tid, data=body, headers=H, method="DELETE")
    with urllib.request.urlopen(r, context=ssl.create_default_context(), timeout=30) as resp:
        return resp.read().decode("utf-8", errors="replace")

MARK = "RFQ-PROBE-IAG42-DELETEME"
# cria registro de teste com Campo54 e Campo55 (snapshot candidatos)
row = {"Chave": "", "Campo26": MARK, "Campo27": MARK, "Campo28": "probe",
       "Campo54": "{\"probe\":\"snap54\"}", "Campo55": "probe55"}
r = put(3, row)
print("PUT resp:", r[:150])

# reler
found = [x for x in lista(3, MARK).get("root", []) if str(x.get("Campo26")) == MARK]
if not found:
    print("NAO ACHOU o registro de teste apos PUT."); raise SystemExit(1)
reg = found[0]
chave = reg.get("Chave")
print("REGISTRO chave=%s" % chave)
print("Campo54 persistiu? ->", repr(reg.get("Campo54")))
print("Campo55 persistiu? ->", repr(reg.get("Campo55")))
print("Colunas presentes:", sorted(reg.keys()))

# apagar o registro de teste
d = delete(3, chave)
print("DELETE resp:", d[:120])
# confirmar remocao
still = [x for x in lista(3, MARK).get("root", []) if str(x.get("Campo26")) == MARK]
print("REMOVIDO?", "SIM" if not still else "NAO (limpar manualmente chave=%s)" % chave)
