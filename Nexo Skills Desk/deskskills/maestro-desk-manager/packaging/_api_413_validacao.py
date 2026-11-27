"""Mapeia TODOS os Maestros ativos via API e testa escrita idempotente em cada um.

Idempotente: para cada Maestro, le o Fluxo AO VIVO e reenvia EXATAMENTE o mesmo
conteudo (nao altera producao). Registra b64_len, body_len e status HTTP (200/413/erro).
Objetivo: validar se o erro 413 ainda ocorre em algum Maestro hoje.

Nao imprime segredos. Salva relatorio em _api_413_validacao.txt (tabela) e .json.
"""
import json, urllib.parse, base64, urllib.error
from _dm_conn import login, api_post, raw_post, HOST_ENV

token = login()

def listar_maestros():
    seen = {}
    for term in ["", "Nexo", "RC", "RFQ", "Master", "Alcada", "Config",
                 "Spend", "Home", "Portal", "Compras", "Central", "Agent"]:
        raw = api_post(token, "/Maestro/lista",
                       {"Pesquisa": term, "Ativo": "1", "Ordem": []},
                       extra={"App": "Panel", "Mobile": "false"}, host=HOST_ENV)
        try:
            j = json.loads(raw)
        except Exception:
            continue
        for m in j.get("root", []):
            seen[m["Chave"]] = m.get("Nome")
    return seen

def testar_idempotente(chave):
    # ler ao vivo
    raw = api_post(token, "/Maestro", {"Chave": str(chave)},
                   extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
    d = json.loads(raw)
    tm = d.get("TMaestro", {})
    fluxo_str = tm.get("Fluxo")
    if not fluxo_str:
        return {"chave": chave, "status": "SEM_FLUXO", "b64_len": 0, "body_len": 0}
    fluxo = json.loads(fluxo_str)
    fj = json.dumps(fluxo, ensure_ascii=False)
    fb = base64.b64encode(urllib.parse.quote(fj, safe='').encode()).decode()
    dados = {"TMaestro": {"Chave": str(chave), "Fluxo": fb, "Panel": "FluxoMConstrutor"}}
    body = "Dados=" + urllib.parse.quote(json.dumps(dados), safe='') + "&Menu=FluxoMConstrutor&App=Ticket"
    try:
        raw_post(token, "/Maestro", body, host=HOST_ENV)
        return {"chave": chave, "status": "OK-200", "b64_len": len(fb), "body_len": len(body)}
    except urllib.error.HTTPError as e:
        return {"chave": chave, "status": "HTTP-%d" % e.code, "b64_len": len(fb),
                "body_len": len(body), "server": dict(e.headers.items()).get("Server", "?")}
    except Exception as e:
        return {"chave": chave, "status": "ERR", "b64_len": len(fb),
                "body_len": len(body), "detail": str(e)[:120]}

maestros = listar_maestros()
resultados = []
for chave in sorted(maestros):
    r = testar_idempotente(chave)
    r["nome"] = maestros[chave]
    resultados.append(r)
    print("%s | b64=%7d | %s | %s" % (
        chave, r.get("b64_len", 0), r.get("status"), maestros[chave]))

# ordenar por tamanho para ver a fronteira
resultados_ord = sorted(resultados, key=lambda x: x.get("b64_len", 0))
linhas = ["chave | b64_len | body_len | status | nome"]
for r in resultados_ord:
    linhas.append("%s | %7d | %8d | %-8s | %s" % (
        r["chave"], r.get("b64_len", 0), r.get("body_len", 0),
        r.get("status"), r.get("nome")))
open("_api_413_validacao.txt", "w", encoding="utf-8").write("\n".join(linhas))
json.dump(resultados_ord, open("_api_413_validacao.json", "w", encoding="utf-8"),
          ensure_ascii=False, indent=2)

falhas = [r for r in resultados if r.get("status", "").startswith("HTTP-413")]
print("\nTOTAL_MAESTROS", len(resultados))
print("TOTAL_413", len(falhas))
print("MAIOR_B64_OK", max((r["b64_len"] for r in resultados if r.get("status")=="OK-200"), default=0))
