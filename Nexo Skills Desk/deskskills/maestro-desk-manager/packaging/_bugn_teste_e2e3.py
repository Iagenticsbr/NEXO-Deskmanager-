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

stamp = int(time.time())
bc = "TESTEBUGN3%d" % stamp
pac = "PAC-" + bc

itens = [
    {"nome": "[TESTE BUGN3] Cadeira ergonomica", "qtd": "5", "val": "3500.00"},
    {"nome": "[TESTE BUGN3] Mesa ajustavel", "qtd": "5", "val": "6000.00"},
    {"nome": "[TESTE BUGN3] Suporte de monitor duplo", "qtd": "5", "val": "1200.00"},
]
chaves_criadas = []
rcs_criadas = []
out = ["== 1. Criando RC com 3 itens no pacote %s ==" % pac]
for idx, it in enumerate(itens, start=1):
    suf = str(idx).zfill(2)
    rc_code = "RC-%s-%s" % (bc, suf)
    row = {"Chave": "", "Campo26": rc_code, "Campo27": it["nome"], "Campo28": it["qtd"], "Campo29": "baixa",
        "Campo30": it["val"], "Campo31": "TI", "Campo33": "Aberto", "Campo32": "Teste BUGN3 E2E",
        "Campo51": "ronaldo.bueno@iagentics.com.br", "Campo52": pac}
    r = requests.put(HOST_API + "/TablesMaestro1", headers=H, json={"TTableMaestro": row}, timeout=30)
    chave = r.text.strip().strip('"')
    chaves_criadas.append(chave)
    rcs_criadas.append(rc_code)
    out.append(" Criado: %s chave=%s" % (rc_code, chave))

out.append("\n== 2. Aprovando (via 8162, so a chave -01) ==")
r_aprovar = call(tok8162, {"acao": "Aprovar", "chave": rcs_criadas[0], "aprovador": "Teste BUGN3 E2E"})
out.append("Resposta: %s" % json.dumps(r_aprovar, ensure_ascii=False)[:300])

out.append("\n== 3. Convidando fornecedor (usando a RFQ do item -01) ==")
rfq_item01 = "RFQ-%s-01" % bc
r_convite = call(tok8451, {"acao": "Convidar Fornecedor", "tipo": "mercado", "chave_cliente": "",
    "nome": "Fornecedor Teste BUGN3", "email": "ronaldo.bueno@iagentics.com.br",
    "motivo": "teste bugn3", "chaveRFQ": rfq_item01, "chaveRC": rcs_criadas[0],
    "item": itens[0]["nome"], "qtd": itens[0]["qtd"]})
out.append("Convidar Fornecedor: %s" % json.dumps(r_convite, ensure_ascii=False)[:300])

out.append("\n== 4. Pegando o token de acesso do convite ==")
r_forn = requests.post(HOST_API + "/TablesMaestro6/lista", headers=H, json={"Pesquisa": bc, "Ativo": "1"}, timeout=20)
rows_forn = (r_forn.json() or {}).get("root", [])
forn_row = rows_forn[0] if rows_forn else {}
token_acesso = forn_row.get("Campo35", "")
out.append("TokenAcesso: %s..." % token_acesso[:20])

out.append("\n== 5. Chamando PARSE_Carregar (8474) com esse token ==")
r_carregar = call(tok8474, {"acao": "carregar", "t": token_acesso})
out.append("ok: %s | rfq: %s | item(primeiro): %s" % (r_carregar.get("ok"), r_carregar.get("rfq"), r_carregar.get("item")))
itens_pacote = json.loads(r_carregar.get("itens_pacote", "[]"))
out.append("itens_pacote retornados: %d" % len(itens_pacote))
for x in itens_pacote:
    out.append("  - %s (Qtd %s) chaveRFQItem=%s" % (x.get("item"), x.get("qtd"), x.get("chaveRFQItem")))

esperado_nomes = {it["nome"] for it in itens}
nomes_retornados = {x.get("item") for x in itens_pacote}
sucesso = esperado_nomes == nomes_retornados and len(itens_pacote) == 3
out.append("\nRESULTADO: %s" % sucesso)

texto = "\n".join(out)
with open("_bugn_teste_e2e3_saida.txt", "w", encoding="utf-8") as f:
    f.write(texto)
print(texto)

resultado = {"bc": bc, "pac": pac, "rcs_criadas": rcs_criadas, "chaves_rc": chaves_criadas,
             "chave_convite": forn_row.get("Chave"), "sucesso": sucesso}
with open("_bugn_teste_e2e3_resultado.json", "w", encoding="utf-8") as f:
    json.dump(resultado, f, ensure_ascii=False, indent=2)
