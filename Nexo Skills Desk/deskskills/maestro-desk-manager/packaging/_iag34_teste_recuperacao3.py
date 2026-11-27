import json, urllib.parse, time
from _dm_conn import login, HOST_API, _req
import requests

t = login()
H = {"Authorization": t, "Content-Type": "application/json"}
nome_unico = "Teste_Recuperacao_IAG34_%d" % int(time.time())
cols = [{"name": "", "type": "text", "label": "Teste", "description": "", "grid": "S",
         "import": "S", "export": "S", "required": "N", "Ex": "0"}]
dados = {
    "TTableCMaestro": {"Chave": "", "Titulo": nome_unico, "App": "Panel",
        "Anexo": "N", "AISearch": "0", "AIRetorno": "0", "DispBIs": "0", "Kanban": "", "CamposExtras": ""},
    "TPerms": [{"CodPerfil": "4", "criar": "S", "editar": "S", "excluir": "S", "exportar": "S", "tipoview": "0", "operador": "", "Ex": "0"}],
    "TColunas": cols,
}
body = "Dados=" + urllib.parse.quote(json.dumps(dados, ensure_ascii=False)) + "&Menu=TablesCMaestro&App=Panel"
try:
    out = _req(HOST_API + "/TablesCMaestro", data=body, headers={"Authorization": t, "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"}, method="PUT")
except Exception as e:
    out = "ERRO: %s" % str(e)[:200]
resultado = ["Criada: %s" % out]
chave = out.strip().strip('"') if "erro" not in out.lower() and "ERRO" not in out else None
if chave:
    tid_r = requests.post(HOST_API + "/TablesCMaestro", headers=H, json={"Chave": chave}, timeout=20)
    tid = tid_r.json().get("TTableCMaestro", {}).get("ID")
    resultado.append("ID: %s" % tid)
    time.sleep(10)
    r2 = requests.put(HOST_API + "/TablesMaestro%d" % tid, headers=H, json={"TTableMaestro": {"Chave": "", "Campo26": "teste"}}, timeout=20)
    resultado.append("PUT teste: %d %s" % (r2.status_code, r2.text[:200]))
with open("_iag34_teste_recuperacao3.txt", "w", encoding="utf-8") as f:
    f.write("\n".join(resultado))
print("concluido")
