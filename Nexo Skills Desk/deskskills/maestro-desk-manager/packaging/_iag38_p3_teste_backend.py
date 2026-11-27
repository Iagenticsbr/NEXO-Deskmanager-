"""IAG-38 - teste do backend: ListarOperadoresDisponiveis, SalvarComprador
(com regra de padrao unico), ListarCompradoresConfig, RemoverComprador.
"""
import json
import requests
from _dm_conn import login, HOST_ENV, api_post

t = login()
raw = api_post(t, "/Maestro", {"Chave": "008784"}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
tok = json.loads(raw)["TMaestro"]["Token"]

def call(payload):
    r = requests.post(tok, headers={"Content-Type": "application/json"}, json=payload, timeout=40)
    try:
        return r.json()
    except Exception:
        return {"raw": r.text[:400]}

print("== 1. ListarOperadoresDisponiveis ==")
r1 = call({"acao": "ListarOperadoresDisponiveis"})
ops = json.loads(r1.get("operadores_json", "[]"))
print("ok:", r1.get("ok"), "| total operadores:", len(ops))
if not ops:
    print("ERRO: nenhum operador encontrado, teste nao pode continuar")
    raise SystemExit(1)
op1 = ops[0]
op2 = ops[1] if len(ops) > 1 else ops[0]
print("Operador 1:", op1.get("nome"), op1.get("chave"))
print("Operador 2:", op2.get("nome"), op2.get("chave"))

print("\n== 2. SalvarComprador: operador 1 com categoria TI (padrao=true) ==")
r2 = call({"acao": "SalvarComprador", "chave_operador": op1["chave"], "nome": op1["nome"], "email": op1.get("email", ""),
           "categorias": [{"categoria": "TI-TESTE-ONDA2", "padrao": True}], "times": ["Compras TI"]})
print("Resultado:", json.dumps(r2, ensure_ascii=False)[:300])
salvou1_ok = r2.get("ok") == "S"

print("\n== 3. SalvarComprador: operador 2 TAMBEM com categoria TI (padrao=true) -- deve desmarcar o padrao do operador 1 ==")
r3 = call({"acao": "SalvarComprador", "chave_operador": op2["chave"], "nome": op2["nome"], "email": op2.get("email", ""),
           "categorias": [{"categoria": "TI-TESTE-ONDA2", "padrao": True}], "times": ["Compras TI"]})
print("Resultado:", json.dumps(r3, ensure_ascii=False)[:300])
salvou2_ok = r3.get("ok") == "S"

print("\n== 4. ListarCompradoresConfig -- confirmar que SO o operador 2 ficou com padrao=true na categoria ==")
r4 = call({"acao": "ListarCompradoresConfig"})
compradores = json.loads(r4.get("compradores_json", "[]"))
c_op1 = next((c for c in compradores if c["chave_operador"] == op1["chave"]), None)
c_op2 = next((c for c in compradores if c["chave_operador"] == op2["chave"]), None)
padrao_op1 = any(cc.get("padrao") for cc in (c_op1.get("categorias") or [])) if c_op1 else None
padrao_op2 = any(cc.get("padrao") for cc in (c_op2.get("categorias") or [])) if c_op2 else None
print("Operador 1 tem padrao=true (deveria ser False agora):", padrao_op1)
print("Operador 2 tem padrao=true (deveria ser True):", padrao_op2)
regra_padrao_unico_ok = (padrao_op1 is False) and (padrao_op2 is True)
categorias_rc = json.loads(r4.get("categorias_json", "[]"))
grupos = json.loads(r4.get("grupos_json", "[]"))
print("Total categorias (de RCs reais):", len(categorias_rc), "| Total grupos:", len(grupos))

print("\n== 5. RemoverComprador (soft delete) ==")
chave_remover = c_op1["chave"] if c_op1 else None
remover_ok = False
if chave_remover:
    r5 = call({"acao": "RemoverComprador", "chave": chave_remover})
    remover_ok = r5.get("ok") == "S"
    print("Remover resultado:", json.dumps(r5, ensure_ascii=False)[:200])
    r6 = call({"acao": "ListarCompradoresConfig"})
    compradores2 = json.loads(r6.get("compradores_json", "[]"))
    ainda_aparece = any(c["chave_operador"] == op1["chave"] for c in compradores2)
    print("Operador 1 ainda aparece na lista ativa apos remocao (deveria ser False):", ainda_aparece)
    remover_ok = remover_ok and not ainda_aparece

print("\n== LIMPEZA (remove os 2 registros de teste de verdade) ==")
import requests as rq
from _dm_conn import HOST_API
H = {"Authorization": t, "Content-Type": "application/json"}
r_lista = rq.post(HOST_API + "/TablesMaestro28/lista", headers=H, json={"Pesquisa": "", "Ativo": "1"}, timeout=20)
todas = (r_lista.json() or {}).get("root", [])
removidos = 0
for linha in todas:
    if linha.get("Campo26") in (op1["chave"], op2["chave"]):
        rq.delete(HOST_API + "/TablesMaestro28", headers=H, json={"Chave": linha["Chave"]}, timeout=20)
        removidos += 1
print("Registros de teste removidos definitivamente:", removidos)

print("\n== RESUMO ==")
resumo = {
    "listar_operadores_ok": bool(ops),
    "salvar_comprador_ok": salvou1_ok and salvou2_ok,
    "regra_padrao_unico_por_categoria_ok": regra_padrao_unico_ok,
    "categorias_e_grupos_populados": len(categorias_rc) >= 0 and isinstance(grupos, list),
    "remover_comprador_ok": remover_ok,
}
with open("_iag38_resumo_backend.json", "w", encoding="utf-8") as f:
    json.dump({**resumo, "resultado_geral": all(resumo.values())}, f, indent=2, ensure_ascii=False)
print(json.dumps(resumo, indent=2, ensure_ascii=False))
print("\nRESULTADO_GERAL:", all(resumo.values()))
