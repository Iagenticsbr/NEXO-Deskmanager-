"""Descobre o teto real de reescrita do campo Fluxo testando reenvio IDEMPOTENTE
em Maestros de tamanhos conhecidos e diferentes. Idempotente = reenvia o mesmo
conteudo, nao altera producao. Registra qual b64_len passa (200) e qual falha (413).

Ordem crescente de tamanho para achar a fronteira:
  8704=12636, 8653=32380, 8451=64968, 8474=99888, 8197=100240,
  8195=161408, 8276=186648, 8162=188632, 8495=192940, 8238=254424
"""
import json, urllib.parse, base64
from _dm_conn import login, api_post, raw_post, HOST_ENV
import urllib.error

token = login()

def reenviar_idempotente(chave):
    raw = api_post(token, "/Maestro", {"Chave": str(chave)},
                   extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
    d = json.loads(raw)
    fluxo = json.loads(d["TMaestro"]["Fluxo"])
    fj = json.dumps(fluxo, ensure_ascii=False)
    fb = base64.b64encode(urllib.parse.quote(fj, safe='').encode()).decode()
    dados = {"TMaestro": {"Chave": str(chave), "Fluxo": fb, "Panel": "FluxoMConstrutor"}}
    body = "Dados=" + urllib.parse.quote(json.dumps(dados), safe='') + "&Menu=FluxoMConstrutor&App=Ticket"
    try:
        raw_post(token, "/Maestro", body, host=HOST_ENV)
        return len(fb), len(body), "OK-200"
    except urllib.error.HTTPError as e:
        return len(fb), len(body), "HTTP-%d" % e.code
    except Exception as e:
        return len(fb), len(body), "ERR-%s" % str(e)[:40]

ordem = [8704, 8653, 8451, 8474, 8197, 8195, 8276, 8162, 8495]
out = ["chave | b64_len | body_len | resultado"]
for ch in ordem:
    b, body, res = reenviar_idempotente(ch)
    line = "%s | %7d | %8d | %s" % (ch, b, body, res)
    out.append(line)
    print(line)
    open("_limit_scan.txt", "w", encoding="utf-8").write("\n".join(out))
