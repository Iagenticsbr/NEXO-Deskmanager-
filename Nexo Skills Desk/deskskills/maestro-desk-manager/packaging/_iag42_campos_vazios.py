"""1) Le as 12 RFQs da 000003 (via webhook do 8195, que funciona) para ver quais
   Campos estao sempre vazios (candidatos ao snapshot sem alterar schema).
2) Apaga a tabela de teste 000024.
"""
import json, urllib.parse, urllib.request, ssl
from _dm_conn import login, api_post, HOST_ENV, HOST_API

t = login()
CTX = ssl.create_default_context()

# Ler RFQs direto da Table 3 pode estar bloqueado; tentamos, e se falhar usamos o que ja sabemos.
def lista(tid):
    body = "Dados=" + urllib.parse.quote(json.dumps({"Pesquisa": "", "Ativo": "1"})) + "&App=Panel"
    from _dm_conn import _req
    return _req(HOST_API + "/TablesMaestro%d/lista" % tid, data=body,
        headers={"Authorization": t, "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
                 "X-Requested-With": "XMLHttpRequest"}, method="POST")

raw = lista(3)
try:
    rows = json.loads(raw).get("root", [])
except Exception:
    rows = []
if rows and "erro" not in raw:
    print("Lidas %d RFQs direto da tabela." % len(rows))
    campos = ["Campo%d" % i for i in range(26, 54)]
    vazios = []
    for c in campos:
        if all(not str(r.get(c, "")).strip() for r in rows):
            vazios.append(c)
    print("Campos SEMPRE vazios nas 12 RFQs:", vazios)
else:
    print("Acesso direto a Table 3 ainda bloqueado (esperado). Resp:", raw[:80])

# apagar tabela de teste 000024
Hjson = {"Authorization": t, "Content-Type": "application/json"}
body = json.dumps({"Chave": "000024"}).encode()
r = urllib.request.Request(HOST_API + "/TablesCMaestro", data=("Dados=" + urllib.parse.quote(json.dumps({"TTableCMaestro": {"Chave": "000024"}})) + "&Menu=TablesCMaestro&App=Panel").encode(),
    headers={"Authorization": t, "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"}, method="DELETE")
try:
    with urllib.request.urlopen(r, context=CTX, timeout=30) as resp:
        print("DELETE tabela teste 000024:", resp.read().decode()[:80])
except Exception as e:
    print("DELETE 000024 erro:", str(e)[:100])
