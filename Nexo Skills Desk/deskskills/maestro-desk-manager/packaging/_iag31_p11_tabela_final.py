"""IAG-31 - tentativa final: criar tabela pequena e simples dedicada so a
config de aprovador obrigatorio (2 colunas: ativo, atualizado_em), apos
intervalo maior de espera.
"""
import json, urllib.parse, time
from _dm_conn import login, HOST_API, _req
import requests

t = login()
H = {"Authorization": t, "Content-Type": "application/json"}

cols = [
    {"name": "", "type": "text", "label": "AprovadorObrigatorioAtivo", "description": "", "grid": "S",
     "import": "S", "export": "S", "required": "N", "Ex": "0"},
    {"name": "", "type": "text", "label": "AtualizadoEm", "description": "", "grid": "S",
     "import": "S", "export": "S", "required": "N", "Ex": "0"},
]
dados = {
    "TTableCMaestro": {"Chave": "", "Titulo": "Nexo_Config_AprovadorObrigatorio", "App": "Panel",
        "Anexo": "N", "AISearch": "0", "AIRetorno": "0", "DispBIs": "0", "Kanban": "", "CamposExtras": ""},
    "TPerms": [{"CodPerfil": "4", "criar": "S", "editar": "S", "excluir": "S", "exportar": "S", "tipoview": "0", "operador": "", "Ex": "0"}],
    "TColunas": cols,
}
body = "Dados=" + urllib.parse.quote(json.dumps(dados, ensure_ascii=False)) + "&Menu=TablesCMaestro&App=Panel"
out = _req(HOST_API + "/TablesCMaestro", data=body,
    headers={"Authorization": t, "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"}, method="PUT")
print("Criada:", out)
chave = out.strip().strip('"')
tid_r = requests.post(HOST_API + "/TablesCMaestro", headers=H, json={"Chave": chave}, timeout=20)
tid = tid_r.json().get("TTableCMaestro", {}).get("ID")
print("ID:", tid, "| aguardando 25s...")
time.sleep(25)
r2 = requests.put(HOST_API + "/TablesMaestro%d" % tid, headers=H, json={"TTableMaestro": {"Chave": "", "Campo26": "N", "Campo27": "2026-10-02"}}, timeout=20)
print("PUT teste:", r2.status_code, r2.text[:200])
with open("_iag31_tabela_final_resultado.txt", "w", encoding="utf-8") as f:
    f.write("chave=%s id=%s resp=%s" % (chave, tid, r2.text[:300]))
