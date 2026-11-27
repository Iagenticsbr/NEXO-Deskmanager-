"""IAG-39 (completar) - teste de confirmacao v2: corrige o payload de teste
(usa rc_code como 'chave', que e o campo que PARSE_Aprovar_RC/PARSE_Reprovar_RC
realmente aceitam) e confere a pagina PUBLICADA via get=true (nao a resposta
JSON do webhook sem acao).
"""
import json, time
import requests
from _dm_conn import login, HOST_API, HOST_ENV, api_post

t = login()
H = {"Authorization": t, "Content-Type": "application/json"}

print("== 1. Pagina publicada do 8162 (HTML real, get=true) contem MSG_RC? ==")
# descobre a URL publicada lendo o Token do proprio Maestro (mesmo padrao usado no 8195/8451)
raw = api_post(t, "/Maestro", {"Chave": "8162"}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
d = json.loads(raw)
token_webhook = d["TMaestro"]["Token"]
pub_url = token_webhook + ("&get=true" if "?" in token_webhook else "?get=true")
pub = requests.get(pub_url, timeout=30)
html = pub.text
tem_msg_rc = "var MSG_RC=" in html
tem_toast_fn = "function toastMsg(" in html
tem_titulo_aprovada = "aprovada" in html and "Requisi" in html
print("Status HTTP:", pub.status_code, "| tamanho:", len(html))
print("MSG_RC presente:", tem_msg_rc)
print("toastMsg presente:", tem_toast_fn)
print("Titulos presentes (aprovada/Requisi):", tem_titulo_aprovada)

print("\n== 2. Teste E2E real: criar RC -> Aprovar (payload correto: chave=rc_code) ==")
stamp = int(time.time())
rc_code = "RC-TESTE-IAG39-%d" % stamp
rc_row = {
    "Chave": "", "Campo26": rc_code, "Campo27": "[TESTE IAG-39] Mouse sem fio",
    "Campo28": "1", "Campo29": "baixa", "Campo30": "80.00",
    "Campo31": "TI", "Campo33": "Aberto", "Campo32": "Teste IAG39",
}
r_rc = requests.put(HOST_API + "/TablesMaestro1", headers=H, json={"TTableMaestro": rc_row}, timeout=30)
chave_rc_num = r_rc.text.strip().strip('"')
print("RC criada:", rc_code, "| chave numerica:", chave_rc_num)
time.sleep(1)

r_aprov = requests.post(token_webhook, headers={"Content-Type": "application/json"}, json={
    "acao": "Aprovar", "chave": rc_code, "aprovador": "Teste IAG39", "motivo": ""
}, timeout=40)
try:
    r_aprov_json = r_aprov.json()
except Exception:
    r_aprov_json = {"raw": r_aprov.text[:300]}
print("Resposta Aprovar:", json.dumps(r_aprov_json, ensure_ascii=False)[:400])
aprovou_ok = r_aprov_json.get("ok") == "S" or r_aprov_json.get("pass") is True

time.sleep(1)
r_check = requests.post(HOST_API + "/TablesMaestro1/lista", headers=H, json={"Pesquisa": rc_code, "Ativo": "1"}, timeout=20)
rows = (r_check.json() or {}).get("root", [])
status_final = rows[0].get("Campo33") if rows else "?"
print("Status da RC apos Aprovar:", status_final)
status_ok = str(status_final).lower() == "aprovado"

print("\n== 3. Teste E2E real: criar outra RC -> Reprovar (com motivo) ==")
rc_code2 = "RC-TESTE-IAG39B-%d" % stamp
rc_row2 = dict(rc_row); rc_row2["Chave"] = ""; rc_row2["Campo26"] = rc_code2
r_rc2 = requests.put(HOST_API + "/TablesMaestro1", headers=H, json={"TTableMaestro": rc_row2}, timeout=30)
print("RC2 criada:", rc_code2)
time.sleep(1)
r_reprov = requests.post(token_webhook, headers={"Content-Type": "application/json"}, json={
    "acao": "Reprovar", "chave": rc_code2, "aprovador": "Teste IAG39", "motivo": "Fora do orcamento do trimestre"
}, timeout=40)
try:
    r_reprov_json = r_reprov.json()
except Exception:
    r_reprov_json = {"raw": r_reprov.text[:300]}
print("Resposta Reprovar:", json.dumps(r_reprov_json, ensure_ascii=False)[:400])
reprovou_ok = r_reprov_json.get("ok") == "S" or r_reprov_json.get("pass") is True

time.sleep(1)
r_check2 = requests.post(HOST_API + "/TablesMaestro1/lista", headers=H, json={"Pesquisa": rc_code2, "Ativo": "1"}, timeout=20)
rows2 = (r_check2.json() or {}).get("root", [])
status_final2 = rows2[0].get("Campo33") if rows2 else "?"
motivo_gravado = rows2[0].get("Campo49") if rows2 else ""
print("Status da RC2 apos Reprovar:", status_final2, "| motivo gravado:", motivo_gravado)
status2_ok = str(status_final2).lower() == "reprovado" and "orcamento" in str(motivo_gravado).lower()

print("\n== LIMPEZA ==")
restantes = 0
for code in (rc_code, rc_code2):
    rcheck = requests.post(HOST_API + "/TablesMaestro1/lista", headers=H, json={"Pesquisa": code, "Ativo": "1"}, timeout=20)
    for row in (rcheck.json() or {}).get("root", []):
        if row.get("Campo26") == code:
            requests.delete(HOST_API + "/TablesMaestro1", headers=H, json={"Chave": row["Chave"]}, timeout=20)
            restantes += 1
print("Registros removidos:", restantes)

print("\n== RESUMO ==")
resumo = {
    "pagina_tem_msg_rc": tem_msg_rc,
    "pagina_tem_toast_fn": tem_toast_fn,
    "pagina_tem_titulos": tem_titulo_aprovada,
    "aprovar_funciona": aprovou_ok and status_ok,
    "reprovar_funciona_com_motivo": reprovou_ok and status2_ok,
}
print(json.dumps(resumo, indent=2, ensure_ascii=False))
print("\nRESULTADO_GERAL:", all(resumo.values()))
