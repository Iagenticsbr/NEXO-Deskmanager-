"""Probe NAO-DESTRUTIVO do limite real de tamanho do campo Fluxo no 8238.

Estrategia: reler o Fluxo AO VIVO e reenviar EXATAMENTE o mesmo conteudo
(idempotente - nao altera nada). Se o servidor aceitar b64=254424, o teto de
150k anotado antes e' falso. Tambem faz backup antes por seguranca.

Nao imprime segredos. Grava resultado em _limit_probe.txt.
"""
import json, urllib.parse, base64, datetime, os
from _dm_conn import login, api_post, raw_post, HOST_ENV

CHAVE = "8238"
token = login()

# 1) reler AO VIVO
raw = api_post(token, "/Maestro", {"Chave": CHAVE},
               extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
d = json.loads(raw)
fluxo_str = d["TMaestro"]["Fluxo"]

# backup de seguranca
ts = datetime.datetime.now().strftime("%Y%m%dT%H%M%S")
bkdir = os.path.join("backups", "LIMIT-PROBE-%s" % ts)
os.makedirs(bkdir, exist_ok=True)
json.dump(d, open(os.path.join(bkdir, "maestro-8238.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=2)

# 2) reencode identico (mesmo conteudo, so passando pelo pipeline de envio)
fluxo = json.loads(fluxo_str)
fluxo_json = json.dumps(fluxo, ensure_ascii=False)
fluxo_urlenc = urllib.parse.quote(fluxo_json, safe='')
fluxo_b64 = base64.b64encode(fluxo_urlenc.encode("utf-8")).decode("utf-8")

# 3) reenviar IDENTICO via FluxoMConstrutor (idempotente)
dados = {"TMaestro": {"Chave": CHAVE, "Fluxo": fluxo_b64, "Panel": "FluxoMConstrutor"}}
body = "Dados=" + urllib.parse.quote(json.dumps(dados), safe='') + "&Menu=FluxoMConstrutor&App=Ticket"
resp = raw_post(token, "/Maestro", body, host=HOST_ENV)

# 4) reler de novo para confirmar que nao quebrou
raw2 = api_post(token, "/Maestro", {"Chave": CHAVE},
                extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
d2 = json.loads(raw2)
fluxo_str2 = d2["TMaestro"]["Fluxo"]
igual = (json.loads(fluxo_str2) == fluxo)

out = []
out.append("B64_LEN %d" % len(fluxo_b64))
out.append("BODY_LEN %d" % len(body))
out.append("RESP_HEAD %s" % resp[:200].replace("\n", " "))
out.append("RELIDO_IGUAL %s" % igual)
open("_limit_probe.txt", "w", encoding="utf-8").write("\n".join(out))
print("\n".join(out))
