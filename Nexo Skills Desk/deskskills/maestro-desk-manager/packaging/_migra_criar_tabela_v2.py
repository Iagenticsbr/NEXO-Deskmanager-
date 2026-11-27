"""IAG-42 MIGRACAO: cria a tabela nova Nexo_RFQ_Compras_v2, com o MESMO schema
original de 28 colunas (Campo26-53) que a Table 000003 tinha antes do incidente
(fonte: backups/IAG-42-TABLE3-20260928T155632/schema-000003.json).

Uso: python _migra_criar_tabela_v2.py [--apply]
Sem --apply, so mostra o payload que seria enviado (dry-run).
"""
import json, urllib.parse, urllib.request, ssl, sys
from _dm_conn import login, HOST_API, _req

APPLY = "--apply" in sys.argv

with open("backups/IAG-42-TABLE3-20260928T155632/schema-000003.json", "r", encoding="utf-8") as f:
    original = json.load(f)

colunas_originais = original["TColunas"]  # Campo26..Campo53, 28 colunas

# Recria as colunas no formato de ENTRADA da API (name vazio = a API atribui
# o proximo Campo automaticamente na ordem enviada; label/description mantidos).
colunas = []
for c in colunas_originais:
    colunas.append({
        "name": "",  # deixa a API atribuir Campo26, 27, 28... na mesma ordem
        "type": c.get("type", "text"),
        "label": c.get("label", ""),
        "description": c.get("description", ""),
        "grid": c.get("grid", "S"),
        "import": c.get("import", "S"),
        "export": c.get("export", "S"),
        "required": c.get("required", "N"),
        "Ex": "0",
    })

dados = {
    "TTableCMaestro": {
        "Chave": "",  # vazio = criar nova
        "Titulo": "Nexo_RFQ_Compras_v2",
        "App": "Panel",
        "Anexo": "N",
        "AISearch": "0",
        "AIRetorno": "0",
        "DispBIs": "0",
        "Kanban": "",
        "CamposExtras": "",
    },
    # TPerms no formato de ENTRADA (CodPerfil como string simples -- ver
    # armadilha #7 do fluxo-completo-rfq-testado.md: nunca reenviar o formato
    # de EXIBICAO aninhado de um GET anterior).
    "TPerms": [{"CodPerfil": "4", "criar": "S", "editar": "S", "excluir": "S", "exportar": "S", "tipoview": "0", "operador": "", "Ex": "0"}],
    "TColunas": colunas,
}

print("Colunas a criar: %d (labels: %s ... %s)" % (len(colunas), colunas[0]["label"], colunas[-1]["label"]))

if not APPLY:
    print("\nDRY-RUN: nao gravou nada. Rode com --apply para criar de verdade.")
    raise SystemExit(0)

t = login()
body = "Dados=" + urllib.parse.quote(json.dumps(dados, ensure_ascii=False)) + "&Menu=TablesCMaestro&App=Panel"
out = _req(HOST_API + "/TablesCMaestro", data=body,
    headers={"Authorization": t, "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"}, method="PUT")
print("PUT resp (chave da tabela criada):", out[:200])

with open("_migra_criar_tabela_v2_resultado.txt", "w", encoding="utf-8") as f:
    f.write(out)
