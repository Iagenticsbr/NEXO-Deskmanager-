"""IAG-39 (completar) - teste de confirmacao: pagina publicada do 8162 tem
MSG_RC/toastMsg presentes, e o fluxo de decidir() (aprovar/reprovar) de fato
retorna sucesso via webhook com os titulos certos disponiveis no front.
"""
import json, time
import requests
from _dm_conn import login, HOST_API, HOST_ENV, api_post

t = login()
H = {"Authorization": t, "Content-Type": "application/json"}

print("== 1. Pagina publicada do 8162 contem MSG_RC/toastMsg? ==")
raw = api_post(t, "/Maestro", {"Chave": "8162"}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
d = json.loads(raw)
tok8162_cfg = d["TMaestro"].get("Token", "")
# pega a URL publicada via leitura do fluxo (ja confirmado), mas o teste real de "publicado"
# e chamar o proprio webhook sem acao (retorna o Page_Html) -- reaproveita o padrao usado antes.
pub_resp = requests.post(tok8162_cfg, headers={"Content-Type": "application/json"}, json={}, timeout=30) if tok8162_cfg else None
html = pub_resp.text if pub_resp is not None else ""
tem_msg_rc = "var MSG_RC=" in html
tem_toast_fn = "function toastMsg(" in html
tem_titulo_aprovada = "Requisição de compras aprovada" in html
tem_titulo_reprovada = "Requisição de compras reprovada" in html
print("MSG_RC presente:", tem_msg_rc)
print("toastMsg presente:", tem_toast_fn)
print("Titulo 'aprovada' presente:", tem_titulo_aprovada)
print("Titulo 'reprovada' presente:", tem_titulo_reprovada)

print("\n== 2. Teste E2E real: criar RC -> Aprovar via webhook -> confirma status ==")
stamp = int(time.time())
rc_code = "RC-TESTE-IAG39-%d" % stamp
rc_row = {
    "Chave": "", "Campo26": rc_code, "Campo27": "[TESTE IAG-39] Mouse sem fio",
    "Campo28": "1", "Campo29": "baixa", "Campo30": "80.00",
    "Campo31": "TI", "Campo33": "Aberto", "Campo32": "Teste IAG39",
}
r_rc = requests.put(HOST_API + "/TablesMaestro1", headers=H, json={"TTableMaestro": rc_row}, timeout=30)
chave_rc = r_rc.text.strip().strip('"')
print("RC criada:", rc_code, "| chave:", chave_rc)

r_aprov = requests.post(tok8162_cfg, headers={"Content-Type": "application/json"}, json={
    "acao": "Aprovar", "decisao": "aprovado", "aprovador": "Teste IAG39", "motivo": "", "chave": chave_rc,
    "registro": {**rc_row, "Chave": chave_rc}
}, timeout=40)
r_aprov_json = r_aprov.json() if r_aprov.headers.get("content-type", "").startswith("application/json") else {"raw": r_aprov.text[:300]}
print("Resposta Aprovar:", json.dumps(r_aprov_json, ensure_ascii=False)[:300])

time.sleep(1)
r_check = requests.post(HOST_API + "/TablesMaestro1/lista", headers=H, json={"Pesquisa": rc_code, "Ativo": "1"}, timeout=20)
rows = (r_check.json() or {}).get("root", [])
status_final = rows[0].get("Campo33") if rows else "?"
print("Status da RC apos Aprovar:", status_final)
aprovou_ok = str(status_final).lower() == "aprovado"

print("\n== LIMPEZA ==")
if rows:
    requests.delete(HOST_API + "/TablesMaestro1", headers=H, json={"Chave": rows[0]["Chave"]}, timeout=20)
r_check2 = requests.post(HOST_API + "/TablesMaestro1/lista", headers=H, json={"Pesquisa": rc_code, "Ativo": "1"}, timeout=20)
residuos = len((r_check2.json() or {}).get("root", []))
print("Residuos remanescentes (deve ser 0):", residuos)

print("\n== RESUMO ==")
resumo = {
    "pagina_tem_msg_rc": tem_msg_rc,
    "pagina_tem_toast_fn": tem_toast_fn,
    "pagina_tem_titulo_aprovada": tem_titulo_aprovada,
    "pagina_tem_titulo_reprovada": tem_titulo_reprovada,
    "fluxo_aprovar_funciona": aprovou_ok,
    "residuos": residuos,
}
print(json.dumps(resumo, indent=2, ensure_ascii=False))
print("\nRESULTADO_GERAL:", all(resumo[k] for k in resumo if k != "residuos") and residuos == 0)
