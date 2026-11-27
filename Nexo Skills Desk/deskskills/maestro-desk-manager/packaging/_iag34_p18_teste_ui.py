"""IAG-34 - teste final da UI: pagina publicada confirma elementos da aba
Minhas Aprovacoes.
"""
import json
import requests
from _dm_conn import login, HOST_ENV, api_post

t = login()
raw = api_post(t, "/Maestro", {"Chave": "008784"}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
tok = json.loads(raw)["TMaestro"]["Token"]

pub = requests.post(tok, headers={"Content-Type": "application/json"}, json={}, timeout=30)
html = pub.text
checks = {
    "tem_aba_aprovacoes": 'data-tab="aprovacoes"' in html,
    "tem_campo_nome_aprovador": 'id="ap_nome_aprovador"' in html,
    "tem_lista_pendentes": 'id="ap_lista_pendentes"' in html,
    "tem_lista_equipe": 'id="ap_lista_equipe"' in html,
    "tem_funcao_aprovar": "function aprovarRC(" in html,
    "tem_funcao_reprovar": "function reprovarRC(" in html,
    "tem_funcao_delegar": "function delegarRC(" in html,
}
with open("_iag34_resumo_ui_final.json", "w", encoding="utf-8") as f:
    json.dump({**checks, "resultado_geral": all(checks.values())}, f, indent=2, ensure_ascii=False)
print(json.dumps(checks, indent=2, ensure_ascii=False))
print("\nRESULTADO_GERAL:", all(checks.values()))
