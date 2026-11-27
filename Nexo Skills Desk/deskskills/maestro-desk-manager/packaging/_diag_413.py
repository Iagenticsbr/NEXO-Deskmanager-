"""Diagnostico da causa do HTTP-413 nos Maestros 8276, 8495, 8238.

Idempotente: sempre reenvia o conteudo lido AO VIVO (nao altera producao).

Fase A - captura completa do 413: headers de resposta, Server, corpo do erro,
         para os 3 que falham + 1 que passa (8162, controle).
Fase B - repeticao: reenvia cada um dos 3 varias vezes seguidas e mede a taxa
         de 200 vs 413 (separa throttling intermitente de corte deterministico).

Nao imprime segredos. Salva _diag_413.json e _diag_413.txt.
"""
import json, urllib.parse, base64, urllib.error, time
from _dm_conn import login, api_post, raw_post, HOST_ENV, HOST_API

token = login()

def ler_body(chave):
    raw = api_post(token, "/Maestro", {"Chave": str(chave)},
                   extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
    d = json.loads(raw)
    fluxo = json.loads(d["TMaestro"]["Fluxo"])
    fj = json.dumps(fluxo, ensure_ascii=False)
    fb = base64.b64encode(urllib.parse.quote(fj, safe='').encode()).decode()
    dados = {"TMaestro": {"Chave": str(chave), "Fluxo": fb, "Panel": "FluxoMConstrutor"}}
    body = "Dados=" + urllib.parse.quote(json.dumps(dados), safe='') + "&Menu=FluxoMConstrutor&App=Ticket"
    return fb, body

def enviar(chave, body, host):
    try:
        raw_post(token, "/Maestro", body, host=host)
        return {"status": 200, "server": None, "headers": {}, "errbody": None}
    except urllib.error.HTTPError as e:
        hdrs = dict(e.headers.items())
        try:
            eb = e.read().decode("utf-8", errors="replace")[:800]
        except Exception:
            eb = "(sem corpo)"
        return {"status": e.code, "server": hdrs.get("Server", "?"),
                "headers": hdrs, "errbody": eb}
    except Exception as e:
        return {"status": "ERR", "detail": str(e)[:200]}

report = {"faseA": [], "faseB": []}

# ---- Fase A: capturar detalhes do 413 (3 falhos) + controle (8162 passa) ----
for chave in [8276, 8495, 8238, 8162]:
    fb, body = ler_body(chave)
    r = enviar(chave, body, HOST_ENV)
    r["chave"] = chave
    r["b64_len"] = len(fb)
    r["body_len"] = len(body)
    report["faseA"].append(r)
    print("FASE-A", chave, "b64=", len(fb), "->", r["status"], "server=", r.get("server"))
    if r.get("errbody"):
        print("   errbody:", r["errbody"][:200])

# ---- Fase B: repeticao para detectar intermitencia ----
for chave in [8276, 8495, 8238]:
    fb, body = ler_body(chave)
    seq = []
    for i in range(8):
        r = enviar(chave, body, HOST_ENV)
        seq.append(r["status"])
        time.sleep(0.4)
    report["faseB"].append({"chave": chave, "b64_len": len(fb), "sequencia": seq,
                            "n_200": seq.count(200), "n_413": seq.count(413)})
    print("FASE-B", chave, "b64=", len(fb), "seq=", seq)

json.dump(report, open("_diag_413.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)

linhas = ["== FASE A (detalhe do 413) =="]
for r in report["faseA"]:
    linhas.append("chave=%s b64=%d status=%s server=%s" % (
        r["chave"], r["b64_len"], r["status"], r.get("server")))
    if r.get("headers"):
        linhas.append("   headers=%s" % json.dumps(r["headers"], ensure_ascii=False))
    if r.get("errbody"):
        linhas.append("   errbody=%s" % r["errbody"][:400])
linhas.append("")
linhas.append("== FASE B (repeticao / intermitencia) ==")
for r in report["faseB"]:
    linhas.append("chave=%s b64=%d  200=%d 413=%d  seq=%s" % (
        r["chave"], r["b64_len"], r["n_200"], r["n_413"], r["sequencia"]))
open("_diag_413.txt", "w", encoding="utf-8").write("\n".join(linhas))
print("\nOK - relatorio em _diag_413.txt / _diag_413.json")
