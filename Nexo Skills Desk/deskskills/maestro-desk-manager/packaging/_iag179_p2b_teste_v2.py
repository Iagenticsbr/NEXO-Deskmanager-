"""IAG-179 (8162) - teste E2E v2: usa POST sem acao (padrao que ja funcionou
no teste da IAG-39) para obter a pagina publicada real.
"""
import json, time
import requests
from _dm_conn import login, HOST_API, HOST_ENV, api_post

t = login()
H = {"Authorization": t, "Content-Type": "application/json"}

raw = api_post(t, "/Maestro", {"Chave": "8162"}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
d = json.loads(raw)
token_webhook = d["TMaestro"]["Token"]

print("== 1. Pagina publicada (POST sem acao) tem o botao/funcao de atualizar? ==")
pub = requests.post(token_webhook, headers={"Content-Type": "application/json"}, json={}, timeout=30)
html = pub.text
with open("_iag179_pub_v2.txt", "w", encoding="utf-8") as f:
    f.write(html)
tem_botao = 'id="btn_atualizar"' in html
tem_funcao = "function atualizarDados()" in html
tem_timestamp_span = 'id="ultima_atualizacao"' in html
print("Status:", pub.status_code, "| tamanho:", len(html))
print("Botao Atualizar presente:", tem_botao)
print("Funcao atualizarDados() presente:", tem_funcao)
print("Span de timestamp presente:", tem_timestamp_span)

print("\n== 2. Criar RC de teste e confirmar que ListarRegistros a traz (dados reais, via fetch) ==")
stamp = int(time.time())
rc_code = "RC-TESTE-IAG179-%d" % stamp
rc_row = {"Chave": "", "Campo26": rc_code, "Campo27": "[TESTE IAG-179] Monitor",
          "Campo28": "1", "Campo29": "media", "Campo30": "900.00", "Campo31": "TI-TESTE",
          "Campo33": "Aberto", "Campo32": "Teste IAG179"}
r_rc = requests.put(HOST_API + "/TablesMaestro1", headers=H, json={"TTableMaestro": rc_row}, timeout=30)
chave_rc = r_rc.text.strip().strip('"')
print("RC de teste criada:", rc_code, "| chave:", chave_rc)
time.sleep(1)

r_listar = requests.post(token_webhook, headers={"Content-Type": "application/json"}, json={"acao": "ListarRegistros"}, timeout=30)
r_listar_json = r_listar.json()
ok = r_listar_json.get("ok") == "S"
achou = any(x.get("Campo26") == rc_code for x in r_listar_json.get("root", []))
print("ListarRegistros ok:", ok, "| total registros:", len(r_listar_json.get("root", [])), "| achou a RC de teste:", achou)
if not ok:
    print("Resposta bruta:", json.dumps(r_listar_json, ensure_ascii=False)[:500])

print("\n== LIMPEZA ==")
if chave_rc.isdigit():
    requests.delete(HOST_API + "/TablesMaestro1", headers=H, json={"Chave": chave_rc}, timeout=20)
r_check = requests.post(HOST_API + "/TablesMaestro1/lista", headers=H, json={"Pesquisa": rc_code, "Ativo": "1"}, timeout=20)
residuos = len([x for x in (r_check.json() or {}).get("root", []) if x.get("Campo26") == rc_code])
print("Residuos remanescentes (deve ser 0):", residuos)

print("\n== RESUMO ==")
resumo = {
    "pagina_tem_botao": tem_botao,
    "pagina_tem_funcao": tem_funcao,
    "pagina_tem_timestamp": tem_timestamp_span,
    "listar_registros_funciona": ok,
    "listar_registros_traz_dados_reais": achou,
}
with open("_iag179_resumo_8162_v2.json", "w", encoding="utf-8") as f:
    json.dump({**resumo, "residuos": residuos, "resultado_geral": all(resumo.values()) and residuos == 0}, f, indent=2, ensure_ascii=False)
print(json.dumps(resumo, indent=2, ensure_ascii=False))
print("\nRESULTADO_GERAL:", all(resumo.values()) and residuos == 0)
