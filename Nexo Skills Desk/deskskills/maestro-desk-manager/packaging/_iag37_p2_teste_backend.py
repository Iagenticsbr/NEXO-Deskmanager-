"""IAG-37 - teste do backend: cria 2 RCs aprovadas de categorias diferentes,
vincula um comprador a 1 categoria, confirma que Listar com chaveOperador
mostra so a categoria dele + fila_gestor_rcs com a outra; sem
chaveOperador/com papel=gestor continua mostrando tudo (retrocompatibilidade).
"""
import json, time
import requests
from _dm_conn import login, HOST_API, HOST_ENV, api_post

t = login()
H = {"Authorization": t, "Content-Type": "application/json"}

raw195 = api_post(t, "/Maestro", {"Chave": "8195"}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
tok8195 = json.loads(raw195)["TMaestro"]["Token"]
raw784 = api_post(t, "/Maestro", {"Chave": "008784"}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
tok8784 = json.loads(raw784)["TMaestro"]["Token"]

def call(tok, payload):
    r = requests.post(tok, headers={"Content-Type": "application/json"}, json=payload, timeout=40)
    try:
        return r.json()
    except Exception:
        return {"raw": r.text[:400]}

print("== 1. Operador real + vincular a categoria 'IAG37-TesteA' ==")
r_ops = call(tok8784, {"acao": "ListarOperadoresDisponiveis"})
ops = json.loads(r_ops.get("operadores_json", "[]"))
op = ops[0]
r_salvar = call(tok8784, {"acao": "SalvarComprador", "chave_operador": op["chave"], "nome": op["nome"], "email": op.get("email", ""),
                           "categorias": [{"categoria": "IAG37-TesteA", "padrao": True}], "times": []})
print("Comprador vinculado:", r_salvar.get("ok") == "S", "| operador:", op["nome"])

stamp = int(time.time())
print("\n== 2. Criar 2 RCs aprovadas (categoria A = do comprador, categoria B = de outro) ==")
rc_a = "RC-TESTE-IAG37A-%d" % stamp
rc_b = "RC-TESTE-IAG37B-%d" % stamp
for code, cat in ((rc_a, "IAG37-TesteA"), (rc_b, "IAG37-TesteB")):
    requests.put(HOST_API + "/TablesMaestro1", headers=H, json={"TTableMaestro": {
        "Chave": "", "Campo26": code, "Campo27": "[TESTE IAG-37] Item " + cat,
        "Campo28": "1", "Campo29": "baixa", "Campo30": "100.00", "Campo31": "TESTE",
        "Campo33": "Aprovado", "Campo32": "Teste IAG37", "Campo37": cat,
    }}, timeout=30)
print("RCs criadas:", rc_a, rc_b)

print("\n== 3. Listar COM chaveOperador (deve ver so categoria A, B vai pra fila_gestor_rcs) ==")
r_listar_comprador = call(tok8195, {"acao": "Listar", "chaveOperador": op["chave"], "papel": ""})
dados_comprador = json.loads(r_listar_comprador.get("dados_json", "{}"))
rcs_visiveis = [x["rc"] for x in dados_comprador.get("rcs_sem_rfq", [])]
fila_gestor = [x["rc"] for x in dados_comprador.get("fila_gestor_rcs", [])]
ve_a = rc_a in rcs_visiveis
nao_ve_b = rc_b not in rcs_visiveis
b_na_fila_gestor = rc_b in fila_gestor
filtro_aplicado = dados_comprador.get("filtro_aplicado") is True
print("Comprador ve RC-A:", ve_a, "| NAO ve RC-B na lista normal:", nao_ve_b, "| RC-B esta na fila_gestor:", b_na_fila_gestor, "| filtro_aplicado:", filtro_aplicado)

print("\n== 4. Listar com papel=gestor (deve ver TUDO, sem filtro) ==")
r_listar_gestor = call(tok8195, {"acao": "Listar", "chaveOperador": op["chave"], "papel": "gestor"})
dados_gestor = json.loads(r_listar_gestor.get("dados_json", "{}"))
rcs_gestor = [x["rc"] for x in dados_gestor.get("rcs_sem_rfq", [])]
gestor_ve_tudo = rc_a in rcs_gestor and rc_b in rcs_gestor
filtro_gestor_desligado = dados_gestor.get("filtro_aplicado") is False
print("Gestor ve as 2 RCs:", gestor_ve_tudo, "| filtro desligado para gestor:", filtro_gestor_desligado)

print("\n== 5. Listar SEM chaveOperador (retrocompatibilidade -- chamada antiga, deve ver tudo) ==")
r_listar_antigo = call(tok8195, {"acao": "Listar"})
dados_antigo = json.loads(r_listar_antigo.get("dados_json", "{}"))
rcs_antigo = [x["rc"] for x in dados_antigo.get("rcs_sem_rfq", [])]
retrocompat_ok = rc_a in rcs_antigo and rc_b in rcs_antigo
print("Chamada antiga (sem chaveOperador) ve as 2 RCs (retrocompat):", retrocompat_ok)

print("\n== LIMPEZA ==")
removidos = 0
for code in (rc_a, rc_b):
    r_check = requests.post(HOST_API + "/TablesMaestro1/lista", headers=H, json={"Pesquisa": code, "Ativo": "1"}, timeout=20)
    for row in (r_check.json() or {}).get("root", []):
        if row.get("Campo26") == code:
            requests.delete(HOST_API + "/TablesMaestro1", headers=H, json={"Chave": row["Chave"]}, timeout=20)
            removidos += 1
r_lista28 = requests.post(HOST_API + "/TablesMaestro28/lista", headers=H, json={"Pesquisa": "", "Ativo": "1"}, timeout=20)
for linha in (r_lista28.json() or {}).get("root", []):
    if linha.get("Campo26") == op["chave"]:
        requests.delete(HOST_API + "/TablesMaestro28", headers=H, json={"Chave": linha["Chave"]}, timeout=20)
        removidos += 1
print("Registros removidos:", removidos)

print("\n== RESUMO ==")
resumo = {
    "comprador_ve_categoria_dele": ve_a,
    "comprador_nao_ve_outra_categoria": nao_ve_b,
    "outra_categoria_vai_para_fila_gestor": b_na_fila_gestor,
    "flag_filtro_aplicado_true_para_comprador": filtro_aplicado,
    "gestor_ve_tudo": gestor_ve_tudo,
    "flag_filtro_aplicado_false_para_gestor": filtro_gestor_desligado,
    "retrocompatibilidade_chamada_antiga_ok": retrocompat_ok,
}
with open("_iag37_resumo_backend.json", "w", encoding="utf-8") as f:
    json.dump({**resumo, "resultado_geral": all(resumo.values())}, f, indent=2, ensure_ascii=False)
print(json.dumps(resumo, indent=2, ensure_ascii=False))
print("\nRESULTADO_GERAL:", all(resumo.values()))
