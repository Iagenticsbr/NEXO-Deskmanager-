"""Nova rodada: testa TODOS os Maestros ativos, 3 tentativas cada, reportando a
sequencia de status (para evidenciar intermitencia). Idempotente (reenvia o
conteudo lido ao vivo, nao altera producao). Nao imprime segredos.
"""
import json, urllib.parse, base64, urllib.error, time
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

def build_body(chave):
    raw = api_post(token, "/Maestro", {"Chave": str(chave)},
                   extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
    d = json.loads(raw)
    fluxo_str = d.get("TMaestro", {}).get("Fluxo")
    if not fluxo_str:
        return None, 0, 0
    fluxo = json.loads(fluxo_str)
    fj = json.dumps(fluxo, ensure_ascii=False)
    fb = base64.b64encode(urllib.parse.quote(fj, safe='').encode()).decode()
    dados = {"TMaestro": {"Chave": str(chave), "Fluxo": fb, "Panel": "FluxoMConstrutor"}}
    body = "Dados=" + urllib.parse.quote(json.dumps(dados), safe='') + "&Menu=FluxoMConstrutor&App=Ticket"
    return body, len(fb), len(body)

def enviar(body):
    try:
        raw_post(token, "/Maestro", body, host=HOST_ENV)
        return 200
    except urllib.error.HTTPError as e:
        return e.code
    except Exception as e:
        return "ERR"

maestros = listar_maestros()
resultados = []
for chave in sorted(maestros):
    body, b64, blen = build_body(chave)
    if body is None:
        seq = ["SEM_FLUXO"]
    else:
        seq = []
        for _ in range(3):
            seq.append(enviar(body))
            time.sleep(0.3)
    resultados.append({"chave": chave, "nome": maestros[chave], "b64_len": b64,
                       "seq": seq, "n_413": seq.count(413), "n_200": seq.count(200)})
    print("%s | b64=%7d | %s | %s" % (chave, b64, seq, maestros[chave]))

resultados.sort(key=lambda x: x["b64_len"])
linhas = ["chave | b64_len | seq(3x) | 200 | 413 | nome"]
for r in resultados:
    linhas.append("%s | %7d | %-18s | %d | %d | %s" % (
        r["chave"], r["b64_len"], str(r["seq"]), r["n_200"], r["n_413"], r["nome"]))
open("_api_413_rodada2.txt", "w", encoding="utf-8").write("\n".join(linhas))
json.dump(resultados, open("_api_413_rodada2.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
tot413 = sum(1 for r in resultados if r["n_413"] > 0)
print("\nMAESTROS_COM_ALGUM_413", tot413, "de", len(resultados))
