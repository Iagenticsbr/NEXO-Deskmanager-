"""Teste E2E completo da IAG-172 (task 5):
1. Gerar RFQ-A, montar setup 'servico_hora' e salvar via SalvarSetupRFQ.
2. Salvar esse setup como template.
3. Gerar RFQ-B (RC diferente), aplicar o template salvo via SalvarSetupRFQ.
4. Convidar fornecedor na RFQ-B, confirmar no Portal do Fornecedor (8474,
   PARSE_Carregar) que 'setup_rfq'/'campos_extras_config' retornam as
   colunas do setup da RFQ-B (servico_hora), NAO os campos extras globais.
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
tok8451 = get_webhook(t, "8451")
tok8474 = get_webhook(t, "8474")

stamp = int(time.time())

def criar_rc_e_rfq(sufixo):
    rc_code = "RC-TESTE-IAG172-E2E-%s-%d" % (sufixo, stamp)
    rc_row = {"Chave": "", "Campo26": rc_code, "Campo27": "[TESTE IAG-172 E2E] consultoria %s" % sufixo,
        "Campo28": "1", "Campo29": "baixa", "Campo30": "8000.00", "Campo31": "TI",
        "Campo33": "Aberto", "Campo32": "Teste IAG-172 E2E", "Campo51": "ronaldo.bueno@iagentics.com.br"}
    r = requests.put(HOST_API + "/TablesMaestro1", headers=H, json={"TTableMaestro": rc_row}, timeout=30)
    chave_rc = r.text.strip().strip('"')
    call(tok8162, {"acao": "Aprovar", "chave": rc_code, "aprovador": "Teste IAG-172 E2E"})
    r_rfq = call(tok8195, {"acao": "GerarRFQ", "chaveRC": rc_code})
    return rc_code, chave_rc, r_rfq.get("rfq")

print("== 1. RFQ-A: gerar + montar setup servico_hora ==")
rcA, chave_rcA, rfqA = criar_rc_e_rfq("A")
print("RFQ-A:", rfqA)

setup_servico_hora = {
    "modelo_base": "servico_hora",
    "cabecalho": [{"campo": "condicao_pagamento", "label": "Condicao de Pagamento", "tipo": "select", "opcoes": ["30 dias", "60 dias"], "obrigatorio": True}],
    "colunas": [
        {"campo": "valor_hora_junior", "label": "Valor-hora Junior", "tipo": "numero", "obrigatorio": True},
        {"campo": "valor_hora_pleno", "label": "Valor-hora Pleno", "tipo": "numero", "obrigatorio": True},
        {"campo": "valor_hora_senior", "label": "Valor-hora Senior", "tipo": "numero", "obrigatorio": True},
        {"campo": "horas_estimadas", "label": "Horas Estimadas", "tipo": "numero", "obrigatorio": True},
    ],
    "variar_por_fornecedor": False,
}
r_setup = call(tok8195, {"acao": "SalvarSetupRFQ", "chaveRFQ": rfqA, "setup": json.dumps(setup_servico_hora, ensure_ascii=False)})
print("SalvarSetupRFQ (RFQ-A):", json.dumps(r_setup))

print("\n== 2. Salvar como template ==")
nome_tpl = "Template E2E Servico Hora %d" % stamp
r_tpl = call(tok8195, {"acao": "SalvarTemplateSetup", "nomeTemplate": nome_tpl, "categoriaTemplate": "TI",
    "setup": json.dumps(setup_servico_hora, ensure_ascii=False)})
print("SalvarTemplateSetup:", json.dumps(r_tpl))
chave_template = r_tpl.get("chave")

print("\n== 3. RFQ-B: gerar (RC diferente) + aplicar o template salvo ==")
rcB, chave_rcB, rfqB = criar_rc_e_rfq("B")
print("RFQ-B:", rfqB)

r_list = call(tok8195, {"acao": "ListarTemplatesSetup"})
templates = json.loads(r_list.get("templates_json", "[]"))
tpl_achado = next((x for x in templates if x.get("chave") == chave_template), None)
print("Template encontrado na listagem?", bool(tpl_achado))
setup_do_template = json.loads(tpl_achado["setup"]) if tpl_achado else None

r_setupB = call(tok8195, {"acao": "SalvarSetupRFQ", "chaveRFQ": rfqB, "setup": json.dumps(setup_do_template, ensure_ascii=False)})
print("SalvarSetupRFQ (RFQ-B, usando o template):", json.dumps(r_setupB))

print("\n== 4. Convidar fornecedor na RFQ-B e verificar o Portal do Fornecedor ==")
call(tok8451, {"acao": "Convidar Fornecedor", "tipo": "mercado", "chave_cliente": "",
    "nome": "Fornecedor Teste IAG172 E2E", "email": "ronaldo.bueno@iagentics.com.br",
    "motivo": "teste", "chaveRFQ": rfqB, "chaveRC": rcB, "item": "consultoria B", "qtd": "1"})

r_forn_row = requests.post(HOST_API + "/TablesMaestro6/lista", headers=H, json={"Pesquisa": rfqB, "Ativo": "1"}, timeout=20)
forn_rows = (r_forn_row.json() or {}).get("root", [])
forn_row = next((x for x in forn_rows if str(x.get("Campo26")) == rfqB), None)
token_acesso = forn_row.get("Campo35") if forn_row else ""
print("Token de acesso do fornecedor (RFQ-B):", (token_acesso or "")[:20], "...")

r_carregar = call(tok8474, {"acao": "carregar", "t": token_acesso})
print("\nPARSE_Carregar (Portal do Fornecedor) resposta:")
print(" ok:", r_carregar.get("ok"), "| rfq:", r_carregar.get("rfq"))
setup_rfq_retornado = json.loads(r_carregar.get("setup_rfq", "{}"))
campos_extras_retornados = json.loads(r_carregar.get("campos_extras_config", "[]"))
print(" setup_rfq.modelo_base:", setup_rfq_retornado.get("modelo_base"))
print(" campos_extras_config (colunas que o fornecedor vai ver):")
for c in campos_extras_retornados:
    print("   -", c.get("label"), "(", c.get("tipo"), ", obrigatorio=", c.get("obrigatorio"), ")")

esperado_labels = {"Valor-hora Junior", "Valor-hora Pleno", "Valor-hora Senior", "Horas Estimadas"}
labels_retornados = {c.get("label") for c in campos_extras_retornados}
print("\nRESULTADO: campos do setup (servico_hora, via template) chegaram certos ao fornecedor?",
      esperado_labels == labels_retornados)

with open("_iag172_e2e_resultado.json", "w", encoding="utf-8") as f:
    json.dump({
        "rcA": rcA, "chave_rcA": chave_rcA, "rfqA": rfqA,
        "rcB": rcB, "chave_rcB": chave_rcB, "rfqB": rfqB,
        "chave_template": chave_template, "chave_fornecedor": forn_row.get("Chave") if forn_row else None,
    }, f)
print("\nEstado salvo para limpeza posterior.")
