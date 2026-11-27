"""Teste E2E FINAL do BUG N-itens: fluxo COMPLETO com RC de 2 itens no
mesmo pacote, do inicio ao fim (RC -> aprovacao -> RFQ -> convite ->
proposta -> mapa -> aprovacao de cotacao -> OC), confirmando que TODOS os
itens do pacote avancam juntos em cada etapa.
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
    except Exception: return {"raw": r.text[:400]}

t = login()
H = {"Authorization": t, "Content-Type": "application/json"}
tok8162 = get_webhook(t, "8162")
tok8451 = get_webhook(t, "8451")
tok8474 = get_webhook(t, "8474")
tok8495 = get_webhook(t, "8495")

stamp = int(time.time())
bc = "TESTEBUGNFINAL%d" % stamp
pac = "PAC-" + bc

itens = [
    {"nome": "[TESTE BUGNFINAL] Impressora laser", "qtd": "1", "val": "2000.00"},
    {"nome": "[TESTE BUGNFINAL] Toner adicional", "qtd": "3", "val": "900.00"},
]
chaves_criadas = []
rcs_criadas = []
out = ["== 1. Criando RC com 2 itens no pacote %s ==" % pac]
for idx, it in enumerate(itens, start=1):
    suf = str(idx).zfill(2)
    rc_code = "RC-%s-%s" % (bc, suf)
    row = {"Chave": "", "Campo26": rc_code, "Campo27": it["nome"], "Campo28": it["qtd"], "Campo29": "baixa",
        "Campo30": it["val"], "Campo31": "TI", "Campo33": "Aberto", "Campo32": "Teste BUGNFINAL",
        "Campo51": "ronaldo.bueno@iagentics.com.br", "Campo52": pac}
    r = requests.put(HOST_API + "/TablesMaestro1", headers=H, json={"TTableMaestro": row}, timeout=30)
    chave = r.text.strip().strip('"')
    chaves_criadas.append(chave)
    rcs_criadas.append(rc_code)
    out.append(" Criado: %s chave=%s" % (rc_code, chave))

out.append("\n== 2. Aprovando (8162, so item -01) ==")
r1 = call(tok8162, {"acao": "Aprovar", "chave": rcs_criadas[0], "aprovador": "Teste BUGNFINAL"})
out.append("Resp: %s" % json.dumps(r1)[:200])

out.append("\n== 3. Convidando fornecedor (usando RFQ do item -01) ==")
rfq01 = "RFQ-%s-01" % bc
r2 = call(tok8451, {"acao": "Convidar Fornecedor", "tipo": "mercado", "chave_cliente": "",
    "nome": "Fornecedor Teste BUGNFINAL", "email": "ronaldo.bueno@iagentics.com.br",
    "motivo": "teste", "chaveRFQ": rfq01, "chaveRC": rcs_criadas[0], "item": itens[0]["nome"], "qtd": itens[0]["qtd"]})
out.append("Resp: %s" % json.dumps(r2)[:200])

r_forn = requests.post(HOST_API + "/TablesMaestro6/lista", headers=H, json={"Pesquisa": bc, "Ativo": "1"}, timeout=20)
forn_row = (r_forn.json() or {}).get("root", [{}])[0]
chave_convite = str(forn_row.get("Chave"))
token_acesso = forn_row.get("Campo35", "")

out.append("\n== 4. Fornecedor envia proposta (via 8474, enviar_proposta) ==")
r3 = call(tok8474, {"acao": "enviar_proposta", "t": token_acesso, "preco": "2500.00", "prazo": "10", "condicao": "30 dias", "obs": "proposta unica cobrindo os itens do pacote"})
out.append("Resp: %s" % json.dumps(r3)[:300])

out.append("\n== 5. Mapa Comparativo (8495, MapaComparativo) usando RFQ do item -01 ==")
r4 = call(tok8495, {"acao": "MapaComparativo", "chaveRFQ": rfq01})
mapa = json.loads(r4.get("mapa_json", "{}")) if r4.get("ok") == "S" else {}
out.append("ok=%s propostas=%d recomendada=%s" % (r4.get("ok"), len(mapa.get("propostas", [])), mapa.get("recomendada_fornecedor")))
chave_proposta = mapa["propostas"][0]["chave"] if mapa.get("propostas") else None

out.append("\n== 6. Aprovar Cotacao (8495) usando RFQ do item -01 ==")
r5 = call(tok8495, {"acao": "AprovarCotacao", "chaveRFQ": rfq01, "chaveProposta": chave_proposta,
    "aprovador": "Teste BUGNFINAL", "motivo": "melhor opcao", "forcar": "S"})
out.append("Resp: %s" % json.dumps(r5)[:300])

out.append("\n== 7. Verificando status das RFQs (tabela 26) apos AprovarCotacao ==")
r_rfqs = requests.post(HOST_API + "/TablesMaestro26/lista", headers=H, json={"Pesquisa": bc, "Ativo": "1"}, timeout=20)
rows_rfq = sorted((r_rfqs.json() or {}).get("root", []), key=lambda x: x.get("Campo27", ""))
todas_aprovadas = all(x.get("Campo33") == "Cotacao Aprovada" for x in rows_rfq) and len(rows_rfq) == 2
for x in rows_rfq:
    out.append(" RFQ=%s Status=%s" % (x.get("Campo27"), x.get("Campo33")))
out.append("Todas 'Cotacao Aprovada'? %s" % todas_aprovadas)

out.append("\n== 8. Empacotar OC (8495) usando RFQ do item -01 ==")
r6 = call(tok8495, {"acao": "EmpacotarOC", "chaveRFQ": rfq01})
out.append("Resp: %s" % json.dumps(r6)[:300])

out.append("\n== 9. Verificando OCs geradas (tabela 11) ==")
r_ocs = requests.post(HOST_API + "/TablesMaestro11/lista", headers=H, json={"Pesquisa": bc, "Ativo": "1"}, timeout=20)
rows_oc = sorted((r_ocs.json() or {}).get("root", []), key=lambda x: x.get("Campo27", ""))
todas_ocs = len(rows_oc) == 2
for x in rows_oc:
    out.append(" OC=%s RFQ=%s Item=%s Status=%s" % (x.get("Campo26"), x.get("Campo27"), x.get("Campo29"), x.get("Campo35")))
out.append("2 OCs geradas (1 por item)? %s" % todas_ocs)

sucesso_total = todas_aprovadas and todas_ocs
out.append("\n=== RESULTADO FINAL: %s ===" % sucesso_total)

texto = "\n".join(out)
with open("_bugn_teste_final_saida.txt", "w", encoding="utf-8") as f:
    f.write(texto)
print(texto)

resultado = {"bc": bc, "pac": pac, "rcs_criadas": rcs_criadas, "chaves_rc": chaves_criadas,
             "chave_convite": chave_convite, "chave_proposta": chave_proposta, "sucesso": sucesso_total}
with open("_bugn_teste_final_resultado.json", "w", encoding="utf-8") as f:
    json.dump(resultado, f, ensure_ascii=False, indent=2)
