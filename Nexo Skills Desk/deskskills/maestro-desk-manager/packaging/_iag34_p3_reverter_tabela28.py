"""IAG-34 - reverter a adicao de colunas na tabela 28 (remover Campo33-35),
e confirmar se o acesso via /lista volta (teste rapido, sem esperar muito).
"""
import json, urllib.parse, time
from _dm_conn import login, _req, HOST_API
import requests

t = login()
H = {"Authorization": t, "Content-Type": "application/json"}

body = "Chave=000028&OrigemID=&App=Panel"
j = json.loads(_req(HOST_API + "/TablesCMaestro", data=body,
    headers={"Authorization": t, "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"}, method="POST"))
cols = j.get("TColunas", [])
tt = j.get("TTableCMaestro", {})
perms = j.get("TPerms", [])
print("Colunas atuais:", len(cols))

cols_revertido = [c for c in cols if c.get("name") not in ("Campo33", "Campo34", "Campo35")]
print("Colunas apos reversao:", len(cols_revertido))

dados = {"TTableCMaestro": tt, "TPerms": perms, "TColunas": cols_revertido}
body2 = "Dados=" + urllib.parse.quote(json.dumps(dados, ensure_ascii=False)) + "&Menu=TablesCMaestro&App=Panel"
out = _req(HOST_API + "/TablesCMaestro", data=body2,
    headers={"Authorization": t, "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"}, method="PUT")
print("PUT reversao:", out[:200])

time.sleep(5)
r2 = requests.post(HOST_API + "/TablesMaestro28/lista", headers=H, json={"Pesquisa": "", "Ativo": "1"}, timeout=20)
print("Teste pos-reversao:", r2.status_code, r2.text[:200])
with open("_iag34_reversao_resultado.txt", "w", encoding="utf-8") as f:
    f.write(r2.text[:300])
