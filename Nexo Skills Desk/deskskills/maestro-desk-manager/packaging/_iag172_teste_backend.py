"""Teste das 3 acoes novas do 8195 (IAG-172 backend): SalvarSetupRFQ,
SalvarTemplateSetup, ListarTemplatesSetup. Cria uma RC+RFQ de teste minima
para ter uma chaveRFQ valida.
"""
import json, time, requests
from _dm_conn import login, HOST_API, HOST_ENV, api_post

WEBHOOKS = {}
def get_webhook(t, chave):
    if chave in WEBHOOKS: return WEBHOOKS[chave]
    raw = api_post(t, "/Maestro", {"Chave": chave}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
    tok = json.loads(raw)["TMaestro"]["Token"]
    WEBHOOKS[chave] = tok
    return tok

def call(tok, payload, timeout=40):
    r = requests.post(tok, headers={"Content-Type": "application/json"}, json=payload, timeout=timeout)
    try: return r.json()
    except Exception: return {"raw": r.text[:300]}

t = login()
H = {"Authorization": t, "Content-Type": "application/json"}
tok8195 = get_webhook(t, "8195")
tok8162 = get_webhook(t, "8162")

stamp = int(time.time())
rc_code = "RC-TESTE-IAG172-%d" % stamp
rc_row = {"Chave": "", "Campo26": rc_code, "Campo27": "[TESTE IAG-172] servico de consultoria",
    "Campo28": "1", "Campo29": "baixa", "Campo30": "5000.00", "Campo31": "TI",
    "Campo33": "Aberto", "Campo32": "Teste IAG-172", "Campo51": "ronaldo.bueno@iagentics.com.br"}
r = requests.put(HOST_API + "/TablesMaestro1", headers=H, json={"TTableMaestro": rc_row}, timeout=30)
chave_rc = r.text.strip().strip('"')
print("1. RC criada:", rc_code, chave_rc)

call(tok8162, {"acao": "Aprovar", "chave": rc_code, "aprovador": "Teste IAG-172"})
r_rfq = call(tok8195, {"acao": "GerarRFQ", "chaveRC": rc_code})
rfq_code = r_rfq.get("rfq")
print("2. GerarRFQ:", json.dumps(r_rfq)[:250])

# 3. testar SalvarSetupRFQ com um setup de "servico por hora"
setup_servico_hora = {
    "modelo_base": "servico_hora",
    "cabecalho": [
        {"campo": "condicao_pagamento", "label": "Condicao de Pagamento", "tipo": "select", "opcoes": ["30 dias", "60 dias"], "obrigatorio": True},
        {"campo": "responder_ate", "label": "Responder até", "tipo": "data", "obrigatorio": True},
    ],
    "colunas": [
        {"campo": "valor_hora_junior", "label": "Valor-hora Junior", "tipo": "numero", "obrigatorio": True},
        {"campo": "valor_hora_pleno", "label": "Valor-hora Pleno", "tipo": "numero", "obrigatorio": True},
        {"campo": "valor_hora_senior", "label": "Valor-hora Senior", "tipo": "numero", "obrigatorio": True},
        {"campo": "horas_estimadas", "label": "Horas Estimadas", "tipo": "numero", "obrigatorio": True},
    ],
    "variar_por_fornecedor": False,
}
r_setup = call(tok8195, {"acao": "SalvarSetupRFQ", "chaveRFQ": rfq_code, "setup": json.dumps(setup_servico_hora, ensure_ascii=False)})
print("\n3. SalvarSetupRFQ:", json.dumps(r_setup)[:250])

# 4. confirmar que gravou (ler direto da tabela 25)
r_snap = requests.post(HOST_API + "/TablesMaestro25/lista", headers=H, json={"Pesquisa": rfq_code, "Ativo": "1"}, timeout=20)
rows = (r_snap.json() or {}).get("root", [])
snap_gravado = json.loads(rows[0]["Campo27"]) if rows else {}
print("4. Snapshot gravado -> tem 'setup'?", "setup" in snap_gravado, "| modelo_base:", snap_gravado.get("setup", {}).get("modelo_base"))
print("   Config preservada (prazo_resposta ainda la)?", "prazo_resposta" in snap_gravado)

# 5. testar SalvarTemplateSetup
r_tpl = call(tok8195, {"acao": "SalvarTemplateSetup", "nomeTemplate": "Template Teste IAG-172 Servico Hora",
    "categoriaTemplate": "TI", "setup": json.dumps(setup_servico_hora, ensure_ascii=False)})
print("\n5. SalvarTemplateSetup:", json.dumps(r_tpl)[:250])
chave_template = r_tpl.get("chave")

# 6. testar ListarTemplatesSetup
r_list = call(tok8195, {"acao": "ListarTemplatesSetup"})
templates = json.loads(r_list.get("templates_json", "[]"))
print("\n6. ListarTemplatesSetup -> total:", len(templates))
achou = [x for x in templates if x.get("nome") == "Template Teste IAG-172 Servico Hora"]
print("   Template de teste encontrado na lista?", bool(achou))

with open("_iag172_teste_resultado.json", "w", encoding="utf-8") as f:
    json.dump({"rc_code": rc_code, "chave_rc": chave_rc, "rfq_code": rfq_code, "chave_template": chave_template}, f)
print("\nEstado salvo para limpeza posterior.")
