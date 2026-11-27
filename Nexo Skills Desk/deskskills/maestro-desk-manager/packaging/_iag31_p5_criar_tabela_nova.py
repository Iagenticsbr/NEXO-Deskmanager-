"""IAG-31 - correcao do bloqueio da Table 000005 (Config_Alcada_RC), causado
pela edicao de schema (adicao do Campo58) -- MESMO PADRAO JA RESOLVIDO no
INCIDENTE-000003 (Table 3, 29/09): criar tabela nova com schema idêntico,
migrar o(s) registro(s) via rota singular (nao bloqueada), repontar os
blocos que leem/gravam a tabela antiga para a nova.

Passo 1: criar Nexo_Alcada_Config_v2 com as MESMAS 37 colunas (36 originais +
Campo58 que acabamos de adicionar).
"""
import json, urllib.parse, sys
from _dm_conn import login, HOST_API, _req

APPLY = "--apply" in sys.argv
t = login()

body = "Chave=000005&OrigemID=&App=Panel"
j = json.loads(_req(HOST_API + "/TablesCMaestro", data=body,
    headers={"Authorization": t, "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"}, method="POST"))
cols = j.get("TColunas", [])
perms = j.get("TPerms", [])
print("Colunas atuais (com Campo58):", len(cols))

# monta colunas para a tabela NOVA: mesmos labels/tipos, SEM "name" (API atribui CampoNN em ordem)
novas_colunas = []
for c in cols:
    novas_colunas.append({
        "name": "", "type": c.get("type", "text"), "label": c.get("label", ""),
        "description": c.get("description", ""), "grid": c.get("grid", "N"),
        "import": c.get("import", "S"), "export": c.get("export", "S"),
        "required": c.get("required", "N"), "Ex": "0"
    })

dados = {
    "TTableCMaestro": {"Chave": "", "Titulo": "Nexo_Alcada_Config_v2", "App": "Panel",
        "Anexo": "N", "AISearch": "0", "AIRetorno": "0", "DispBIs": "0", "Kanban": "", "CamposExtras": ""},
    "TPerms": perms if perms else [{"CodPerfil": "4", "criar": "S", "editar": "S", "excluir": "S", "exportar": "S", "tipoview": "0", "operador": "", "Ex": "0"}],
    "TColunas": novas_colunas,
}
print("Vai criar tabela nova com %d colunas" % len(novas_colunas))

if not APPLY:
    print("\nDRY-RUN: nao criou nada. Rode com --apply.")
    raise SystemExit(0)

body2 = "Dados=" + urllib.parse.quote(json.dumps(dados, ensure_ascii=False)) + "&Menu=TablesCMaestro&App=Panel"
out = _req(HOST_API + "/TablesCMaestro", data=body2,
    headers={"Authorization": t, "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"}, method="PUT")
print("PUT resp (chave da tabela nova):", out[:200])
with open("_iag31_tabela_nova_resultado.txt", "w", encoding="utf-8") as f:
    f.write(out)
