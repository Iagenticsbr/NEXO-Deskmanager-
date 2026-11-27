"""IAG-181 - teste do backend (8451): cria 2 Clientes de teste com
CNPJ/Observacoes(categoria), testa Buscar Fornecedor Cadastro (por
categoria, por nome, por CNPJ) e Consultar CNPJ Cadastro, depois limpa.
"""
import json, time
import requests
from _dm_conn import login, HOST_API, HOST_ENV, api_post

t = login()
H = {"Authorization": t, "Content-Type": "application/json"}

stamp = int(time.time())
CNPJ_TESTE = "11.222.333/0001-81"  # CNPJ valido de teste (digitos verificadores corretos)
NOME_TESTE = "Fornecedor Teste IAG181 %d" % stamp

print("== 1. Criar Cliente de teste (categoria Informatica, com CNPJ) ==")
r = requests.put(HOST_API + "/Clientes", headers=H, json={"TCliente": {
    "Chave": "", "Juridico": "S", "Fornecedor": "on",
    "Fantasia": NOME_TESTE, "RazaoSocial": NOME_TESTE + " LTDA",
    "Cnpj": CNPJ_TESTE, "Email": "iag181.teste.%d@example.com" % stamp,
    "Observacoes": "Categoria: Informatica\nFornecedor de teste automatizado IAG-181."
}}, timeout=30)
chave_cliente = r.text.strip().strip('"')
print("Cliente criado. Chave:", chave_cliente, "| resp:", r.text[:200])

tok8451 = json.loads(api_post(t, "/Maestro", {"Chave": "8451"}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV))["TMaestro"]["Token"]

def call(payload):
    rr = requests.post(tok8451, headers={"Content-Type": "application/json"}, json=payload, timeout=40)
    try:
        return rr.json()
    except Exception:
        return {"raw": rr.text[:400]}

print("\n== 2. Buscar por categoria 'Informatica' ==")
res = call({"acao": "Buscar Fornecedor Cadastro", "categoria": "Informatica"})
lst = json.loads(res.get("resultados_json", "[]"))
achou_por_categoria = any(x.get("nome") == NOME_TESTE for x in lst)
print("Total resultados:", len(lst), "| achou o fornecedor de teste:", achou_por_categoria)

print("\n== 3. Buscar por nome fantasia (parcial) ==")
res2 = call({"acao": "Buscar Fornecedor Cadastro", "nome": "IAG181"})
lst2 = json.loads(res2.get("resultados_json", "[]"))
achou_por_nome = any(x.get("nome") == NOME_TESTE for x in lst2)
print("Total resultados:", len(lst2), "| achou o fornecedor de teste:", achou_por_nome)

print("\n== 4. Buscar por CNPJ (com mascara, deve normalizar) ==")
res3 = call({"acao": "Buscar Fornecedor Cadastro", "cnpj": CNPJ_TESTE})
lst3 = json.loads(res3.get("resultados_json", "[]"))
achou_por_cnpj = any(x.get("nome") == NOME_TESTE for x in lst3)
print("Total resultados:", len(lst3), "| achou o fornecedor de teste:", achou_por_cnpj)
if lst3:
    print("Registro encontrado:", json.dumps(lst3[0], ensure_ascii=False))

print("\n== 5. Consultar CNPJ Cadastro (auto-preenchimento) ==")
res4 = call({"acao": "Consultar CNPJ Cadastro", "cnpj": CNPJ_TESTE.replace(".", "").replace("/", "").replace("-", "")})
print("Resposta:", json.dumps(res4, ensure_ascii=False))
preencheu_certo = res4.get("encontrado") == "S" and res4.get("nome") == NOME_TESTE

print("\n== 6. Buscar sem nenhum filtro (deve dar erro orientando) ==")
res5 = call({"acao": "Buscar Fornecedor Cadastro"})
print("Resposta:", json.dumps(res5, ensure_ascii=False))
erro_sem_filtro_ok = bool(res5.get("erro"))

print("\n== RESUMO ==")
resultado = {
    "achou_por_categoria": achou_por_categoria,
    "achou_por_nome": achou_por_nome,
    "achou_por_cnpj": achou_por_cnpj,
    "consultar_cnpj_preencheu_certo": preencheu_certo,
    "erro_sem_filtro_ok": erro_sem_filtro_ok,
}
print(json.dumps(resultado, indent=2))
with open("_iag181_teste_backend_resultado.json", "w", encoding="utf-8") as f:
    json.dump({"chave_cliente_teste": chave_cliente, **resultado}, f, indent=2)
print("\nRESULTADO_GERAL:", all(resultado.values()))
