"""IAG-42: cria a tabela dedicada Nexo_RFQ_ConfigSnapshot (snapshot da config por RFQ).
Colunas: Campo26=ChaveRFQ, Campo27=Snapshot JSON, Campo28=Data.
Formato import.js (comprovado: reflete no painel). Uso: python _iag42_criar_snapshot_table.py [--apply]
"""
import json, urllib.parse, urllib.request, ssl, sys
from _dm_conn import login, HOST_API

APPLY = "--apply" in sys.argv
t = login()
CTX = ssl.create_default_context()

colunas = [
    {"name": "", "type": "text", "label": "ChaveRFQ",         "description": "Chave da RFQ (Nexo_RFQ_Compras.Campo27) — vincula o snapshot ao evento", "grid": "S", "import": "S", "export": "S", "required": "N", "Ex": "0"},
    {"name": "", "type": "text", "label": "Config Snapshot (JSON)", "description": "Snapshot da config de RFQ no momento da abertura (IAG-42)",           "grid": "N", "import": "S", "export": "S", "required": "N", "Ex": "0"},
    {"name": "", "type": "text", "label": "Data Snapshot",     "description": "Timestamp da gravacao do snapshot",                                     "grid": "S", "import": "S", "export": "S", "required": "N", "Ex": "0"},
]
dados = {
    "TTableCMaestro": {
        "Chave": "", "Titulo": "Nexo_RFQ_ConfigSnapshot", "App": "Panel",
        "Anexo": "N", "AISearch": "0", "AIRetorno": "0", "DispBIs": "0", "Kanban": "", "CamposExtras": "",
    },
    "TPerms": [{"CodPerfil": "4", "criar": "S", "editar": "S", "excluir": "S", "exportar": "S", "tipoview": "0", "operador": "", "Ex": "0"}],
    "TColunas": colunas,
}
body = "Dados=" + urllib.parse.quote(json.dumps(dados, ensure_ascii=False)) + "&Menu=TablesCMaestro&App=Panel"

if not APPLY:
    print("DRY-RUN: criaria Nexo_RFQ_ConfigSnapshot com 3 colunas. Rode com --apply."); raise SystemExit(0)

r = urllib.request.Request(HOST_API + "/TablesCMaestro", data=body.encode(),
    headers={"Authorization": t, "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"}, method="PUT")
with urllib.request.urlopen(r, context=CTX, timeout=40) as resp:
    out = resp.read().decode("utf-8", errors="replace")
print("PUT resp (chave criada):", out[:100])
