"""IAG-38 - Parte 1a: cria a tabela nova Nexo_Compradores_Config.

Segue o MESMO padrao ja validado com sucesso (IAG-172/IAG-42):
PUT /TablesCMaestro, Chave="" (criar nova), name="" nas colunas.

Schema (Campo26 em diante):
 Campo26 = chave_operador (Chave do Operador no Desk)
 Campo27 = nome_comprador (cache do nome)
 Campo28 = email_comprador (cache do email)
 Campo29 = categorias (JSON: [{categoria, padrao:bool}])
 Campo30 = times (JSON: array de nomes de Grupo)
 Campo31 = ativo (S/N)
 Campo32 = atualizado_em

Uso: python _iag38_p1a_criar_tabela.py [--apply]
"""
import json, urllib.parse, sys
from _dm_conn import login, HOST_API, _req

APPLY = "--apply" in sys.argv

colunas = [
    {"name": "", "type": "text", "label": "ChaveOperador", "description": "Chave do Operador no Desk Manager", "grid": "S", "import": "S", "export": "S", "required": "S", "Ex": "0"},
    {"name": "", "type": "text", "label": "NomeComprador", "description": "Nome do comprador (cache)", "grid": "S", "import": "S", "export": "S", "required": "S", "Ex": "0"},
    {"name": "", "type": "text", "label": "EmailComprador", "description": "E-mail do comprador (cache)", "grid": "S", "import": "S", "export": "S", "required": "N", "Ex": "0"},
    {"name": "", "type": "text", "label": "Categorias", "description": "JSON: lista de categorias atendidas, com flag de padrao", "grid": "N", "import": "S", "export": "S", "required": "N", "Ex": "0"},
    {"name": "", "type": "text", "label": "Times", "description": "JSON: lista de times (Grupos) atendidos", "grid": "N", "import": "S", "export": "S", "required": "N", "Ex": "0"},
    {"name": "", "type": "text", "label": "Ativo", "description": "S ou N", "grid": "S", "import": "S", "export": "S", "required": "N", "Ex": "0"},
    {"name": "", "type": "text", "label": "AtualizadoEm", "description": "Data/hora da ultima atualizacao (texto)", "grid": "S", "import": "S", "export": "S", "required": "N", "Ex": "0"},
]

dados = {
    "TTableCMaestro": {
        "Chave": "",
        "Titulo": "Nexo_Compradores_Config",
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

with open("_iag38_criar_tabela_resultado.txt", "w", encoding="utf-8") as f:
    f.write(out)
