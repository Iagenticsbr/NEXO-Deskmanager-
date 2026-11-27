"""IAG-181 - teste E2E completo: cria RC->RFQ real, cria Cliente de teste com
categoria/CNPJ, confirma pagina publicada contem o HTML/JS novo, testa o
fluxo convidarSugeridos (reaproveitado) com um resultado vindo da busca
estruturada -- fecha o ciclo completo "buscar -> selecionar -> convidar".

Limpa os dados de teste no final.
"""
import json, time, re
import requests
from _dm_conn import login, HOST_API, HOST_ENV, api_post

WEBHOOKS = {}
def get_webhook(t, chave):
    if chave in WEBHOOKS:
        return WEBHOOKS[chave]
    raw = api_post(t, "/Maestro", {"Chave": chave}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
    tok = json.loads(raw)["TMaestro"]["Token"]
    WEBHOOKS[chave] = tok
    return tok

def call(tok, payload, timeout=40):
    r = requests.post(tok, headers={"Content-Type": "application/json"}, json=payload, timeout=timeout)
    try:
        return r.json()
    except Exception:
        return {"raw": r.text[:400]}

t = login()
H = {"Authorization": t, "Content-Type": "application/json"}
stamp = int(time.time())

print("== 1. Pagina publicada contem o HTML/JS novo? ==")
pub_url = "https://ue2pct2dnqdukbie6pcbshugcq0pkxcf.lambda-url.us-east-1.on.aws/?token=iagentics.8195.2g9PNn8d35woBLgVPfYyej7VAfOuaw3mGczBY4qECDpl71Xx2HZz4i661nDvsMWb&get=true"
r = requests.get(pub_url, timeout=30)
html = r.text
tem_busca_cadastro = "Buscar fornecedor cadastrado" in html
tem_func_busca = "function buscarFornecedorCadastro" in html
tem_func_cnpj = "function consultarCnpjCadastro" in html
print("Buscar fornecedor cadastrado presente:", tem_busca_cadastro)
print("funcao buscarFornecedorCadastro presente:", tem_func_busca)
print("funcao consultarCnpjCadastro presente:", tem_func_cnpj)

print("\n== 2. Criar Cliente de teste (categoria + CNPJ) ==")
CNPJ_TESTE = "11.444.777/0001-61"
NOME_TESTE = "Fornecedor E2E IAG181 %d" % stamp
rc_cli = requests.put(HOST_API + "/Clientes", headers=H, json={"TCliente": {
    "Chave": "", "Juridico": "S", "Fornecedor": "on",
    "Fantasia": NOME_TESTE, "RazaoSocial": NOME_TESTE + " LTDA",
    "Cnpj": CNPJ_TESTE, "Email": "iag181.e2e.%d@example.com" % stamp,
    "Observacoes": "Categoria: TI\nCadastro de teste E2E IAG-181."
}}, timeout=30)
chave_cliente = rc_cli.text.strip().strip('"')
print("Cliente de teste criado. Chave:", chave_cliente)

print("\n== 3. Criar RC (categoria TI) -> aprovar -> gerar RFQ ==")
rc_code = "RC-TESTE-E2E-IAG181-%d" % stamp
rc_row = {
    "Chave": "", "Campo26": rc_code, "Campo27": "[TESTE E2E IAG-181] Notebook",
    "Campo28": "2", "Campo29": "baixa", "Campo30": "4000.00",
    "Campo31": "TI", "Campo33": "Aberto", "Campo32": "Teste E2E IAG181",
    "Campo37": "TI", "Campo51": "ronaldo.bueno@iagentics.com.br",
}
r_rc = requests.put(HOST_API + "/TablesMaestro1", headers=H, json={"TTableMaestro": rc_row}, timeout=30)
print("RC criada:", rc_code, "| resp:", r_rc.text[:100])

tok8162 = get_webhook(t, "8162")
r_aprov = call(tok8162, {"acao": "Aprovar", "chave": rc_code, "aprovador": "Teste E2E IAG181"})
print("Aprovacao RC:", json.dumps(r_aprov, ensure_ascii=False)[:200])

tok8195 = get_webhook(t, "8195")
r_rfq = call(tok8195, {"acao": "GerarRFQ", "chaveRC": rc_code})
print("GerarRFQ:", json.dumps(r_rfq, ensure_ascii=False)[:200])
rfq_code = r_rfq.get("rfq")

ok_rfq = r_rfq.get("ok") == "S" and bool(rfq_code)
achou_cnpj = achou_categoria = convite_ok = False

if ok_rfq:
    print("\n== 4. Buscar fornecedor cadastrado por categoria 'TI' (pre-filtro da RC) ==")
    tok8451 = get_webhook(t, "8451")
    r_busca_cat = call(tok8451, {"acao": "Buscar Fornecedor Cadastro", "categoria": "TI"})
    lst_cat = json.loads(r_busca_cat.get("resultados_json", "[]"))
    achou_categoria = any(x.get("nome") == NOME_TESTE for x in lst_cat)
    print("Resultados por categoria:", len(lst_cat), "| achou:", achou_categoria)

    print("\n== 5. Buscar por CNPJ e convidar (fluxo completo buscar->convidar) ==")
    r_busca_cnpj = call(tok8451, {"acao": "Buscar Fornecedor Cadastro", "cnpj": CNPJ_TESTE})
    lst_cnpj = json.loads(r_busca_cnpj.get("resultados_json", "[]"))
    achou_cnpj = any(x.get("nome") == NOME_TESTE for x in lst_cnpj)
    print("Resultados por CNPJ:", len(lst_cnpj), "| achou:", achou_cnpj)

    if lst_cnpj:
        achado = lst_cnpj[0]
        r_convite = call(tok8451, {
            "acao": "Convidar Fornecedor", "tipo": "homologado", "chave_cliente": achado["chave"],
            "nome": achado["nome"], "email": achado["email"], "motivo": "teste e2e iag181",
            "chaveRFQ": rfq_code, "chaveRC": rc_code, "item": rc_row["Campo27"], "qtd": rc_row["Campo28"],
        })
        convite_ok = r_convite.get("success") == "true" or r_convite.get("ok") == "S"
        print("Convite enviado via fluxo de busca estruturada:", convite_ok, "| resp:", json.dumps(r_convite, ensure_ascii=False)[:200])
else:
    print("RFQ nao gerada -- pulando passos 4 e 5.")

print("\n== LIMPEZA ==")
# apaga RC, RFQ(26), convite(6), fup(10) relacionados + cliente de teste
def _rows(tid, q=""):
    rr = requests.post(HOST_API + "/TablesMaestro%d/lista" % tid, headers=H, json={"Pesquisa": q, "Ativo": "1"}, timeout=20)
    return (rr.json() or {}).get("root") or []

def _del(tid, chave):
    requests.delete(HOST_API + "/TablesMaestro%d" % tid, headers=H, json={"Chave": chave}, timeout=20)

restantes = 0
for rr in _rows(1, rc_code):
    if rr.get("Campo26") == rc_code:
        _del(1, rr["Chave"]); restantes += 1
if rfq_code:
    for rr in _rows(26, rfq_code):
        if rr.get("Campo27") == rfq_code:
            _del(26, rr["Chave"]); restantes += 1
    for rr in _rows(6, rfq_code):
        if rr.get("Campo26") == rfq_code:
            _del(6, rr["Chave"]); restantes += 1
    for rr in _rows(10, rfq_code):
        if rr.get("Campo26") == rfq_code:
            _del(10, rr["Chave"]); restantes += 1
    for rr in _rows(25, rfq_code):
        if rr.get("Campo26") == rfq_code:
            _del(25, rr["Chave"]); restantes += 1
requests.delete(HOST_API + "/Clientes", headers=H, json={"Chave": chave_cliente}, timeout=20)
print("Registros de teste removidos (RC/RFQ/convite/fup/snapshot):", restantes, "| Cliente de teste removido:", chave_cliente)

# confirmacao final de 0 residuos
residuos = len(_rows(1, rc_code)) + (len(_rows(26, rfq_code)) if rfq_code else 0)
print("Residuos remanescentes (deve ser 0):", residuos)

print("\n== RESUMO FINAL ==")
resumo = {
    "pagina_publicada_tem_busca_cadastro": tem_busca_cadastro,
    "pagina_publicada_tem_funcao_busca": tem_func_busca,
    "pagina_publicada_tem_funcao_cnpj": tem_func_cnpj,
    "rfq_gerada_ok": ok_rfq,
    "achou_por_categoria_TI": achou_categoria,
    "achou_por_cnpj": achou_cnpj,
    "convite_via_busca_estruturada_ok": convite_ok,
    "residuos_apos_limpeza": residuos,
}
print(json.dumps(resumo, indent=2, ensure_ascii=False))
print("\nRESULTADO_GERAL:", all([resumo[k] for k in resumo if k != "residuos_apos_limpeza"]) and residuos == 0)
