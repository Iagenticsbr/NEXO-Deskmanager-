"""Cria a tabela Nexo_Perfis (perfis de acesso do Nexo). Tabela NOVA: nao mexe em schema de tabela de producao."""
import sys, json, urllib.parse
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
from _dm_conn import login, HOST_API, _req
APPLY = "--apply" in sys.argv
t = login()
HDR = {"Authorization": t, "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"}
j = json.loads(_req(HOST_API + "/TablesCMaestro", data="Chave=000028&OrigemID=&App=Panel", headers=HDR, method="POST"))
perms = j.get("TPerms", [])
cols28 = j.get("TColunas", [])
print("tabela 28:", [(c.get("name"), c.get("label"), c.get("type")) for c in cols28])
def col(label, desc=""):
    return {"name": "", "type": "text", "label": label, "description": desc, "grid": "S", "import": "S", "export": "S", "required": "N", "Ex": "0"}
cols = [col("email"), col("nome"), col("chave_operador"), col("perfis_json", "lista JSON: master, comprador, gestor"),
        col("ativo", "S/N"), col("atualizado_em"), col("atualizado_por")]
dados = {"TTableCMaestro": {"Chave": "", "Titulo": "Nexo_Perfis", "App": "Panel", "Anexo": "N", "AISearch": "0", "AIRetorno": "0", "DispBIs": "0", "Kanban": "", "CamposExtras": ""},
         "TPerms": perms if perms else [{"CodPerfil": "4", "criar": "S", "editar": "S", "excluir": "S", "exportar": "S", "tipoview": "0", "operador": "", "Ex": "0"}],
         "TColunas": cols}
if not APPLY:
    print("DRY-RUN"); raise SystemExit
body = "Dados=" + urllib.parse.quote(json.dumps(dados, ensure_ascii=False)) + "&Menu=TablesCMaestro&App=Panel"
out = _req(HOST_API + "/TablesCMaestro", data=body, headers=HDR, method="PUT")
print("resp:", out[:200])
open("perfis_tabela.txt", "w", encoding="utf-8").write(out)
