"""Teste E2E da IAG-171: cria RC -> aprova -> convida fornecedor -> proposta
-> aprova cotacao (assim as 3 pessoas ficam preenchidas: requisitante,
aprovador gestor da RC, aprovador de compras) -> confirma que o Dossie
retorna as 3 pessoas certas e os dados completos da RC.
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
    except Exception: return {"raw": r.text[:400]}

t = login()
H = {"Authorization": t, "Content-Type": "application/json"}
tok8162 = get_webhook(t, "8162")
tok8451 = get_webhook(t, "8451")
tok8474 = get_webhook(t, "8474")
tok8495 = get_webhook(t, "8495")
tok8195 = get_webhook(t, "8195")

stamp = int(time.time())
rc_code = "RC-TESTEIAG171-%d" % stamp
out = ["== 1. Criando RC ==" ]
row = {"Chave": "", "Campo26": rc_code, "Campo27": "[TESTE IAG-171] Notebook Dell", "Campo28": "1", "Campo29": "baixa",
    "Campo30": "5000.00", "Campo31": "TI", "Campo33": "Aberto", "Campo32": "Requisitante Teste IAG171",
    "Campo48": "Notebook para novo colaborador", "Campo49": "Preferencia por marca ja homologada",
    "Campo45": "30 dias", "Campo46": "10", "Campo51": "requisitante.teste@iagentics.com.br"}
r = requests.put(HOST_API + "/TablesMaestro1", headers=H, json={"TTableMaestro": row}, timeout=30)
chave_rc = r.text.strip().strip('"')
out.append("RC criada: %s chave=%s" % (rc_code, chave_rc))

out.append("\n== 2. Aprovando (aprovador GESTOR da RC) ==")
r1 = call(tok8162, {"acao": "Aprovar", "chave": rc_code, "aprovador": "Gestor Aprovador Teste IAG171"})
out.append("Resp: %s" % json.dumps(r1)[:200])

rfq_code = rc_code.replace("RC-", "RFQ-", 1)
out.append("\n== 3. Convidando fornecedor ==")
r2 = call(tok8451, {"acao": "Convidar Fornecedor", "tipo": "mercado", "chave_cliente": "",
    "nome": "Fornecedor Teste IAG171", "email": "ronaldo.bueno@iagentics.com.br",
    "motivo": "teste", "chaveRFQ": rfq_code, "chaveRC": rc_code, "item": "Notebook Dell", "qtd": "1"})
out.append("Resp: %s" % json.dumps(r2)[:200])

r_forn = requests.post(HOST_API + "/TablesMaestro6/lista", headers=H, json={"Pesquisa": rc_code, "Ativo": "1"}, timeout=20)
forn_row = (r_forn.json() or {}).get("root", [{}])[0]
token_acesso = forn_row.get("Campo35", "")

out.append("\n== 4. Fornecedor envia proposta ==")
r3 = call(tok8474, {"acao": "enviar_proposta", "t": token_acesso, "preco": "4800.00", "prazo": "10", "condicao": "30 dias", "obs": "proposta teste"})
out.append("Resp: %s" % json.dumps(r3)[:250])

out.append("\n== 5. Mapa Comparativo ==")
r4 = call(tok8495, {"acao": "MapaComparativo", "chaveRFQ": rfq_code})
mapa = json.loads(r4.get("mapa_json", "{}")) if r4.get("ok") == "S" else {}
chave_proposta = mapa["propostas"][0]["chave"] if mapa.get("propostas") else None

out.append("\n== 6. Aprovando cotacao (aprovador de COMPRAS) ==")
r5 = call(tok8495, {"acao": "AprovarCotacao", "chaveRFQ": rfq_code, "chaveProposta": chave_proposta,
    "aprovador": "Comprador Aprovador Teste IAG171", "motivo": "melhor preco", "forcar": "S"})
out.append("Resp: %s" % json.dumps(r5)[:250])

out.append("\n== 7. Chamando Dossie (8195) e confirmando as 3 pessoas + dados da RC ==")
r6 = call(tok8195, {"acao": "Dossie", "chaveRFQ": rfq_code})
dos = json.loads(r6.get("dossie_json", "{}")) if r6.get("ok") == "S" else {}
q = dos.get("rfq", {})
out.append("requisitante: %s (esperado: Requisitante Teste IAG171)" % q.get("requisitante"))
out.append("aprovador_gestor: %s (esperado: Gestor Aprovador Teste IAG171)" % q.get("aprovador_gestor"))
out.append("aprovador_compras: %s (esperado: Comprador Aprovador Teste IAG171)" % q.get("aprovador_compras"))
out.append("justificativa: %s" % q.get("justificativa"))
out.append("observacoes: %s" % q.get("observacoes"))
out.append("condicao_pagamento: %s" % q.get("condicao_pagamento"))
out.append("prazo_entrega: %s" % q.get("prazo_entrega"))

sucesso = (q.get("requisitante") == "Requisitante Teste IAG171" and
           q.get("aprovador_gestor") == "Gestor Aprovador Teste IAG171" and
           q.get("aprovador_compras") == "Comprador Aprovador Teste IAG171")
out.append("\n=== RESULTADO: %s ===" % sucesso)

texto = "\n".join(out)
with open("_iag171_teste_e2e_saida.txt", "w", encoding="utf-8") as f:
    f.write(texto)
print(texto)

resultado = {"rc_code": rc_code, "chave_rc": chave_rc, "rfq_code": rfq_code,
             "chave_convite": str(forn_row.get("Chave")), "chave_proposta": chave_proposta, "sucesso": sucesso}
with open("_iag171_teste_e2e_resultado.json", "w", encoding="utf-8") as f:
    json.dump(resultado, f, ensure_ascii=False, indent=2)
