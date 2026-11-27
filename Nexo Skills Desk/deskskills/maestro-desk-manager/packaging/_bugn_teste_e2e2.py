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

stamp = int(time.time())
bc = "TESTEBUGN2%d" % stamp
pac = "PAC-" + bc

itens = [
    {"nome": "[TESTE BUGN2] Notebook Dell", "qtd": "1", "val": "5000.00"},
    {"nome": "[TESTE BUGN2] Mochila para notebook", "qtd": "1", "val": "150.00"},
]
chaves_criadas = []
rcs_criadas = []
print("== 1. Criando RC com 2 itens no pacote %s ==" % pac)
for idx, it in enumerate(itens, start=1):
    suf = str(idx).zfill(2)
    rc_code = "RC-%s-%s" % (bc, suf)
    row = {"Chave": "", "Campo26": rc_code, "Campo27": it["nome"], "Campo28": it["qtd"], "Campo29": "baixa",
        "Campo30": it["val"], "Campo31": "TI", "Campo33": "Aberto", "Campo32": "Teste BUGN2 E2E",
        "Campo51": "ronaldo.bueno@iagentics.com.br", "Campo52": pac}
    r = requests.put(HOST_API + "/TablesMaestro1", headers=H, json={"TTableMaestro": row}, timeout=30)
    chave = r.text.strip().strip('"')
    chaves_criadas.append(chave)
    rcs_criadas.append(rc_code)
    print(" Criado:", rc_code, "chave=", chave)

print("\n== 2. Aprovando (via 8162, so a chave -01) ==")
r_aprovar = call(tok8162, {"acao": "Aprovar", "chave": rcs_criadas[0], "aprovador": "Teste BUGN2 E2E"})
print("Resposta:", json.dumps(r_aprovar, ensure_ascii=False)[:400])

print("\n== 3. Verificando snapshots gerados (tabela 25) ==")
r_snap = requests.post(HOST_API + "/TablesMaestro25/lista", headers=H, json={"Pesquisa": bc, "Ativo": "1"}, timeout=20)
rows_snap = (r_snap.json() or {}).get("root", [])
out = ["Snapshots encontrados: %d" % len(rows_snap)]
for x in rows_snap:
    out.append(" Chave=%s RFQ=%s" % (x.get("Chave"), x.get("Campo26")))

print("\n== 4. Convidando fornecedor usando a RFQ do item -01 ==")
rfq_item01 = "RFQ-%s-01" % bc
r_convite = call(tok8451, {"acao": "Convidar Fornecedor", "tipo": "mercado", "chave_cliente": "",
    "nome": "Fornecedor Teste BUGN2", "email": "ronaldo.bueno@iagentics.com.br",
    "motivo": "teste bugn2", "chaveRFQ": rfq_item01, "chaveRC": rcs_criadas[0],
    "item": itens[0]["nome"], "qtd": itens[0]["qtd"]})
out.append("\nConvidar Fornecedor resposta: %s" % json.dumps(r_convite, ensure_ascii=False)[:300])

print("\n== 5. Verificando RFQ_Fornecedores (tabela 6) -- Campo26 deve ser o PACOTE (sem sufixo) ==")
r_forn = requests.post(HOST_API + "/TablesMaestro6/lista", headers=H, json={"Pesquisa": bc, "Ativo": "1"}, timeout=20)
rows_forn = (r_forn.json() or {}).get("root", [])
out.append("Convites encontrados: %d" % len(rows_forn))
esperado_pac = "RFQ-" + bc
for x in rows_forn:
    campo26 = x.get("Campo26")
    out.append(" Chave=%s Campo26(deve ser pacote %s)=%s bate=%s" % (x.get("Chave"), esperado_pac, campo26, campo26 == esperado_pac))

texto = "\n".join(out)
with open("_bugn_teste_e2e2_saida.txt", "w", encoding="utf-8") as f:
    f.write(texto)
print(texto)

resultado = {
    "bc": bc, "pac": pac, "rcs_criadas": rcs_criadas, "chaves_rc": chaves_criadas,
    "chave_convite": rows_forn[0]["Chave"] if rows_forn else None,
}
with open("_bugn_teste_e2e2_resultado.json", "w", encoding="utf-8") as f:
    json.dump(resultado, f, ensure_ascii=False, indent=2)
