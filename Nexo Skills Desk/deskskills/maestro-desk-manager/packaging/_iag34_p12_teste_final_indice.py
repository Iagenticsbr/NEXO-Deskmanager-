"""IAG-34 - teste final: tempo de resposta rapido + fluxo completo de criar
comprador novo e confirmar que o indice se auto-atualiza (aparece na
proxima listagem sem SCAN nenhum).
"""
import json, time, requests
from _dm_conn import login, HOST_API, HOST_ENV, api_post

t = login()
H = {"Authorization": t, "Content-Type": "application/json"}
raw = api_post(t, "/Maestro", {"Chave": "008784"}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
tok = json.loads(raw)["TMaestro"]["Token"]

def call(payload):
    return requests.post(tok, headers={"Content-Type": "application/json"}, json=payload, timeout=60).json()

print("== 1. Tempo de resposta do ListarCompradoresConfig (deve ser rapido agora) ==")
inicio = time.time()
r1 = call({"acao": "ListarCompradoresConfig"})
fim = time.time()
print("Tempo: %.1fs | ok: %s | compradores: %d" % (fim - inicio, r1.get("ok"), len(json.loads(r1.get("compradores_json", "[]")))))
rapido_ok = (fim - inicio) < 15

print("\n== 2. Criar comprador novo e confirmar que aparece na listagem seguinte ==")
r_ops = call({"acao": "ListarOperadoresDisponiveis"})
ops = json.loads(r_ops.get("operadores_json", "[]"))
op = ops[0]
r_salvar = call({"acao": "SalvarComprador", "chave_operador": op["chave"], "nome": op["nome"], "email": op.get("email", ""),
                  "categorias": [{"categoria": "IAG34-Teste", "padrao": True}], "times": ["Time Teste"]})
print("Salvo:", r_salvar.get("ok"), "| chave:", r_salvar.get("chave"))

time.sleep(1)
r2 = call({"acao": "ListarCompradoresConfig"})
compradores2 = json.loads(r2.get("compradores_json", "[]"))
achou = any(c["chave_operador"] == op["chave"] for c in compradores2)
print("Comprador novo aparece na listagem (indice se auto-atualizou):", achou)

print("\n== LIMPEZA ==")
chave_nova = r_salvar.get("chave")
if chave_nova:
    requests.delete(HOST_API + "/TablesMaestro28", headers=H, json={"Chave": chave_nova}, timeout=20)
    print("Comprador de teste removido:", chave_nova)

print("\n== RESUMO ==")
resumo = {"tempo_resposta_ok": rapido_ok, "comprador_novo_aparece_sem_scan": achou}
with open("_iag34_resumo_indice_final.json", "w", encoding="utf-8") as f:
    json.dump({**resumo, "resultado_geral": all(resumo.values())}, f, indent=2, ensure_ascii=False)
print(json.dumps(resumo, indent=2, ensure_ascii=False))
print("\nRESULTADO_GERAL:", all(resumo.values()))
