"""IAG-172: cria a tabela nova Nexo_RFQ_SetupTemplates (templates de Setup de
formulario reutilizaveis, separados dos templates de e-mail da tabela 9).

Segue o MESMO padrao ja validado com sucesso na criacao da tabela 26
(_migra_criar_tabela_v2.py, IAG-42): PUT /TablesCMaestro, Chave="" (criar
nova), name="" nas colunas (API atribui CampoNN na ordem enviada), TPerms no
formato de ENTRADA (CodPerfil como string simples).

Schema (Campo26 em diante):
 Campo26 = Nome (texto, obrigatorio)
 Campo27 = Categoria (texto, opcional)
 Campo28 = Setup (JSON) -- {modelo_base, cabecalho, colunas, variar_por_fornecedor}
 Campo29 = Ativo (S/N)
 Campo30 = CriadoEm (data/hora texto)

Uso: python _iag172_criar_tabela_setuptemplates.py [--apply]
"""
import json, urllib.parse, sys
from _dm_conn import login, HOST_API, _req

APPLY = "--apply" in sys.argv

colunas = [
    {"name": "", "type": "text", "label": "Nome", "description": "Nome do template de setup", "grid": "S", "import": "S", "export": "S", "required": "S", "Ex": "0"},
    {"name": "", "type": "text", "label": "Categoria", "description": "Categoria opcional para facilitar a busca", "grid": "S", "import": "S", "export": "S", "required": "N", "Ex": "0"},
    {"name": "", "type": "text", "label": "Setup (JSON)", "description": "Objeto {modelo_base, cabecalho, colunas, variar_por_fornecedor} serializado em JSON", "grid": "N", "import": "S", "export": "S", "required": "S", "Ex": "0"},
    {"name": "", "type": "text", "label": "Ativo", "description": "S ou N", "grid": "S", "import": "S", "export": "S", "required": "N", "Ex": "0"},
    {"name": "", "type": "text", "label": "CriadoEm", "description": "Data/hora de criacao (texto)", "grid": "S", "import": "S", "export": "S", "required": "N", "Ex": "0"},
]

dados = {
    "TTableCMaestro": {
        "Chave": "",
        "Titulo": "Nexo_RFQ_SetupTemplates",
        "App": "Panel",
        "Anexo": "N",
        "AISearch": "0",
        "AIRetorno": "0",
        "DispBIs": "0",
        "Kanban": "",
        "CamposExtras": "",
    },
    "TPerms": [{"CodPerfil": "4", "criar": "S", "editar": "S", "excluir": "S", "exportar": "S", "tipoview": "0", "operador": "", "Ex": "0"}],
    "TColunas": colunas,
}

print("Colunas a criar: %d (labels: %s)" % (len(colunas), ", ".join(c["label"] for c in colunas)))
print(json.dumps(dados, ensure_ascii=False, indent=2))

if not APPLY:
    print("\nDRY-RUN: nao gravou nada. Rode com --apply para criar de verdade.")
    raise SystemExit(0)

t = login()
body = "Dados=" + urllib.parse.quote(json.dumps(dados, ensure_ascii=False)) + "&Menu=TablesCMaestro&App=Panel"
out = _req(HOST_API + "/TablesCMaestro", data=body,
    headers={"Authorization": t, "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"}, method="PUT")
print("PUT resp (chave da tabela criada):", out[:300])

with open("_iag172_criar_tabela_resultado.txt", "w", encoding="utf-8") as f:
    f.write(out)
