"""IAG-31 - tentar REVERTER a edicao de schema da tabela 5 (remover Campo58,
voltar as 36 colunas originais) para ver se o acesso direto volta.
"""
import json, urllib.parse, time
from _dm_conn import login, HOST_API, _req
import requests

t = login()
H = {"Authorization": t, "Content-Type": "application/json"}

j = json.loads(_req(HOST_API + "/TablesCMaestro", data="Chave=000005&OrigemID=&App=Panel",
    headers={"Authorization": t, "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"}, method="POST"))
cols = j.get("TColunas", [])
tt = j.get("TTableCMaestro", {})
perms = j.get("TPerms", [])
print("Colunas atuais:", len(cols))

cols_sem_58 = [c for c in cols if c.get("name") != "Campo58"]
print("Colunas apos remover Campo58:", len(cols_sem_58))

dados = {"TTableCMaestro": tt, "TPerms": perms, "TColunas": cols_sem_58}
body = "Dados=" + urllib.parse.quote(json.dumps(dados, ensure_ascii=False)) + "&Menu=TablesCMaestro&App=Panel"
out = _req(HOST_API + "/TablesCMaestro", data=body,
    headers={"Authorization": t, "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"}, method="PUT")
print("PUT resp:", out[:200])

time.sleep(10)
r2 = requests.post(HOST_API + "/TablesMaestro5/lista", headers=H, json={"Pesquisa": "", "Ativo": "1"}, timeout=20)
print("Teste pos-reversao:", r2.status_code, r2.text[:300])
with open("_iag31_reversao_resultado.txt", "w", encoding="utf-8") as f:
    f.write(r2.text[:500])
