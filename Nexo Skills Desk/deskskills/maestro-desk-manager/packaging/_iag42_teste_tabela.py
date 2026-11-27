"""Cria uma tabela de TESTE descartavel (Nexo_TESTE_Delay_DELETEME) via API,
no formato do import.js, para o usuario verificar se aparece no painel.
Se aparecer -> criacao via API funciona e o sumico da 000003 foi efeito da EDICAO.
Se nao aparecer -> pode ser delay/cache do painel (esperar/refresh) ou a criacao
via API nao reflete no painel.
Reporta a chave criada. NAO apaga automaticamente (usuario confere primeiro).
"""
import json, urllib.parse, urllib.request, ssl
from _dm_conn import login, HOST_API

t = login()
CTX = ssl.create_default_context()

colunas = [
    {"name": "", "type": "text", "label": "Nome",  "description": "", "grid": "S", "import": "S", "export": "S", "required": "N", "Ex": "0"},
    {"name": "", "type": "text", "label": "Valor", "description": "", "grid": "S", "import": "S", "export": "S", "required": "N", "Ex": "0"},
]
dados = {
    "TTableCMaestro": {
        "Chave": "", "Titulo": "Nexo_TESTE_Delay_DELETEME", "App": "Panel",
        "Anexo": "N", "AISearch": "0", "AIRetorno": "0", "DispBIs": "0",
        "Kanban": "", "CamposExtras": "",
    },
    "TPerms": [{"CodPerfil": "4", "criar": "S", "editar": "S", "excluir": "S", "exportar": "S", "tipoview": "0", "operador": "", "Ex": "0"}],
    "TColunas": colunas,
}
body = "Dados=" + urllib.parse.quote(json.dumps(dados, ensure_ascii=False)) + "&Menu=TablesCMaestro&App=Panel"
r = urllib.request.Request(HOST_API + "/TablesCMaestro", data=body.encode(),
    headers={"Authorization": t, "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"}, method="PUT")
with urllib.request.urlopen(r, context=CTX, timeout=40) as resp:
    out = resp.read().decode("utf-8", errors="replace")
print("PUT resp (chave criada):", out[:100])
print("NOME NO PAINEL: Nexo_TESTE_Delay_DELETEME")
