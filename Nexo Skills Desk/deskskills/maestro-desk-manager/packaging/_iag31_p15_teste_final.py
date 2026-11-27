"""IAG-31 - teste E2E final (apos recuperacao do incidente): liga/desliga a
etapa via tabela 28, confirma reflexo imediato em listar_aprovadores, pagina
publicada com os elementos, e dados de alcada preservados.
"""
import json, requests
from _dm_conn import login, HOST_API, HOST_ENV, api_post

t = login()
H = {"Authorization": t, "Content-Type": "application/json"}
MARCADOR = "__CONFIG_APROVADOR_OBRIGATORIO__"

raw = api_post(t, "/Maestro", {"Chave": "8238"}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
tok = json.loads(raw)["TMaestro"]["Token"]

def ligar_desligar(valor):
    r = requests.post(HOST_API + "/TablesMaestro28/lista", headers=H, json={"Pesquisa": MARCADOR, "Ativo": "1"}, timeout=20)
    linhas = (r.json() or {}).get("root", [])
    row = next(x for x in linhas if x.get("Campo26") == MARCADOR)
    upd = dict(row)
    upd["Campo31"] = valor
    requests.put(HOST_API + "/TablesMaestro28", headers=H, json={"TTableMaestro": upd}, timeout=20)

print("== 1. Estado inicial (desligado) ==")
r1 = requests.post(tok, headers={"Content-Type": "application/json"}, json={"case": "listar_aprovadores"}, timeout=30).json()
print("obrigatorio:", r1.get("obrigatorio"), "| aprovadores:", r1.get("aprovadores"))
inicial_ok = r1.get("obrigatorio") is False and len(r1.get("aprovadores", [])) == 3

print("\n== 2. Ligar a etapa via tabela 28 ==")
ligar_desligar("S")
r2 = requests.post(tok, headers={"Content-Type": "application/json"}, json={"case": "listar_aprovadores"}, timeout=30).json()
print("obrigatorio (deve ser True):", r2.get("obrigatorio"))
ligado_ok = r2.get("obrigatorio") is True

print("\n== 3. Template HTML atual tem os elementos (datalist, JS) -- verificado via constante, nao via render() que exige SSO ==")
from _lzss import decode_template
consts = {c["key"]: c.get("value", "") for c in json.loads(json.loads(raw)["TMaestro"]["Fluxo"]).get("constants", [])}
html = decode_template(consts.get("CST_FORM_TEMPLATE_LZSS", ""))
tem_datalist = "lista_aprovadores" in html
tem_js = "carregarAprovadores" in html
print("datalist:", tem_datalist, "| js:", tem_js)

print("\n== 4. Desligar de volta ==")
ligar_desligar("N")
r3 = requests.post(tok, headers={"Content-Type": "application/json"}, json={"case": "listar_aprovadores"}, timeout=30).json()
print("obrigatorio (deve ser False de novo):", r3.get("obrigatorio"))
desligado_ok = r3.get("obrigatorio") is False

print("\n== 5. Dados de alcada (categorias/aprovadores) preservados ==")
r_check = requests.post(HOST_API + "/TablesMaestro5", headers=H, json={"Chave": 70}, timeout=20)
row_alcada = r_check.json().get("TTableMaestro", {})
dados_preservados = row_alcada.get("Campo26") == "S" and len(str(row_alcada.get("Campo32") or "")) > 300
print("Dados de alcada originais intactos:", dados_preservados)

print("\n== RESUMO ==")
resumo = {
    "estado_inicial_desligado_com_3_aprovadores": inicial_ok,
    "etapa_liga_e_reflete_imediatamente": ligado_ok,
    "pagina_tem_datalist": tem_datalist,
    "pagina_tem_js": tem_js,
    "etapa_desliga_e_reflete_imediatamente": desligado_ok,
    "dados_alcada_originais_preservados": dados_preservados,
}
with open("_iag31_resumo_final.json", "w", encoding="utf-8") as f:
    json.dump({**resumo, "resultado_geral": all(resumo.values())}, f, indent=2, ensure_ascii=False)
print(json.dumps(resumo, indent=2, ensure_ascii=False))
print("\nRESULTADO_GERAL:", all(resumo.values()))
