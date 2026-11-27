"""TESTE E2E POS-MIGRACAO IAG-42: valida o fluxo completo
RC -> aprovacao (alcada) -> RFQ (tabela nova 26) -> convite fornecedor ->
proposta -> mapa comparativo -> aprovacao da cotacao -> OC.

Usa RC rotulada [TESTE E2E POS-MIGRACAO] para facil identificacao/limpeza.
"""
import json, time, datetime
import requests
from _dm_conn import login, HOST_API, HOST_ENV, api_post

WEBHOOKS = {}

def get_webhook(t, chave):
    if chave in WEBHOOKS:
        return WEBHOOKS[chave]
    raw = api_post(t, "/Maestro", {"Chave": chave}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
    d = json.loads(raw)
    tok = d["TMaestro"]["Token"]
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
    print("== LOGIN ==", "OK" if t else "FALHOU")
    H = {"Authorization": t, "Content-Type": "application/json"}

    stamp = int(time.time())
    rc_code = "RC-TESTE-E2E-POSMIGRACAO-%d" % stamp
    print("\n== 1. Criar RC ==")
    rc_row = {
        "Chave": "", "Campo26": rc_code,
        "Campo27": "[TESTE E2E POS-MIGRACAO] Cabo HDMI 2m",
        "Campo28": "3", "Campo29": "baixa", "Campo30": "150.00",
        "Campo31": "TI", "Campo33": "Aberto", "Campo32": "Teste E2E PosMigracao",
        "Campo51": "ronaldo.bueno@iagentics.com.br",
    }
    r = requests.put(HOST_API + "/TablesMaestro1", headers=H, json={"TTableMaestro": rc_row}, timeout=30)
    chave_rc = r.text.strip().strip('"')
    print("RC criada. Codigo:", rc_code, "| Chave:", chave_rc)

    print("\n== 2. Aprovar RC (Maestro 8162 - Alcada) ==")
    tok8162 = get_webhook(t, "8162")
    r_aprov = call(tok8162, {"acao": "Aprovar", "chave": rc_code, "aprovador": "Teste E2E PosMigracao"})
    print("Aprovacao:", json.dumps(r_aprov, ensure_ascii=False)[:400])

    # confirma status
    time.sleep(1)
    r_check = requests.post(HOST_API + "/TablesMaestro1/lista", headers=H, json={"Pesquisa": rc_code, "Ativo": "1"}, timeout=20)
    rows = (r_check.json() or {}).get("root", [])
    status_rc = rows[0].get("Campo33") if rows else "?"
    print("Status da RC apos tentativa de aprovacao:", status_rc)

    print("\n== 3. Gerar RFQ (Maestro 8195 -> tabela 26) ==")
    tok8195 = get_webhook(t, "8195")
    r_rfq = call(tok8195, {"acao": "GerarRFQ", "chaveRC": rc_code})
    print("GerarRFQ:", json.dumps(r_rfq, ensure_ascii=False)[:400])

    if r_rfq.get("ok") != "S":
        print("\nABORTANDO: RFQ nao foi gerada. Provavelmente a RC nao foi aprovada automaticamente.")
        print("Isso pode ser esperado se a aprovacao via 8162 exigir outros parametros (aprovador cadastrado, alcada, etc).")
        return

    rfq_code = r_rfq.get("rfq")
    print("RFQ gerada:", rfq_code, "| ja_existia:", r_rfq.get("ja_existia"))

    print("\n== 4. Confirmar RFQ na tabela 26 (Listar) ==")
    r_listar = call(tok8195, {"acao": "Listar"})
    dados = json.loads(r_listar.get("dados_json", "{}"))
    achou = [x for x in dados.get("rfqs", []) if x.get("rfq") == rfq_code]
    print("RFQ encontrada no Listar:", bool(achou), "| total RFQs:", len(dados.get("rfqs", [])))

    print("\n== 5. Convidar fornecedor (Maestro 8451) ==")
    tok8451 = get_webhook(t, "8451")
    r_conv = call(tok8451, {
        "acao": "Convidar Fornecedor", "tipo": "mercado", "chave_cliente": "",
        "nome": "Fornecedor Teste E2E PosMigracao", "email": "ronaldo.bueno@iagentics.com.br",
        "motivo": "teste e2e pos-migracao", "chaveRFQ": rfq_code, "chaveRC": rc_code,
        "item": rc_row["Campo27"], "qtd": rc_row["Campo28"],
    })
    print("Convidar Fornecedor:", json.dumps(r_conv, ensure_ascii=False)[:400])

    print("\n== 6. Dossie da RFQ (confirma fornecedor convidado) ==")
    r_dos = call(tok8195, {"acao": "Dossie", "chaveRFQ": rfq_code})
    dos = json.loads(r_dos.get("dossie_json", "{}")) if r_dos.get("ok") == "S" else {}
    fornecedores = dos.get("fornecedores", [])
    print("Fornecedores convidados:", len(fornecedores))
    for f in fornecedores:
        print("  ", f.get("nome"), "|", f.get("email"), "| status:", f.get("status"), "| chave:", f.get("chave"))

    if not fornecedores:
        print("\nABORTANDO: nenhum fornecedor convidado, nao ha como continuar com proposta.")
        return

    chave_forn = fornecedores[0]["chave"]

    print("\n== 7. Enviar proposta via Portal do Fornecedor (Maestro 8474) ==")
    # precisa do TokenAcesso do fornecedor -- ver na tabela RFQ_Fornecedores (000006 -> agora tid real, sem mudanca)
    r_forn_row = requests.post(HOST_API + "/TablesMaestro6/lista", headers=H, json={"Pesquisa": rfq_code, "Ativo": "1"}, timeout=20)
    forn_rows = (r_forn_row.json() or {}).get("root", [])
    forn_row = next((x for x in forn_rows if str(x.get("Chave")) == str(chave_forn)), None)
    if not forn_row:
        print("Nao encontrei a linha do fornecedor na Table 6 para pegar o TokenAcesso. Pulando envio de proposta.")
    else:
        token_acesso = forn_row.get("Campo35") or forn_row.get("Campo34") or ""
        print("TokenAcesso (campo bruto):", token_acesso[:60] if token_acesso else "(vazio)")
        tok8474 = get_webhook(t, "8474")
        r_prop = call(tok8474, {"acao": "enviar_proposta", "t": token_acesso, "preco": "145.00", "prazo": "5", "condicao": "30 dias", "obs": "Proposta de teste E2E pos-migracao"})
        print("Enviar proposta:", json.dumps(r_prop, ensure_ascii=False)[:400])

    print("\n== 8. Mapa Comparativo (Maestro 8495 -> tabela 26) ==")
    tok8495 = get_webhook(t, "8495")
    r_mapa = call(tok8495, {"acao": "MapaComparativo", "chaveRFQ": rfq_code})
    print("MapaComparativo:", json.dumps(r_mapa, ensure_ascii=False)[:500])

    print("\n== 9. Aprovar Cotacao (se houver proposta) ==")
    r_dos2 = call(tok8195, {"acao": "Dossie", "chaveRFQ": rfq_code})
    dos2 = json.loads(r_dos2.get("dossie_json", "{}")) if r_dos2.get("ok") == "S" else {}
    propostas = dos2.get("propostas", [])
    print("Propostas recebidas:", len(propostas))
    if propostas:
        chave_prop = propostas[0]["chave"]
        r_aprova = call(tok8495, {"acao": "AprovarCotacao", "chaveRFQ": rfq_code, "chaveProposta": chave_prop,
                                    "aprovador": "Teste E2E PosMigracao", "motivo": "melhor proposta (teste)", "forcar": "S"})
        print("AprovarCotacao:", json.dumps(r_aprova, ensure_ascii=False)[:400])

        print("\n== 10. Empacotar OC ==")
        r_oc = call(tok8495, {"acao": "EmpacotarOC", "chaveRFQ": rfq_code})
        print("EmpacotarOC:", json.dumps(r_oc, ensure_ascii=False)[:400])
    else:
        print("Sem propostas -- pulando aprovacao e OC.")

    print("\n== RESUMO ==")
    with open("_e2e_hoje_resultado.json", "w", encoding="utf-8") as f:
        json.dump({"rc_code": rc_code, "chave_rc": chave_rc, "rfq_code": rfq_code}, f, indent=2)
    print("Estado salvo em _e2e_hoje_resultado.json")

if __name__ == "__main__":
    main()
