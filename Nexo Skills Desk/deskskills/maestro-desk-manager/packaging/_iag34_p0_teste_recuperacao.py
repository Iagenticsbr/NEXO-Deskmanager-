"""IAG-34 - teste de recuperacao: ja faz tempo desde o rate-limit de criacao
de tabelas (sessao da IAG-31). Testar se criar 1 tabela simples agora
funciona (sem comprometer nada em produção -- tabela de teste isolada).
"""
import json, urllib.parse, time
from _dm_conn import login, HOST_API, _req
import requests

t = login()
H = {"Authorization": t, "Content-Type": "application/json"}

cols = [{"name": "", "type": "text", "label": "Teste", "description": "", "grid": "S",
         "import": "S", "export": "S", "required": "N", "Ex": "0"}]
dados = {
    "TTableCMaestro": {"Chave": "", "Titulo": "Teste_Recuperacao_IAG34", "App": "Panel",
        "Anexo": "N", "AISearch": "0", "AIRetorno": "0", "DispBIs": "0", "Kanban": "", "CamposExtras": ""},
    "TPerms": [{"CodPerfil": "4", "criar": "S", "editar": "S", "excluir": "S", "exportar": "S", "tipoview": "0", "operador": "", "Ex": "0"}],
    "TColunas": cols,
}
body = "Dados=" + urllib.parse.quote(json.dumps(dados, ensure_ascii=False)) + "&Menu=TablesCMaestro&App=Panel"
out = _req(HOST_API + "/TablesCMaestro", data=body,
    headers={"Authorization": t, "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"}, method="PUT")
chave = out.strip().strip('"')
print("Criada:", out)
tid_r = requests.post(HOST_API + "/TablesCMaestro", headers=H, json={"Chave": chave}, timeout=20)
tid = tid_r.json().get("TTableCMaestro", {}).get("ID")
print("ID:", tid, "| aguardando 15s...")
time.sleep(15)
r2 = requests.put(HOST_API + "/TablesMaestro%d" % tid, headers=H, json={"TTableMaestro": {"Chave": "", "Campo26": "teste"}}, timeout=20)
print("PUT teste:", r2.status_code, r2.text[:200])
with open("_iag34_teste_recuperacao.txt", "w", encoding="utf-8") as f:
    f.write("chave=%s id=%s resp=%s" % (chave, tid, r2.text[:300]))
