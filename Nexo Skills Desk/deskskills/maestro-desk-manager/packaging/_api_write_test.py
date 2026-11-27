"""Valida EMPIRICAMENTE se da' para escrever o campo Fluxo via API externa.

Idempotente: reenvia EXATAMENTE o mesmo conteudo lido ao vivo (nao altera producao),
com backup antes. Testa um Maestro pequeno (deve passar) e o 8238 grande (para
reproduzir ou nao o 413). Em caso de erro HTTP, captura codigo + headers + corpo
para identificar a camada que impoe o limite. Nao imprime segredos.
"""
import json, urllib.parse, base64, datetime, os, urllib.error
from _dm_conn import login, api_post, raw_post, HOST_ENV, HOST_API

token = login()

def reenviar_idempotente(chave, host, host_label):
    raw = api_post(token, "/Maestro", {"Chave": str(chave)},
                   extra={"Origem": "Construtor", "App": "Ticket"}, host=host)
    d = json.loads(raw)
    fluxo = json.loads(d["TMaestro"]["Fluxo"])

    # backup de seguranca antes de qualquer escrita
    ts = datetime.datetime.now().strftime("%Y%m%dT%H%M%S")
    bkdir = os.path.join("backups", "APIWRITE-%s-%s" % (chave, ts))
    os.makedirs(bkdir, exist_ok=True)
    json.dump(d, open(os.path.join(bkdir, "maestro-%s.json" % chave), "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)

    fj = json.dumps(fluxo, ensure_ascii=False)
    fb = base64.b64encode(urllib.parse.quote(fj, safe='').encode()).decode()
    dados = {"TMaestro": {"Chave": str(chave), "Fluxo": fb, "Panel": "FluxoMConstrutor"}}
    body = "Dados=" + urllib.parse.quote(json.dumps(dados), safe='') + "&Menu=FluxoMConstrutor&App=Ticket"
    try:
        resp = raw_post(token, "/Maestro", body, host=host)
        return {"chave": chave, "host": host_label, "b64_len": len(fb), "body_len": len(body),
                "status": "OK-200", "resp_head": resp[:200]}
    except urllib.error.HTTPError as e:
        hdrs = dict(e.headers.items())
        try:
            errbody = e.read().decode("utf-8", errors="replace")[:500]
        except Exception:
            errbody = "(sem corpo)"
        return {"chave": chave, "host": host_label, "b64_len": len(fb), "body_len": len(body),
                "status": "HTTP-%d" % e.code,
                "server": hdrs.get("Server", "?"),
                "hdr_len_hint": {k: hdrs[k] for k in hdrs if "length" in k.lower() or "max" in k.lower()},
                "errbody": errbody}
    except Exception as e:
        return {"chave": chave, "host": host_label, "b64_len": len(fb), "body_len": len(body),
                "status": "ERR", "detail": str(e)[:200]}

results = []
# 1) pequeno via HOST_ENV (prefixo)  -> prova que escrita funciona
results.append(reenviar_idempotente(8704, HOST_ENV, "ENV"))
# 2) grande via HOST_ENV -> reproduz 413?
results.append(reenviar_idempotente(8238, HOST_ENV, "ENV"))
# 3) grande via HOST_API (api.desk.ms) -> compara camada
results.append(reenviar_idempotente(8238, HOST_API, "API"))

out = json.dumps(results, ensure_ascii=False, indent=2)
open("_api_write_test.txt", "w", encoding="utf-8").write(out)
print(out)
