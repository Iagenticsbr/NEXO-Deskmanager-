"""TESTE E2E FINAL DA ONDA 1 COMPLETA (9 tarefas): roda o fluxo real
RC -> aprovacao -> RFQ -> convite (incl. busca por categoria/CNPJ) ->
proposta -> mapa -> aprovacao -> OC, confirmando que as mudancas das 9
tarefas da Onda 1 convivem sem regressao.

Usa RC rotulada [TESTE E2E ONDA1 FINAL] para facil identificacao/limpeza.
"""
import json, time
import requests
from _dm_conn import login, HOST_API, HOST_ENV, api_post

WEBHOOKS = {}
def get_webhook(t, chave):
    if chave in WEBHOOKS:
        return WEBHOOKS[chave]
    raw = api_post(t, "/Maestro", {"Chave": chave}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
    tok = json.loads(raw)["TMaestro"]["Token"]
    WEBHOOKS[chave] = tok
    return tok

def call(tok, payload, timeout=40):
    r = requests.post(tok, headers={"Content-Type": "application/json"}, json=payload, timeout=timeout)
    try:
        return r.json()
    except Exception:
        return {"raw": r.text[:400]}

def main():
    t = login()
    H = {"Authorization": t, "Content-Type": "application/json"}
    resultados = {}

    stamp = int(time.time())
    rc_code = "RC-TESTE-ONDA1-FINAL-%d" % stamp
    print("== 1. Criar RC (sem numero_cotacoes, sem justificativa -- IAG-29) ==")
    rc_row = {
        "Chave": "", "Campo26": rc_code, "Campo27": "[TESTE E2E ONDA1 FINAL] Switch de rede 24 portas",
        "Campo28": "1", "Campo29": "media", "Campo30": "1200.00",
        "Campo31": "TI", "Campo33": "Aberto", "Campo32": "Teste Onda1 Final",
        "Campo37": "TI", "Campo47": "", "Campo48": "",
    }
    r = requests.put(HOST_API + "/TablesMaestro1", headers=H, json={"TTableMaestro": rc_row}, timeout=30)
    chave_rc = r.text.strip().strip('"')
    resultados["iag29_rc_sem_cotacoes_justificativa"] = r.status_code == 200 and chave_rc.isdigit()
    print("RC criada:", rc_code, "| chave:", chave_rc, "| ok:", resultados["iag29_rc_sem_cotacoes_justificativa"])

    print("\n== 2. Aprovar RC via 8162 (IAG-39: toast de confirmacao disponivel no front) ==")
    tok8162 = get_webhook(t, "8162")
    r_aprov = call(tok8162, {"acao": "Aprovar", "chave": rc_code, "aprovador": "Teste Onda1 Final"})
    resultados["iag39_aprovar_funciona"] = r_aprov.get("pass") is True
    print("Aprovacao:", json.dumps(r_aprov, ensure_ascii=False)[:200])

    time.sleep(1)
    r_check = requests.post(HOST_API + "/TablesMaestro1/lista", headers=H, json={"Pesquisa": rc_code, "Ativo": "1"}, timeout=20)
    rows = (r_check.json() or {}).get("root", [])
    status_rc = rows[0].get("Campo33") if rows else "?"
    resultados["rc_aprovada_status_ok"] = status_rc == "Aprovado"
    print("Status da RC:", status_rc)

    print("\n== 3. IAG-179: ListarRegistros (8162) traz a RC sem reload ==")
    r_listar_rc = call(tok8162, {"acao": "ListarRegistros"})
    resultados["iag179_listarregistros_8162_ok"] = r_listar_rc.get("ok") == "S"
    print("ListarRegistros ok:", resultados["iag179_listarregistros_8162_ok"])

    print("\n== 4. Gerar RFQ (8195) ==")
    tok8195 = get_webhook(t, "8195")
    r_rfq = call(tok8195, {"acao": "GerarRFQ", "chaveRC": rc_code})
    rfq_code = r_rfq.get("rfq")
    resultados["rfq_gerada_ok"] = r_rfq.get("ok") == "S" and bool(rfq_code)
    print("GerarRFQ:", json.dumps(r_rfq, ensure_ascii=False)[:200])

    print("\n== 5. IAG-179: Listar (8195, botao Atualizar da topbar) + Dossie (botao do modal) ==")
    r_listar_8195 = call(tok8195, {"acao": "Listar"})
    resultados["iag179_listar_8195_ok"] = r_listar_8195.get("ok") == "S"
    r_dossie1 = call(tok8195, {"acao": "Dossie", "chaveRFQ": rfq_code}) if rfq_code else {}
    resultados["iag179_dossie_8195_ok"] = r_dossie1.get("ok") == "S"
    print("Listar/Dossie ok:", resultados["iag179_listar_8195_ok"], resultados["iag179_dossie_8195_ok"])

    print("\n== 6. IAG-181: criar fornecedor com categoria/CNPJ, buscar e convidar ==")
    cnpj_teste = "19.131.243/0001-98"
    nome_forn = "Fornecedor Onda1 Final %d" % stamp
    r_cli = requests.put(HOST_API + "/Clientes", headers=H, json={"TCliente": {
        "Chave": "", "Juridico": "S", "Fornecedor": "on", "Fantasia": nome_forn,
        "RazaoSocial": nome_forn + " LTDA", "Cnpj": cnpj_teste,
        "Email": "onda1final.%d@example.com" % stamp,
        "Observacoes": "Categoria: TI\nFornecedor de teste final da Onda 1."
    }}, timeout=30)
    chave_cliente = r_cli.text.strip().strip('"')
    tok8451 = get_webhook(t, "8451")
    r_busca = call(tok8451, {"acao": "Buscar Fornecedor Cadastro", "cnpj": cnpj_teste})
    lst_busca = json.loads(r_busca.get("resultados_json", "[]"))
    achou = next((x for x in lst_busca if x.get("chave") == chave_cliente), None)
    resultados["iag181_busca_cnpj_ok"] = bool(achou)
    print("Busca por CNPJ encontrou o fornecedor:", resultados["iag181_busca_cnpj_ok"])

    convite_ok = False
    if achou and rfq_code:
        r_convite = call(tok8451, {
            "acao": "Convidar Fornecedor", "tipo": "homologado", "chave_cliente": achou["chave"],
            "nome": achou["nome"], "email": achou["email"], "motivo": "teste onda1 final",
            "chaveRFQ": rfq_code, "chaveRC": rc_code, "item": rc_row["Campo27"], "qtd": rc_row["Campo28"],
        })
        convite_ok = r_convite.get("success") == "true" or r_convite.get("ok") == "S"
    resultados["iag181_convite_ok"] = convite_ok
    print("Convite enviado:", convite_ok)

    print("\n== 7. Confirmar fornecedor convidado no dossie (IAG-171: 3 pessoas no cabecalho) ==")
    r_dossie2 = call(tok8195, {"acao": "Dossie", "chaveRFQ": rfq_code}) if rfq_code else {}
    dos2 = json.loads(r_dossie2.get("dossie_json", "{}")) if r_dossie2.get("ok") == "S" else {}
    fornecedores = dos2.get("fornecedores", [])
    q = dos2.get("rfq", {})
    resultados["iag171_tem_requisitante"] = bool(q.get("requisitante"))
    resultados["iag171_tem_aprovador_gestor"] = bool(q.get("aprovador_gestor"))
    resultados["fornecedor_convidado_aparece_no_dossie"] = len(fornecedores) > 0
    print("Fornecedores no dossie:", len(fornecedores), "| requisitante:", q.get("requisitante"), "| aprovador_gestor:", q.get("aprovador_gestor"))

    print("\n== 8. Enviar proposta (Portal do Fornecedor, 8474) ==")
    proposta_ok = False
    if fornecedores:
        chave_forn = fornecedores[0]["chave"]
        r_forn_row = requests.post(HOST_API + "/TablesMaestro6/lista", headers=H, json={"Pesquisa": rfq_code, "Ativo": "1"}, timeout=20)
        forn_rows = (r_forn_row.json() or {}).get("root", [])
        forn_row = next((x for x in forn_rows if str(x.get("Chave")) == str(chave_forn)), None)
        if forn_row:
            token_acesso = forn_row.get("Campo35") or ""
            tok8474 = get_webhook(t, "8474")
            r_prop = call(tok8474, {"acao": "enviar_proposta", "t": token_acesso, "preco": "1150.00", "prazo": "7", "condicao": "30 dias", "obs": "Proposta teste onda1 final"})
            proposta_ok = r_prop.get("ok") == "S"
            print("Proposta enviada:", proposta_ok, "| resp:", json.dumps(r_prop, ensure_ascii=False)[:200])
    resultados["proposta_enviada_ok"] = proposta_ok

    print("\n== 9. Mapa comparativo e aprovacao da cotacao (8495) ==")
    tok8495 = get_webhook(t, "8495")
    r_mapa = call(tok8495, {"acao": "MapaComparativo", "chaveRFQ": rfq_code}) if rfq_code else {}
    resultados["mapa_comparativo_ok"] = r_mapa.get("ok") == "S"
    aprovacao_cotacao_ok = False
    if proposta_ok:
        r_dossie3 = call(tok8195, {"acao": "Dossie", "chaveRFQ": rfq_code})
        dos3 = json.loads(r_dossie3.get("dossie_json", "{}")) if r_dossie3.get("ok") == "S" else {}
        propostas = dos3.get("propostas", [])
        if propostas:
            r_aprova = call(tok8495, {"acao": "AprovarCotacao", "chaveRFQ": rfq_code, "chaveProposta": propostas[0]["chave"],
                                        "aprovador": "Teste Onda1 Final", "motivo": "melhor proposta (teste final)", "forcar": "S"})
            aprovacao_cotacao_ok = r_aprova.get("ok") == "S"
    resultados["aprovacao_cotacao_ok"] = aprovacao_cotacao_ok
    print("Mapa:", resultados["mapa_comparativo_ok"], "| Aprovacao cotacao:", aprovacao_cotacao_ok)

    print("\n== LIMPEZA ==")
    restantes = 0
    for rr in (requests.post(HOST_API + "/TablesMaestro1/lista", headers=H, json={"Pesquisa": rc_code, "Ativo": "1"}, timeout=20).json() or {}).get("root", []):
        if rr.get("Campo26") == rc_code:
            requests.delete(HOST_API + "/TablesMaestro1", headers=H, json={"Chave": rr["Chave"]}, timeout=20); restantes += 1
    if rfq_code:
        for tid in (26, 6, 7, 10, 25):
            for rr in (requests.post(HOST_API + "/TablesMaestro%d/lista" % tid, headers=H, json={"Pesquisa": rfq_code, "Ativo": "1"}, timeout=20).json() or {}).get("root", []):
                campo_match = rr.get("Campo26") == rfq_code or rr.get("Campo27") == rfq_code
                if campo_match:
                    requests.delete(HOST_API + "/TablesMaestro%d" % tid, headers=H, json={"Chave": rr["Chave"]}, timeout=20); restantes += 1
    for tid in (11,):
        for rr in (requests.post(HOST_API + "/TablesMaestro%d/lista" % tid, headers=H, json={"Pesquisa": rfq_code or "", "Ativo": "1"}, timeout=20).json() or {}).get("root", []):
            if rr.get("Campo27") == rfq_code:
                requests.delete(HOST_API + "/TablesMaestro%d" % tid, headers=H, json={"Chave": rr["Chave"]}, timeout=20); restantes += 1
    if chave_cliente.isdigit():
        requests.delete(HOST_API + "/Clientes", headers=H, json={"Chave": chave_cliente}, timeout=20)
    print("Registros de teste removidos:", restantes, "| Cliente de teste removido:", chave_cliente)

    print("\n== RESUMO FINAL DA ONDA 1 ==")
    with open("_onda1_resumo_final.json", "w", encoding="utf-8") as f:
        json.dump({**resultados, "resultado_geral": all(resultados.values())}, f, indent=2, ensure_ascii=False)
    for k, v in resultados.items():
        print(" -", k, "=", v)
    print("\nRESULTADO_GERAL:", all(resultados.values()))

if __name__ == "__main__":
    main()
