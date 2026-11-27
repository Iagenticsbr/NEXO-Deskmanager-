"""IAG-37 - teste final: comprador A NAO acessa (nem por chamada direta de
Dossie, equivalente a "por URL") uma RFQ de categoria do comprador B.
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

print("== 1. Vincular comprador a categoria 'IAG37-CatA' ==")
r_ops = call(tok8784, {"acao": "ListarOperadoresDisponiveis"})
ops = json.loads(r_ops.get("operadores_json", "[]"))
op = ops[0]
call(tok8784, {"acao": "SalvarComprador", "chave_operador": op["chave"], "nome": op["nome"], "email": op.get("email", ""),
                "categorias": [{"categoria": "IAG37-CatA", "padrao": True}], "times": []})
print("Comprador:", op["nome"], op["chave"])

print("\n== 2. Criar RC/RFQ de categoria B (fora do que o comprador atende) ==")
stamp = int(time.time())
rc_code = "RC-TESTE-IAG37-DOSSIE-%d" % stamp
r_rc = requests.put(HOST_API + "/TablesMaestro1", headers=H, json={"TTableMaestro": {
    "Chave": "", "Campo26": rc_code, "Campo27": "[TESTE IAG-37] Item CatB",
    "Campo28": "1", "Campo29": "baixa", "Campo30": "100.00", "Campo31": "TESTE",
    "Campo33": "Aprovado", "Campo32": "Teste IAG37 Dossie", "Campo37": "IAG37-CatB",
}}, timeout=30)
tok8162 = json.loads(api_post(t, "/Maestro", {"Chave": "8162"}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV))["TMaestro"]["Token"]
r_rfq = call(tok8195, {"acao": "GerarRFQ", "chaveRC": rc_code})
rfq_code = r_rfq.get("rfq")
print("RFQ gerada:", rfq_code, "| ok:", r_rfq.get("ok"))

print("\n== 3. Comprador A tenta acessar o Dossie dessa RFQ (categoria B) DIRETO -- deve ser negado ==")
r_dossie_bloqueado = call(tok8195, {"acao": "Dossie", "chaveRFQ": rfq_code, "chaveOperador": op["chave"], "papel": ""})
bloqueado_ok = r_dossie_bloqueado.get("ok") != "S" and "nao encontrada" in r_dossie_bloqueado.get("erro", "").lower()
print("Acesso bloqueado corretamente:", bloqueado_ok, "| resp:", json.dumps(r_dossie_bloqueado, ensure_ascii=False)[:150])

print("\n== 4. Gestor acessa a MESMA RFQ -- deve funcionar normalmente ==")
r_dossie_gestor = call(tok8195, {"acao": "Dossie", "chaveRFQ": rfq_code, "chaveOperador": op["chave"], "papel": "gestor"})
gestor_acessa_ok = r_dossie_gestor.get("ok") == "S"
print("Gestor acessa normalmente:", gestor_acessa_ok)

print("\n== 5. Chamada antiga (sem chaveOperador) continua funcionando -- retrocompatibilidade ==")
r_dossie_antigo = call(tok8195, {"acao": "Dossie", "chaveRFQ": rfq_code})
antigo_ok = r_dossie_antigo.get("ok") == "S"
print("Chamada antiga funciona:", antigo_ok)

print("\n== LIMPEZA ==")
removidos = 0
for tid in (1, 26, 25):
    r_check = requests.post(HOST_API + "/TablesMaestro%d/lista" % tid, headers=H, json={"Pesquisa": rc_code if tid == 1 else rfq_code, "Ativo": "1"}, timeout=20)
    for row in (r_check.json() or {}).get("root", []):
        match = row.get("Campo26") in (rc_code, rfq_code) or row.get("Campo27") == rfq_code
        if match:
            requests.delete(HOST_API + "/TablesMaestro%d" % tid, headers=H, json={"Chave": row["Chave"]}, timeout=20)
            removidos += 1
r_lista28 = requests.post(HOST_API + "/TablesMaestro28/lista", headers=H, json={"Pesquisa": "", "Ativo": "1"}, timeout=20)
for linha in (r_lista28.json() or {}).get("root", []):
    if linha.get("Campo26") == op["chave"]:
        requests.delete(HOST_API + "/TablesMaestro28", headers=H, json={"Chave": linha["Chave"]}, timeout=20)
        removidos += 1
print("Registros removidos:", removidos)

print("\n== RESUMO ==")
resumo = {
    "comprador_bloqueado_no_dossie_direto": bloqueado_ok,
    "gestor_acessa_normalmente": gestor_acessa_ok,
    "retrocompatibilidade_dossie_ok": antigo_ok,
}
with open("_iag37_resumo_dossie.json", "w", encoding="utf-8") as f:
    json.dump({**resumo, "resultado_geral": all(resumo.values())}, f, indent=2, ensure_ascii=False)
print(json.dumps(resumo, indent=2, ensure_ascii=False))
print("\nRESULTADO_GERAL:", all(resumo.values()))
