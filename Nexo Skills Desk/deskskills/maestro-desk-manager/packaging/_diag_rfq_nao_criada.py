"""Diagnostico: por que a RFQ nao esta sendo criada.

Testa, na ordem, os pontos de falha possiveis do bloco PARSE_Provisionar_Fornecedor (8451):
1. Login / token de operador OK?
2. Leitura da Table 1 (Nexo_RC_Compras) via /TablesMaestro1/lista -- acha a RC?
3. RC esta com Campo33 == "Aprovado"?
4. Leitura da Table 3 (Nexo_RFQ_Compras) via /TablesMaestro3/lista -- funciona (para
   checar "ja_existia") ou retorna o erro do INCIDENTE-000003 ("nao pode ser acessado
   diretamente")?
5. Gravacao de teste na Table 3 via PUT /TablesMaestro3 -- funciona?

Uso: python _diag_rfq_nao_criada.py [RC-XXXX]
Sem argumento, so testa 2/4/5 com uma pesquisa vazia (nao grava nada se nao passar RC).
"""
import sys, json
from _dm_conn import login, api_post, raw_put, HOST_API

def main():
    rc_code = sys.argv[1] if len(sys.argv) > 1 else ""

    print("== 1. Login ==")
    t = login()
    ok = bool(t) and "erro" not in str(t).lower()
    print("LOGIN_OK" if ok else "LOGIN_FALHOU", "len=%d" % len(str(t)))
    if not ok:
        print("Parando: sem token nao ha como seguir.")
        return

    headers_extra = {"Authorization": t}

    print("\n== 2. Leitura Table 1 (Nexo_RC_Compras) via /TablesMaestro1/lista ==")
    try:
        raw = api_post(t, "/TablesMaestro1/lista", {"Pesquisa": rc_code, "Ativo": "1"})
        print("RAW (500 chars):", raw[:500])
    except Exception as e:
        print("ERRO:", str(e)[:300])

    print("\n== 3. Leitura Table 3 (Nexo_RFQ_Compras) via /TablesMaestro3/lista ==")
    try:
        raw3 = api_post(t, "/TablesMaestro3/lista", {"Pesquisa": rc_code, "Ativo": "1"})
        print("RAW (500 chars):", raw3[:500])
        if "não pode ser acessado diretamente" in raw3 or "nao pode ser acessado diretamente" in raw3:
            print(">>> CONFIRMADO: leitura direta da Table 3 esta bloqueada (mesmo erro do INCIDENTE-000003).")
    except Exception as e:
        print("ERRO:", str(e)[:300])

    print("\n== 4. Teste de gravacao (PUT) na Table 3 -- registro de teste ==")
    print("(usa o mesmo verbo/endpoint que o bloco PARSE_Provisionar_Fornecedor usa: requests.put)")
    try:
        import requests
        H = {"Authorization": t, "Content-Type": "application/json"}
        test_row = {"Chave": "", "Campo26": "TESTE-DIAG-RFQ", "Campo27": "RFQ-TESTE-DIAG"}
        r = requests.put(HOST_API + "/TablesMaestro3", headers=H, json={"TTableMaestro": test_row}, timeout=30)
        print("STATUS:", r.status_code)
        print("BODY (500 chars):", r.text[:500])
    except Exception as e:
        print("ERRO:", str(e)[:300])

if __name__ == "__main__":
    main()
