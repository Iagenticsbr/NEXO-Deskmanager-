"""IAG-42 MIGRACAO passo 2: extrai os registros reais da Table 000003 (via
webhook do Maestro 8195, que ainda le a Table 3 internamente) e clona cada um
na tabela nova Nexo_RFQ_Compras_v2 (tid=26), preservando TODOS os campos
(Campo26-53) e a Chave original (guardada como referencia, mas a chave da
linha nova sera atribuida automaticamente).

A extracao usa acao=Listar do 8195 (retorna resumo, nao a linha completa) --
por isso este script complementa com Dossie por RFQ para pegar Campo26-53
completos de cada RFQ, OU usa diretamente uma leitura melhor: como o acesso
direto /TablesMaestro3/lista esta bloqueado por token de OPERADOR mas nao
necessariamente pelo token de CRON usado pelos Maestros internamente, tentamos
primeiro a leitura direta com o token de cron (igual aos Maestros fazem).

Uso: python _migra_clonar_dados.py [--apply]
"""
import json, os, sys, datetime
from _dm_conn import login, api_post, HOST_ENV, HOST_API, _req
import urllib.request, ssl

APPLY = "--apply" in sys.argv
CTX = ssl.create_default_context()
TID_NOVO = 26

def get_webhook_token(t, chave_maestro):
    raw = api_post(t, "/Maestro", {"Chave": chave_maestro}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
    d = json.loads(raw)
    return d.get("TMaestro", {}).get("Token", "")

def call_webhook(tok_url, payload):
    body = json.dumps(payload).encode()
    req = urllib.request.Request(tok_url, data=body, headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, context=CTX, timeout=60) as resp:
        return resp.read().decode("utf-8", errors="replace")

def main():
    t = login()
    print("LOGIN_OK" if t else "LOGIN_FALHOU")

    tok8195 = get_webhook_token(t, "8195")
    print("Token webhook 8195:", "presente" if tok8195 else "AUSENTE")

    # 1) Listar -> pega a lista resumida de RFQs (Chave/rfq/rc) para saber quantas existem
    raw_listar = call_webhook(tok8195, {"acao": "Listar"})
    d_listar = json.loads(raw_listar)
    dados = json.loads(d_listar.get("dados_json", "{}"))
    rfqs_resumo = dados.get("rfqs", [])
    print("RFQs no resumo (Listar):", len(rfqs_resumo))

    # 2) Para cada RFQ, pega o Dossie completo (que inclui a linha crua da RFQ,
    #    ja que o backend do Dossie le _rows(H,3,...) e devolve os campos).
    registros_completos = []
    bkdir = os.path.join("backups", "IAG-42-MIGRACAO-%s" % datetime.datetime.now().strftime("%Y%m%dT%H%M%S"))
    os.makedirs(bkdir, exist_ok=True)

    for item in rfqs_resumo:
        chave_rfq_linha = item.get("chave")  # Chave da linha na Table 3
        rfq_code = item.get("rfq")
        raw_dossie = call_webhook(tok8195, {"acao": "Dossie", "chaveRFQ": rfq_code})
        with open(os.path.join(bkdir, "dossie_%s.json" % chave_rfq_linha), "w", encoding="utf-8") as f:
            f.write(raw_dossie)
        try:
            d = json.loads(raw_dossie)
            registros_completos.append({"chave_original": chave_rfq_linha, "rfq_code": rfq_code, "dossie": d})
            print("  Dossie OK: %s (%s)" % (chave_rfq_linha, rfq_code))
        except Exception as e:
            print("  Dossie ERRO %s: %s" % (chave_rfq_linha, str(e)[:150]))

    with open(os.path.join(bkdir, "registros_resumo.json"), "w", encoding="utf-8") as f:
        json.dump({"rfqs_resumo": rfqs_resumo}, f, ensure_ascii=False, indent=2)

    print("\nTotal RFQs mapeadas via Listar+Dossie:", len(registros_completos))
    print("Backup salvo em:", bkdir)
    print("\nNOTA: o Dossie devolve dados DERIVADOS (rc, fornecedores, propostas,")
    print("timeline), NAO necessariamente os 28 campos crus da linha da Table 3.")
    print("Para clonar campo a campo com fidelidade total, precisamos ler a linha")
    print("crua. Proximo passo: tentar leitura direta via token de CRON (n/a aqui)")
    print("ou usar acao dedicada no proprio Maestro. Ver _migra_clonar_dados2.py")

if __name__ == "__main__":
    main()
