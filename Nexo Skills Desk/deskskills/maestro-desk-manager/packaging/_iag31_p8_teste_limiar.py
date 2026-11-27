"""IAG-31 - testar o LIMIAR de colunas que causa o bloqueio: criar tabelas
com 10, 20, 30 colunas e verificar qual trava.
"""
import json, urllib.parse, time
from _dm_conn import login, HOST_API, _req
import requests

t = login()
H = {"Authorization": t, "Content-Type": "application/json"}
resultados = []

for n in (10, 20, 30):
    cols = [{"name": "", "type": "text", "label": "Campo%d" % i, "description": "", "grid": "N",
             "import": "S", "export": "S", "required": "N", "Ex": "0"} for i in range(n)]
    dados = {
        "TTableCMaestro": {"Chave": "", "Titulo": "Teste_Limiar_%d" % n, "App": "Panel",
            "Anexo": "N", "AISearch": "0", "AIRetorno": "0", "DispBIs": "0", "Kanban": "", "CamposExtras": ""},
        "TPerms": [{"CodPerfil": "4", "criar": "S", "editar": "S", "excluir": "S", "exportar": "S", "tipoview": "0", "operador": "", "Ex": "0"}],
        "TColunas": cols,
    }
    body = "Dados=" + urllib.parse.quote(json.dumps(dados, ensure_ascii=False)) + "&Menu=TablesCMaestro&App=Panel"
    out = _req(HOST_API + "/TablesCMaestro", data=body,
        headers={"Authorization": t, "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"}, method="PUT")
    chave = out.strip().strip('"')
    tid_r = requests.post(HOST_API + "/TablesCMaestro", headers=H, json={"Chave": chave}, timeout=20)
    tid = tid_r.json().get("TTableCMaestro", {}).get("ID")
    time.sleep(8)
    r2 = requests.put(HOST_API + "/TablesMaestro%d" % tid, headers=H, json={"TTableMaestro": {"Chave": "", "Campo26": "teste"}}, timeout=20)
    ok = "erro" not in r2.text
    resultados.append("n=%d chave=%s id=%s ok=%s resp=%s" % (n, chave, tid, ok, r2.text[:150]))
    print(resultados[-1])

with open("_iag31_teste_limiar.txt", "w", encoding="utf-8") as f:
    f.write("\n".join(resultados))
