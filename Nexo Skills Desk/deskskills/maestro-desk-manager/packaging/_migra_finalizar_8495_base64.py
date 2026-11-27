"""Atualiza o Maestro 8495 (4 blocos: PARSE_FUP, PARSE_Mapa,
PARSE_AprovarCotacao, PARSE_EmpacotarOC) trocando 3->26, usando o formato
BASE64 correto (confirmado que resolve tanto a corrupcao quanto o 413).
"""
import json, re, sys, time, base64, urllib.parse
from _dm_conn import login, _req, HOST_ENV, api_post

def substituir_3_por_26(texto):
    nova = re.sub(r"_rows\(H,\s*3\b", "_rows(H, 26", texto)
    nova = re.sub(r"_rows\(H,\s*3,", "_rows(H, 26,", nova)
    nova = re.sub(r"_put\(H,\s*3,", "_put(H, 26,", nova)
    return nova

t = login()
raw = api_post(t, "/Maestro", {"Chave": "8495"}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
d = json.loads(raw)
tm = d["TMaestro"]
print("Fluxo atual len:", len(tm["Fluxo"]))
fluxo = json.loads(tm["Fluxo"])
blocos = fluxo["config"]

BLOCOS_ALVO = ["PARSE_AprovarCotacao", "PARSE_EmpacotarOC", "PARSE_FUP", "PARSE_Mapa"]
for b in blocos:
    if b["name"] in BLOCOS_ALVO:
        antigo = b["jsonata"]
        n = len(re.findall(r"_rows\(H,\s*3\b|_put\(H,\s*3,", antigo))
        b["jsonata"] = substituir_3_por_26(antigo)
        print("Bloco %s: %d substituicoes" % (b["name"], n))

fluxo["config"] = blocos
fjson = json.dumps(fluxo, ensure_ascii=False)
print("Fluxo JSON len:", len(fjson))
json.loads(fjson)  # valida

import os, datetime
bkdir = os.path.join("backups", "IAG-42-FINAL-8495-%s" % datetime.datetime.now().strftime("%Y%m%dT%H%M%S"))
os.makedirs(bkdir, exist_ok=True)
with open(os.path.join(bkdir, "maestro-8495-pre.json"), "w", encoding="utf-8") as f:
    json.dump(d, f, ensure_ascii=False, indent=2)
print("Backup salvo em:", bkdir)

fb64 = base64.b64encode(urllib.parse.quote(fjson).encode()).decode()
dados2 = json.dumps({"TMaestro": {"Chave": "008495", "Fluxo": fb64, "Panel": "FluxoMConstrutor"}}, ensure_ascii=False)
body2 = "Dados=" + urllib.parse.quote(dados2) + "&Menu=FluxoMConstrutor&App=Ticket"
print("Payload base64:", len(body2.encode()), "bytes")

ultimo = None
for i in range(1, 12):
    try:
        out = _req(HOST_ENV + "/Maestro", data=body2,
            headers={"Authorization": t, "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"}, method="PUT")
        print("PUT resp (tentativa %d):" % i, out[:150])
        ultimo = None
        break
    except Exception as e:
        ultimo = e
        print("tentativa %d falhou: %s" % (i, str(e)[:150]))
        time.sleep(min(4 * i, 15))
if ultimo:
    print("FALHOU:", str(ultimo)[:200])
    sys.exit(1)

print("\nVerificando...")
time.sleep(2)
raw2 = api_post(t, "/Maestro", {"Chave": "8495"}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
d2 = json.loads(raw2)
fluxo2_str = d2["TMaestro"]["Fluxo"]
print("Fluxo len apos:", len(fluxo2_str))
fluxo2 = json.loads(fluxo2_str)
print("Blocos:", [b["name"] for b in fluxo2["config"]])
