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
tok8495 = get_webhook(t, "8495")
tok8162 = get_webhook(t, "8162")
tok8451 = get_webhook(t, "8451")
tok8474 = get_webhook(t, "8474")

# guarda config global original para restaurar no final
r0 = requests.post(HOST_API + "/TablesMaestro8/lista", headers=H, json={"Pesquisa": "", "Ativo": "1"}, timeout=20)
cfg_original = (r0.json() or {}).get("root", [{}])[0]
print("Config global ORIGINAL (para restaurar depois):", json.dumps(cfg_original)[:250])

# 1. configurar prazo_max_entrega = 7 (valor X) - agora usando o campo certo
r1 = call(tok8495, {"acao": "SalvarConfigRFQ", "prazo_max_entrega": "7", "min_cotacoes": "1"})
print("\n1. SalvarConfigRFQ (X: prazo_max_entrega=7):", json.dumps(r1)[:200])

r_check = requests.post(HOST_API + "/TablesMaestro8/lista", headers=H, json={"Pesquisa": "", "Ativo": "1"}, timeout=20)
cfg_check = (r_check.json() or {}).get("root", [{}])[0]
print("   Config global apos salvar: Campo9(prazo_max_entrega)=%s Campo2(min_cotacoes)=%s" % (cfg_check.get("Campo9"), cfg_check.get("Campo2")))

# 2. criar + aprovar RC + gerar RFQ
stamp = int(time.time())
rc_code = "RC-TESTE-IAG42-FIX-%d" % stamp
rc_row = {"Chave": "", "Campo26": rc_code, "Campo27": "[TESTE IAG-42 FIX] item",
    "Campo28": "1", "Campo29": "baixa", "Campo30": "50.00", "Campo31": "TI",
    "Campo33": "Aberto", "Campo32": "Teste IAG-42 Fix", "Campo51": "ronaldo.bueno@iagentics.com.br"}
r = requests.put(HOST_API + "/TablesMaestro1", headers=H, json={"TTableMaestro": rc_row}, timeout=30)
chave_rc = r.text.strip().strip('"')
print("\n2. RC criada:", rc_code, chave_rc)

call(tok8162, {"acao": "Aprovar", "chave": rc_code, "aprovador": "Teste IAG-42"})
r_rfq = call(tok8195, {"acao": "GerarRFQ", "chaveRC": rc_code})
rfq_code = r_rfq.get("rfq")
print("3. GerarRFQ:", json.dumps(r_rfq)[:200])

# 3. mudar a config global para Y=99 (depois da RFQ criada)
r2 = call(tok8495, {"acao": "SalvarConfigRFQ", "prazo_max_entrega": "99", "min_cotacoes": "1"})
print("\n4. SalvarConfigRFQ (Y: prazo_max_entrega=99, DEPOIS da RFQ):", json.dumps(r2)[:200])

# 4. convidar fornecedor + proposta com prazo 10 dias
call(tok8451, {"acao": "Convidar Fornecedor", "tipo": "mercado", "chave_cliente": "",
    "nome": "Fornecedor Teste IAG42 Fix", "email": "ronaldo.bueno@iagentics.com.br",
    "motivo": "teste", "chaveRFQ": rfq_code, "chaveRC": rc_code, "item": rc_row["Campo27"], "qtd": "1"})

r_dos = call(tok8195, {"acao": "Dossie", "chaveRFQ": rfq_code})
dos = json.loads(r_dos.get("dossie_json", "{}"))
forn = dos["fornecedores"][0]
r_forn_row = requests.post(HOST_API + "/TablesMaestro6/lista", headers=H, json={"Pesquisa": rfq_code, "Ativo": "1"}, timeout=20)
forn_row = next(x for x in (r_forn_row.json() or {}).get("root", []) if str(x.get("Chave")) == str(forn["chave"]))
token_acesso = forn_row.get("Campo35") or ""

call(tok8474, {"acao": "enviar_proposta", "t": token_acesso, "preco": "45.00", "prazo": "10", "condicao": "30 dias", "obs": "teste"})

# 5. MapaComparativo
r_mapa = call(tok8495, {"acao": "MapaComparativo", "chaveRFQ": rfq_code})
mapa = json.loads(r_mapa.get("mapa_json", "{}"))
prazo_usado = mapa.get("regras", {}).get("prazo_max_entrega")
conforme = mapa.get("propostas", [{}])[0].get("conforme_prazo")
print("\n5. MapaComparativo -> prazo_max_entrega usado:", prazo_usado, "| proposta(prazo=10) conforme_prazo:", conforme)
print("   Esperado SE snapshot funciona: prazo_max_entrega=7 (do momento da criacao), conforme_prazo=False (10>7)")
print("   Esperado SE NAO funciona: prazo_max_entrega=99, conforme_prazo=True (10<99)")

# restaurar config global original
if cfg_original:
    requests.put(HOST_API + "/TablesMaestro8", headers=H, json={"TTableMaestro": cfg_original}, timeout=30)
    print("\nConfig global restaurada ao valor original.")

with open("_check_iag42_fix_resultado.json", "w", encoding="utf-8") as f:
    json.dump({"rc_code": rc_code, "chave_rc": chave_rc, "rfq_code": rfq_code}, f)
