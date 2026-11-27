"""IAG-37 - teste E2E final: pagina publicada tem os elementos do seletor
"Eu sou"/gestor + aviso de fila do gestor.
"""
import json
import requests
from _dm_conn import login, HOST_ENV, api_post

t = login()
raw = api_post(t, "/Maestro", {"Chave": "8195"}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
tok = json.loads(raw)["TMaestro"]["Token"]

pub = requests.post(tok, headers={"Content-Type": "application/json"}, json={}, timeout=30)
html = pub.text

checks = {
    "seletor_eu_sou_presente": 'id="nx_eu_sou"' in html,
    "checkbox_gestor_presente": 'id="nx_sou_gestor"' in html,
    "funcao_carregar_operadores": "function carregarOperadoresSeletor()" in html,
    "funcao_onchange_eu_sou": "function onChangeEuSou()" in html,
    "funcao_onchange_gestor": "function onChangeSouGestor()" in html,
    "box_aviso_fila_gestor": 'id="aviso_fila_gestor"' in html,
    "funcao_render_aviso": "function renderAvisoFilaGestor()" in html,
    "boot_envia_chaveoperador": "chaveOperador:chOp" in html,
}
with open("_iag37_resumo_e2e_front.json", "w", encoding="utf-8") as f:
    json.dump({**checks, "resultado_geral": all(checks.values())}, f, indent=2, ensure_ascii=False)
print(json.dumps(checks, indent=2, ensure_ascii=False))
print("\nRESULTADO_GERAL:", all(checks.values()))
