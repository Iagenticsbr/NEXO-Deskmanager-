"""Teste E2E completo da IAG-46: fornecedor cola 20 linhas, deixa 80 em
branco, envia proposta parcial. Confirma gravacao correta (itens_cotados,
itens_nao_cotados, Status='Parcial').

Usa 25 itens reais (mais gerenciavel que 100 pra esse teste especifico,
ja que o limite de payload ja foi validado explicitamente na task 4) --
cota 5, deixa 20 em branco, pra provar o cenario de ENVIO PARCIAL de forma
clara e verificavel.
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

def call(tok, payload, timeout=60):
    r = requests.post(tok, headers={"Content-Type": "application/json"}, json=payload, timeout=timeout)
    try: return r.json()
    except Exception: return {"raw": r.text[:500]}

t = login()
H = {"Authorization": t, "Content-Type": "application/json"}
tok8162 = get_webhook(t, "8162")
tok8451 = get_webhook(t, "8451")
tok8474 = get_webhook(t, "8474")
tok8195 = get_webhook(t, "8195")

stamp = int(time.time())
bc = "TESTEIAG46PARCIAL%d" % stamp
pac = "PAC-" + bc
N_TOTAL = 25
N_COTADOS = 5

out = ["== 1. Criando RC com %d itens no pacote %s (via 8238-like direto na tabela 1) ==" % (N_TOTAL, pac)]
chaves_rc = []
rcs_criadas = []
for i in range(1, N_TOTAL + 1):
    suf = str(i).zfill(2)
    rc_i = "RC-%s-%s" % (bc, suf)
    row = {"Chave": "", "Campo26": rc_i, "Campo27": "[TESTE IAG46] Item %d" % i, "Campo28": "1", "Campo29": "baixa",
        "Campo30": "100.00", "Campo31": "TI", "Campo33": "Aberto", "Campo32": "Teste IAG46 Parcial",
        "Campo51": "ronaldo.bueno@iagentics.com.br", "Campo52": pac}
    r = requests.put(HOST_API + "/TablesMaestro1", headers=H, json={"TTableMaestro": row}, timeout=30)
    chaves_rc.append(r.text.strip().strip('"'))
    rcs_criadas.append(rc_i)
out.append("Criadas %d RCs no mesmo pacote." % len(rcs_criadas))

out.append("\n== 2. Aprovando (via 8162, so a chave -01) ==")
r1 = call(tok8162, {"acao": "Aprovar", "chave": rcs_criadas[0], "aprovador": "Teste IAG46 Parcial"})
out.append("Resp: %s" % json.dumps(r1)[:200])

out.append("\n== 3. Configurando Setup da RFQ (colunas: preco_unitario, prazo_entrega) via SalvarSetupRFQ ==")
rfq01 = "RFQ-%s-01" % bc
setup = {"modelo_base": "material", "cabecalho": [{"campo": "condicao_pagamento", "label": "Condicao de Pagamento", "tipo": "select", "opcoes": ["30 dias", "60 dias"], "obrigatorio": True}],
    "colunas": [{"campo": "preco_unitario", "label": "Preco Unitario", "tipo": "numero", "obrigatorio": True},
                {"campo": "prazo_entrega", "label": "Prazo de Entrega (dias)", "tipo": "numero", "obrigatorio": True}],
    "variar_por_fornecedor": False}
r_setup = call(tok8195, {"acao": "SalvarSetupRFQ", "chaveRFQ": rfq01, "setup": json.dumps(setup, ensure_ascii=False)})
out.append("Resp: %s" % json.dumps(r_setup)[:200])

out.append("\n== 4. Convidando fornecedor ==")
r2 = call(tok8451, {"acao": "Convidar Fornecedor", "tipo": "mercado", "chave_cliente": "",
    "nome": "Fornecedor Teste IAG46 Parcial", "email": "ronaldo.bueno@iagentics.com.br",
    "motivo": "teste", "chaveRFQ": rfq01, "chaveRC": rcs_criadas[0], "item": "Item 1", "qtd": "1"})
out.append("Resp: %s" % json.dumps(r2)[:200])

r_forn = requests.post(HOST_API + "/TablesMaestro6/lista", headers=H, json={"Pesquisa": bc, "Ativo": "1"}, timeout=20)
forn_row = (r_forn.json() or {}).get("root", [{}])[0]
token_acesso = forn_row.get("Campo35", "")
chave_convite = str(forn_row.get("Chave"))

out.append("\n== 5. Simulando o fornecedor carregando o portal (confirma itens_pacote + setup_rfq) ==")
r_carregar = call(tok8474, {"acao": "carregar", "t": token_acesso})
itens_pacote = json.loads(r_carregar.get("itens_pacote", "[]"))
setup_rfq = json.loads(r_carregar.get("setup_rfq", "{}"))
out.append("itens_pacote retornados: %d | colunas do setup: %s" % (len(itens_pacote), [c["campo"] for c in setup_rfq.get("colunas", [])]))

out.append("\n== 6. Fornecedor cola %d linhas, deixa %d em branco (envio PARCIAL) ==" % (N_COTADOS, N_TOTAL - N_COTADOS))
itens_json = []
for i, item in enumerate(itens_pacote, start=1):
    if i <= N_COTADOS:
        itens_json.append({"chaveRFQItem": item["chaveRFQItem"], "preco_unitario": "%.2f" % (50 + i), "prazo_entrega": str(5 + i)})
    else:
        itens_json.append({"chaveRFQItem": item["chaveRFQItem"], "preco_unitario": "", "prazo_entrega": ""})

r3 = call(tok8474, {"acao": "enviar_proposta", "t": token_acesso, "condicao": "30 dias",
    "obs": "Proposta parcial de teste - so os primeiros itens", "itens_json": json.dumps(itens_json, ensure_ascii=False)})
out.append("Resposta do envio: %s" % json.dumps(r3, ensure_ascii=False)[:300])

chave_proposta = r3.get("chave_proposta")
out.append("\n== 7. Confirmando gravacao (tabela 7) ==")
r_prop = requests.post(HOST_API + "/TablesMaestro7/lista", headers=H, json={"Pesquisa": bc, "Ativo": "1"}, timeout=20)
props = (r_prop.json() or {}).get("root", [])
prop_grav = next((x for x in props if str(x.get("Chave")) == str(chave_proposta)), None)
sucesso = False
if prop_grav:
    campo45 = json.loads(prop_grav.get("Campo45", "{}"))
    n_cotados = len(campo45.get("itens_cotados", []))
    n_nao_cotados = len(campo45.get("itens_nao_cotados", []))
    status = prop_grav.get("Campo33")
    out.append("Status gravado (Campo33): %s (esperado: Parcial)" % status)
    out.append("itens_cotados: %d (esperado %d)" % (n_cotados, N_COTADOS))
    out.append("itens_nao_cotados: %d (esperado %d)" % (n_nao_cotados, N_TOTAL - N_COTADOS))
    sucesso = (status == "Parcial" and n_cotados == N_COTADOS and n_nao_cotados == N_TOTAL - N_COTADOS)

out.append("\n=== RESULTADO: %s ===" % sucesso)
texto = "\n".join(out)
with open("_iag46_teste_e2e_parcial_saida.txt", "w", encoding="utf-8") as f:
    f.write(texto)
print(texto)

resultado = {"bc": bc, "chaves_rc": chaves_rc, "rcs_criadas": rcs_criadas, "chave_convite": chave_convite,
             "chave_proposta": chave_proposta, "sucesso": sucesso}
with open("_iag46_teste_e2e_parcial_resultado.json", "w", encoding="utf-8") as f:
    json.dump(resultado, f, ensure_ascii=False, indent=2)
