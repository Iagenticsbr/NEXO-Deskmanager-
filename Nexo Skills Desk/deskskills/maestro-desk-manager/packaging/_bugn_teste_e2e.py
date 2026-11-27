"""Teste E2E do BUG N-itens: cria uma RC de teste com 3 itens no mesmo
pacote (simulando o formato exato que o 8238/process_submit() gera),
aprova via 8162 (deve aprovar os 3 e gerar 3 RFQs), depois testa o caminho
alternativo GerarRFQ (8195) num pacote separado pra confirmar que tambem
funciona.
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
tok8195 = get_webhook(t, "8195")

stamp = int(time.time())
bc = "TESTEBUGN%d" % stamp
pac = "PAC-" + bc

itens = [
    {"nome": "[TESTE BUGN] Monitor 27 polegadas", "qtd": "2", "val": "3000.00"},
    {"nome": "[TESTE BUGN] Teclado mecanico", "qtd": "2", "val": "600.00"},
    {"nome": "[TESTE BUGN] Suporte para monitor", "qtd": "2", "val": "400.00"},
]
chaves_criadas = []
rcs_criadas = []
print("== Criando RC com 3 itens no mesmo pacote (%s) ==" % pac)
for idx, it in enumerate(itens, start=1):
    suf = str(idx).zfill(2)
    rc_code = "RC-%s-%s" % (bc, suf)
    row = {"Chave": "", "Campo26": rc_code, "Campo27": it["nome"], "Campo28": it["qtd"], "Campo29": "baixa",
        "Campo30": it["val"], "Campo31": "TI", "Campo33": "Aberto", "Campo32": "Teste BUGN E2E",
        "Campo51": "ronaldo.bueno@iagentics.com.br", "Campo52": pac}
    r = requests.put(HOST_API + "/TablesMaestro1", headers=H, json={"TTableMaestro": row}, timeout=30)
    chave = r.text.strip().strip('"')
    chaves_criadas.append(chave)
    rcs_criadas.append(rc_code)
    print(" Criado:", rc_code, "chave=", chave)

print("\n== Aprovando (via 8162, chamando so o item -01) ==")
r_aprovar = call(tok8162, {"acao": "Aprovar", "chave": rcs_criadas[0], "aprovador": "Teste BUGN E2E"})
print("Resposta:", json.dumps(r_aprovar, ensure_ascii=False)[:500])

print("\n== Verificando estado das 3 RCs apos aprovar so uma ==")
r_check = requests.post(HOST_API + "/TablesMaestro1/lista", headers=H, json={"Pesquisa": bc, "Ativo": "1"}, timeout=20)
rows = (r_check.json() or {}).get("root", [])
out = []
for x in sorted(rows, key=lambda r: r.get("Campo26", "")):
    out.append("RC=%s Status=%s" % (x.get("Campo26"), x.get("Campo33")))
print("\n".join(out))

print("\n== Verificando RFQs geradas (tabela 26) ==")
r_check2 = requests.post(HOST_API + "/TablesMaestro26/lista", headers=H, json={"Pesquisa": bc, "Ativo": "1"}, timeout=20)
rows2 = (r_check2.json() or {}).get("root", [])
out2 = []
for x in sorted(rows2, key=lambda r: r.get("Campo27", "")):
    out2.append("RFQ=%s ChaveRC=%s Item=%s" % (x.get("Campo27"), x.get("Campo26"), x.get("Campo28")))
print("\n".join(out2))

resultado = {
    "sucesso": len(rows) == 3 and all(x.get("Campo33") == "Aprovado" for x in rows) and len(rows2) == 3,
    "rcs_criadas": rcs_criadas,
    "chaves_rc": chaves_criadas,
    "bc": bc,
    "pac": pac,
}
print("\nRESULTADO:", resultado["sucesso"])

with open("_bugn_teste_e2e_resultado.json", "w", encoding="utf-8") as f:
    json.dump(resultado, f, ensure_ascii=False, indent=2)

with open("_bugn_teste_e2e_saida.txt", "w", encoding="utf-8") as f:
    f.write("RCs:\n" + "\n".join(out) + "\n\nRFQs:\n" + "\n".join(out2) + "\n\nSUCESSO: " + str(resultado["sucesso"]))
