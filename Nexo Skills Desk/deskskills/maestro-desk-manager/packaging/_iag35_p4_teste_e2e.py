"""IAG-35 - teste E2E completo: cria pacote com 3 itens, confirma agrupamento
em 1 linha via ListarRegistros, e confirma elementos da pagina publicada.
"""
import json, time
import requests
from _dm_conn import login, HOST_API, HOST_ENV, api_post

t = login()
H = {"Authorization": t, "Content-Type": "application/json"}
raw = api_post(t, "/Maestro", {"Chave": "8162"}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
tok = json.loads(raw)["TMaestro"]["Token"]

stamp = int(time.time())
pacote = "RC-TESTE-IAG35-%d" % stamp
print("== 1. Criar pacote com 3 itens (mesmo Campo52) ==")
chaves_criadas = []
for i, (item, qtd, valor) in enumerate([("Notebook Dell", 2, "6000.00"), ("Mouse sem fio", 5, "150.00"), ("Monitor 24pol", 3, "2400.00")]):
    rc_code = "%s-%02d" % (pacote, i + 1)
    r = requests.put(HOST_API + "/TablesMaestro1", headers=H, json={"TTableMaestro": {
        "Chave": "", "Campo26": rc_code, "Campo27": "[TESTE IAG-35] " + item, "Campo28": str(qtd),
        "Campo29": "media", "Campo30": valor, "Campo31": "TI-TESTE", "Campo33": "Aberto",
        "Campo32": "Teste IAG35", "Campo34": time.strftime("%Y-%m-%d %H:%M:%S"), "Campo52": pacote,
    }}, timeout=30)
    chaves_criadas.append(r.text.strip().strip('"'))
print("Pacote criado:", pacote, "| 3 itens, chaves:", chaves_criadas)

print("\n== 2. ListarRegistros traz os 3 itens com Campo52 igual ==")
r_listar = requests.post(tok, headers={"Content-Type": "application/json"}, json={"acao": "ListarRegistros"}, timeout=30)
d_listar = r_listar.json()
itens_pacote = [x for x in d_listar.get("root", []) if x.get("Campo52") == pacote]
print("ok:", d_listar.get("ok"), "| itens do pacote encontrados:", len(itens_pacote))
agrupamento_dados_ok = len(itens_pacote) == 3

print("\n== 3. Pagina publicada tem os elementos de agrupamento/expansao/CSS ==")
pub = requests.post(tok, headers={"Content-Type": "application/json"}, json={}, timeout=30)
html = pub.text
checks_html = {
    "tem_agruparPorPacote": "function agruparPorPacote" in html,
    "tem_pacotesFiltradosOrdenados": "function pacotesFiltradosOrdenados" in html,
    "tem_toggleExpand": "function toggleExpand" in html,
    "tem_coluna_data": "<th>Data</th>" in html,
    "tem_css_badge_mais": ".badge-mais{" in html,
    "tem_css_item_pacote": ".item-pacote-row{" in html,
}
for k, v in checks_html.items():
    print(k, ":", v)

print("\n== LIMPEZA ==")
removidos = 0
for chave in chaves_criadas:
    if chave.isdigit():
        requests.delete(HOST_API + "/TablesMaestro1", headers=H, json={"Chave": chave}, timeout=20)
        removidos += 1
print("Registros removidos:", removidos)

print("\n== RESUMO ==")
resumo = {
    "pacote_com_3_itens_criado": len(chaves_criadas) == 3,
    "agrupamento_de_dados_ok": agrupamento_dados_ok,
}
resumo.update(checks_html)
with open("_iag35_resumo_final.json", "w", encoding="utf-8") as f:
    json.dump({**resumo, "resultado_geral": all(resumo.values())}, f, indent=2, ensure_ascii=False)
print(json.dumps(resumo, indent=2, ensure_ascii=False))
print("\nRESULTADO_GERAL:", all(resumo.values()))
