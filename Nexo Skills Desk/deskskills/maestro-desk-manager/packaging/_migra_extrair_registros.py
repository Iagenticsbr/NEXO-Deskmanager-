"""Extrai os 12 registros da Table 000003 (Nexo_RFQ_Compras) pelo caminho que
ainda funciona: o webhook do Maestro 8195 (Token de Get), que le a Table 3
internamente (nao e' acesso direto externo).

Salva em backups/IAG-42-MIGRACAO-<timestamp>/registros-000003-extraidos.json
"""
import json, os, datetime, urllib.request, ssl
from _dm_conn import login, api_post, HOST_ENV

CTX = ssl.create_default_context()

def main():
    t = login()
    print("LOGIN_OK" if t else "LOGIN_FALHOU")

    # ler o Maestro 8195 para obter o Token do webhook (URL com ?token=...)
    raw = api_post(t, "/Maestro", {"Chave": "8195"}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
    d = json.loads(raw)
    tok_url = d.get("TMaestro", {}).get("Token", "")
    print("8195 webhook token:", "presente" if tok_url else "AUSENTE")
    if not tok_url:
        print("Sem token de webhook -- abortando.")
        return

    # A acao/estrutura exata depende do Fluxo do 8195. Tentamos as acoes mais
    # plausiveis com base no BEGIN_init (acao, chaveRFQ, chaveRC).
    tentativas = [
        {"acao": "Listar"},
        {"acao": "ListarRFQ"},
        {"acao": "Dossie"},
    ]
    bkdir = os.path.join("backups", "IAG-42-MIGRACAO-%s" % datetime.datetime.now().strftime("%Y%m%dT%H%M%S"))
    os.makedirs(bkdir, exist_ok=True)

    for payload in tentativas:
        body = json.dumps(payload).encode()
        req = urllib.request.Request(tok_url, data=body, headers={"Content-Type": "application/json"}, method="POST")
        try:
            with urllib.request.urlopen(req, context=CTX, timeout=60) as resp:
                out = resp.read().decode("utf-8", errors="replace")
            print("acao=%s -> len=%d -- %s" % (payload["acao"], len(out), out[:200]))
            fname = "webhook_8195_%s.json" % payload["acao"]
            with open(os.path.join(bkdir, fname), "w", encoding="utf-8") as f:
                f.write(out)
        except Exception as e:
            print("acao=%s -> ERRO %s" % (payload["acao"], str(e)[:150]))

    print("\nSalvo em:", bkdir)

if __name__ == "__main__":
    main()
