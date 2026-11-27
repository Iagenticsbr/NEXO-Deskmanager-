"""IAG-34 - teste E2E (simulado ao nivel de dados, ja que o toggle da
IAG-31 nao pode mais ser ligado hoje -- tabela 28 bloqueada para escrita):
cria RC com status 'Aguardando Aprovador Indicado' + entrada de auditoria
(exatamente o que o 8238 faria com o toggle ligado), testa as 4 acoes
novas do 008784 sobre esses dados reais.
"""
import json, time, requests
from _dm_conn import login, HOST_API, HOST_ENV, api_post

t = login()
H = {"Authorization": t, "Content-Type": "application/json"}
raw = api_post(t, "/Maestro", {"Chave": "008784"}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
tok = json.loads(raw)["TMaestro"]["Token"]

def call(payload):
    return requests.post(tok, headers={"Content-Type": "application/json"}, json=payload, timeout=40).json()

stamp = int(time.time())
pacote = "RC-TESTE-IAG34-%d" % stamp
APROVADOR = "Ana Ribeiro"
SOLICITANTE_EMAIL = "solicitante.teste.iag34@example.com"
SOLICITANTE_NOME = "Solicitante Teste IAG34"

print("== 1. Criar RC com status 'Aguardando Aprovador Indicado' (simula o 8238 com toggle ligado) ==")
r_rc = requests.put(HOST_API + "/TablesMaestro1", headers=H, json={"TTableMaestro": {
    "Chave": "", "Campo26": pacote, "Campo27": "[TESTE IAG-34] Notebook", "Campo28": "1",
    "Campo29": "media", "Campo30": "5000.00", "Campo31": "TI-TESTE", "Campo33": "Aguardando Aprovador Indicado",
    "Campo32": SOLICITANTE_NOME, "Campo51": SOLICITANTE_EMAIL, "Campo52": pacote,
}}, timeout=30)
chave_rc = r_rc.text.strip().strip('"')
print("RC criada:", pacote, "| chave:", chave_rc)

r_aud = requests.put(HOST_API + "/TablesMaestro21", headers=H, json={"TTableMaestro": {
    "Chave": "", "Campo26": pacote, "Campo27": "AprovadorIndicadoPendente", "Campo28": APROVADOR,
    "Campo29": time.strftime("%Y-%m-%d %H:%M:%S"), "Campo30": "",
    "Campo31": json.dumps({"solicitante_email": SOLICITANTE_EMAIL, "rc_pacote": pacote}),
}}, timeout=30)
chave_aud = r_aud.text.strip().strip('"')
print("Auditoria registrada, chave:", chave_aud)

print("\n== 2. ListarPendenciasAprovadorIndicado(Ana Ribeiro) -- deve ver a RC ==")
r_listar = call({"acao": "ListarPendenciasAprovadorIndicado", "nome_aprovador": APROVADOR})
pendentes = json.loads(r_listar.get("pendentes_json", "[]"))
achou = next((p for p in pendentes if p["pacote"] == pacote), None)
print("ok:", r_listar.get("ok"), "| achou a RC:", bool(achou))

print("\n== 3. Tentar aprovar como o PROPRIO solicitante -- deve bloquear (anti-fraude) ==")
r_bloqueio = call({"acao": "AprovarRCIndicada", "rc_pacote": pacote, "aprovador": SOLICITANTE_NOME})
bloqueio_ok = r_bloqueio.get("ok") != "S" and "propria demanda" in r_bloqueio.get("erro", "").lower()
print("Bloqueado corretamente:", bloqueio_ok, "| resp:", r_bloqueio)

print("\n== 4. Aprovar como Ana Ribeiro (aprovador legitimo) -- deve funcionar ==")
r_aprovar = call({"acao": "AprovarRCIndicada", "rc_pacote": pacote, "aprovador": APROVADOR})
aprovar_ok = r_aprovar.get("ok") == "S"
print("Aprovado:", aprovar_ok)

time.sleep(1)
r_check = requests.post(HOST_API + "/TablesMaestro1/lista", headers=H, json={"Pesquisa": pacote, "Ativo": "1"}, timeout=20)
rows_check = [x for x in (r_check.json() or {}).get("root", []) if x.get("Campo26") == pacote]
status_apos_aprovar = rows_check[0].get("Campo33") if rows_check else None
print("Status apos aprovar (deve ser 'Aberto', liberado pra alcada/roteirizacao):", status_apos_aprovar)
status_aberto_ok = status_apos_aprovar == "Aberto"

print("\n== 5. Testar reprovacao (em uma 2a RC) ==")
pacote2 = "RC-TESTE-IAG34B-%d" % stamp
requests.put(HOST_API + "/TablesMaestro1", headers=H, json={"TTableMaestro": {
    "Chave": "", "Campo26": pacote2, "Campo27": "[TESTE IAG-34] Monitor", "Campo28": "1",
    "Campo29": "baixa", "Campo30": "900.00", "Campo31": "TI-TESTE", "Campo33": "Aguardando Aprovador Indicado",
    "Campo32": SOLICITANTE_NOME, "Campo51": SOLICITANTE_EMAIL, "Campo52": pacote2,
}}, timeout=30)
requests.put(HOST_API + "/TablesMaestro21", headers=H, json={"TTableMaestro": {
    "Chave": "", "Campo26": pacote2, "Campo27": "AprovadorIndicadoPendente", "Campo28": APROVADOR,
    "Campo29": time.strftime("%Y-%m-%d %H:%M:%S"), "Campo30": "",
    "Campo31": json.dumps({"solicitante_email": SOLICITANTE_EMAIL, "rc_pacote": pacote2}),
}}, timeout=30)
r_sem_motivo = call({"acao": "ReprovarRCIndicada", "rc_pacote": pacote2, "aprovador": APROVADOR, "motivo": ""})
motivo_obrigatorio_ok = r_sem_motivo.get("ok") != "S"
print("Reprovar sem motivo bloqueado:", motivo_obrigatorio_ok)
r_reprovar = call({"acao": "ReprovarRCIndicada", "rc_pacote": pacote2, "aprovador": APROVADOR, "motivo": "Orcamento insuficiente neste trimestre"})
reprovar_ok = r_reprovar.get("ok") == "S"
time.sleep(1)
r_check2 = requests.post(HOST_API + "/TablesMaestro1/lista", headers=H, json={"Pesquisa": pacote2, "Ativo": "1"}, timeout=20)
rows_check2 = [x for x in (r_check2.json() or {}).get("root", []) if x.get("Campo26") == pacote2]
status2 = rows_check2[0].get("Campo33") if rows_check2 else None
motivo_gravado = rows_check2[0].get("Campo49") if rows_check2 else ""
print("Reprovado:", reprovar_ok, "| status:", status2, "| motivo visivel:", "insuficiente" in str(motivo_gravado).lower())
reprovar_status_ok = status2 == "Reprovado pelo Aprovador Indicado" and "insuficiente" in str(motivo_gravado).lower()

print("\n== 6. Testar delegacao (3a RC) ==")
pacote3 = "RC-TESTE-IAG34C-%d" % stamp
requests.put(HOST_API + "/TablesMaestro1", headers=H, json={"TTableMaestro": {
    "Chave": "", "Campo26": pacote3, "Campo27": "[TESTE IAG-34] Mouse", "Campo28": "1",
    "Campo29": "baixa", "Campo30": "100.00", "Campo31": "TI-TESTE", "Campo33": "Aguardando Aprovador Indicado",
    "Campo32": SOLICITANTE_NOME, "Campo51": SOLICITANTE_EMAIL, "Campo52": pacote3,
}}, timeout=30)
requests.put(HOST_API + "/TablesMaestro21", headers=H, json={"TTableMaestro": {
    "Chave": "", "Campo26": pacote3, "Campo27": "AprovadorIndicadoPendente", "Campo28": APROVADOR,
    "Campo29": time.strftime("%Y-%m-%d %H:%M:%S"), "Campo30": "",
    "Campo31": json.dumps({"solicitante_email": SOLICITANTE_EMAIL, "rc_pacote": pacote3}),
}}, timeout=30)
r_delegar = call({"acao": "DelegarAprovacaoIndicada", "rc_pacote": pacote3, "aprovador_original": APROVADOR, "delegado_para": "Beatriz Nunes"})
delegar_ok = r_delegar.get("ok") == "S"
r_listar_delegado = call({"acao": "ListarPendenciasAprovadorIndicado", "nome_aprovador": "Beatriz Nunes"})
pendentes_delegado = json.loads(r_listar_delegado.get("pendentes_json", "[]"))
achou_delegado = any(p["pacote"] == pacote3 for p in pendentes_delegado)
r_listar_original = call({"acao": "ListarPendenciasAprovadorIndicado", "nome_aprovador": APROVADOR})
pendentes_original = json.loads(r_listar_original.get("pendentes_json", "[]"))
nao_aparece_mais_para_original = not any(p["pacote"] == pacote3 for p in pendentes_original)
print("Delegado:", delegar_ok, "| aparece para Beatriz:", achou_delegado, "| nao aparece mais para Ana:", nao_aparece_mais_para_original)

print("\n== LIMPEZA ==")
removidos = 0
for pac in (pacote, pacote2, pacote3):
    rc = requests.post(HOST_API + "/TablesMaestro1/lista", headers=H, json={"Pesquisa": pac, "Ativo": "1"}, timeout=20)
    for row in (rc.json() or {}).get("root", []):
        if row.get("Campo26") == pac:
            requests.delete(HOST_API + "/TablesMaestro1", headers=H, json={"Chave": row["Chave"]}, timeout=20)
            removidos += 1
    aud = requests.post(HOST_API + "/TablesMaestro21/lista", headers=H, json={"Pesquisa": pac, "Ativo": "1"}, timeout=20)
    for row in (aud.json() or {}).get("root", []):
        if row.get("Campo26") == pac:
            requests.delete(HOST_API + "/TablesMaestro21", headers=H, json={"Chave": row["Chave"]}, timeout=20)
            removidos += 1
print("Registros removidos:", removidos)

print("\n== RESUMO ==")
resumo = {
    "pendencia_aparece_para_aprovador_indicado": bool(achou),
    "bloqueio_auto_aprovacao_ok": bloqueio_ok,
    "aprovar_funciona": aprovar_ok,
    "aprovar_libera_para_alcada": status_aberto_ok,
    "motivo_obrigatorio_na_reprovacao": motivo_obrigatorio_ok,
    "reprovar_funciona_com_motivo_visivel": reprovar_status_ok,
    "delegacao_funciona": delegar_ok,
    "pendencia_aparece_para_delegado": achou_delegado,
    "pendencia_nao_aparece_mais_para_original": nao_aparece_mais_para_original,
}
with open("_iag34_resumo_e2e_final.json", "w", encoding="utf-8") as f:
    json.dump({**resumo, "resultado_geral": all(resumo.values())}, f, indent=2, ensure_ascii=False)
print(json.dumps(resumo, indent=2, ensure_ascii=False))
print("\nRESULTADO_GERAL:", all(resumo.values()))
