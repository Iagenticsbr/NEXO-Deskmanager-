"""IAG-38 - teste E2E completo: pagina publicada real + fluxo completo de
vincular comprador a categoria/time, confirmando os 2 Pronto-quando da spec:
1. O gestor ve de uma vez quais times e categorias cada comprador atende.
2. Alterar um vinculo muda a fila do comprador sem deploy (testado
   indiretamente: ListarCompradoresConfig reflete a mudanca imediatamente,
   sem precisar reaplicar o Maestro).
"""
import json, time
import requests
from _dm_conn import login, HOST_API, HOST_ENV, api_post

t = login()
H = {"Authorization": t, "Content-Type": "application/json"}

raw = api_post(t, "/Maestro", {"Chave": "008784"}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
tok = json.loads(raw)["TMaestro"]["Token"]

def call(payload):
    r = requests.post(tok, headers={"Content-Type": "application/json"}, json=payload, timeout=40)
    try:
        return r.json()
    except Exception:
        return {"raw": r.text[:400]}

print("== 1. Pagina publicada (POST sem acao) tem os elementos da UI? ==")
pub = requests.post(tok, headers={"Content-Type": "application/json"}, json={}, timeout=30)
html = pub.text
tem_titulo = "Central de Compradores" in html
tem_abas = 'data-tab="compradores"' in html and 'data-tab="times"' in html and 'data-tab="categorias"' in html
tem_modal = 'id="ov_edicao"' in html
print("Status:", pub.status_code, "| tamanho:", len(html))
print("Titulo:", tem_titulo, "| 3 abas:", tem_abas, "| modal de edicao:", tem_modal)

print("\n== 2. Listar operadores reais (para montar o vinculo) ==")
r_ops = call({"acao": "ListarOperadoresDisponiveis"})
ops = json.loads(r_ops.get("operadores_json", "[]"))
print("Total operadores:", len(ops))
op = ops[0] if ops else None

print("\n== 3. Vincular comprador a categoria 'Marketing' (padrao) + time 'Compras Marketing' ==")
vinculo_ok = False
if op:
    r_salvar = call({"acao": "SalvarComprador", "chave_operador": op["chave"], "nome": op["nome"], "email": op.get("email", ""),
                      "categorias": [{"categoria": "Marketing-Teste-Onda2", "padrao": True}], "times": ["Compras Marketing"]})
    vinculo_ok = r_salvar.get("ok") == "S"
    print("Salvo:", vinculo_ok)

print("\n== 4. Confirmar que o vinculo aparece IMEDIATAMENTE (sem deploy) ==")
r_listar = call({"acao": "ListarCompradoresConfig"})
compradores = json.loads(r_listar.get("compradores_json", "[]"))
achado = next((c for c in compradores if c["chave_operador"] == op["chave"]), None) if op else None
tem_categoria = achado and any(cc["categoria"] == "Marketing-Teste-Onda2" and cc["padrao"] for cc in achado.get("categorias", []))
tem_time = achado and "Compras Marketing" in achado.get("times", [])
print("Comprador encontrado:", bool(achado), "| categoria padrao presente:", tem_categoria, "| time presente:", tem_time)

print("\n== 5. Alerta de categorias sem comprador funciona? (criar RC com categoria nova, sem vinculo) ==")
stamp = int(time.time())
rc_code = "RC-TESTE-IAG38-%d" % stamp
r_rc = requests.put(HOST_API + "/TablesMaestro1", headers=H, json={"TTableMaestro": {
    "Chave": "", "Campo26": rc_code, "Campo27": "[TESTE IAG-38] Material teste",
    "Campo28": "1", "Campo29": "baixa", "Campo30": "100.00", "Campo31": "TESTE",
    "Campo33": "Aberto", "Campo32": "Teste IAG38", "Campo37": "Categoria-Sem-Comprador-Teste"
}}, timeout=30)
chave_rc = r_rc.text.strip().strip('"')
r_listar2 = call({"acao": "ListarCompradoresConfig"})
sem_comprador = json.loads(r_listar2.get("categorias_sem_comprador_json", "[]"))
alerta_ok = "Categoria-Sem-Comprador-Teste" in sem_comprador
print("Categoria sem comprador aparece no alerta:", alerta_ok)

print("\n== LIMPEZA ==")
if chave_rc.isdigit():
    requests.delete(HOST_API + "/TablesMaestro1", headers=H, json={"Chave": chave_rc}, timeout=20)
r_lista28 = requests.post(HOST_API + "/TablesMaestro28/lista", headers=H, json={"Pesquisa": "", "Ativo": "1"}, timeout=20)
removidos = 0
if op:
    for linha in (r_lista28.json() or {}).get("root", []):
        if linha.get("Campo26") == op["chave"]:
            requests.delete(HOST_API + "/TablesMaestro28", headers=H, json={"Chave": linha["Chave"]}, timeout=20)
            removidos += 1
print("Registros removidos:", removidos)

print("\n== RESUMO ==")
resumo = {
    "pagina_com_titulo": tem_titulo,
    "pagina_com_3_abas": tem_abas,
    "pagina_com_modal_edicao": tem_modal,
    "listar_operadores_ok": bool(ops),
    "vincular_comprador_ok": vinculo_ok,
    "vinculo_visivel_sem_deploy": bool(tem_categoria and tem_time),
    "alerta_categoria_sem_comprador_ok": alerta_ok,
}
with open("_iag38_resumo_e2e.json", "w", encoding="utf-8") as f:
    json.dump({**resumo, "resultado_geral": all(resumo.values())}, f, indent=2, ensure_ascii=False)
print(json.dumps(resumo, indent=2, ensure_ascii=False))
print("\nRESULTADO_GERAL:", all(resumo.values()))
