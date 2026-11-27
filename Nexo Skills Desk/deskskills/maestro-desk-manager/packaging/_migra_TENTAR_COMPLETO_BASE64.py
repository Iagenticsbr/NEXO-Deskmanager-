"""Testa se, usando o formato BASE64 correto (que evita a corrupcao), o
payload COMPLETO original (com HTML de 61KB, sem proxy) agora e' aceito.
Se sim, nao precisamos do Maestro UI/proxy -- so precisavamos do formato certo.
"""
import json, re, sys, time, base64, urllib.parse
from _dm_conn import login, _req, HOST_ENV, api_post

BACKUP_PATH = "backups/IAG-42-APONTAR26-8195-20260929T174353/maestro-8195.json"

def substituir_3_por_26(texto):
    nova = re.sub(r"_rows\(H,\s*3\b", "_rows(H, 26", texto)
    nova = re.sub(r"_rows\(H,\s*3,", "_rows(H, 26,", nova)
    nova = re.sub(r"_put\(H,\s*3,", "_put(H, 26,", nova)
    return nova

with open(BACKUP_PATH, "r", encoding="utf-8") as f:
    d = json.load(f)
tm = d["TMaestro"]
fluxo = json.loads(tm["Fluxo"])
blocos = fluxo["config"]

for b in blocos:
    if b["name"] in ("PARSE_Listar", "PARSE_Dossie", "PARSE_GerarRFQ"):
        antigo = b["jsonata"]
        b["jsonata"] = substituir_3_por_26(antigo)
        print("Bloco %s atualizado" % b["name"])
    # PARSE_Page_Html fica INTACTO (HTML original de 61KB)

fluxo["config"] = blocos
fjson = json.dumps(fluxo, ensure_ascii=False)
print("Fluxo JSON len (completo, com HTML original):", len(fjson))
json.loads(fjson)

fb64 = base64.b64encode(urllib.parse.quote(fjson).encode()).decode()
dados2 = json.dumps({"TMaestro": {"Chave": "008195", "Fluxo": fb64, "Panel": "FluxoMConstrutor"}}, ensure_ascii=False)
body2 = "Dados=" + urllib.parse.quote(dados2) + "&Menu=FluxoMConstrutor&App=Ticket"
print("Payload final (base64):", len(body2.encode()), "bytes")

t = login()
ultimo = None
for i in range(1, 15):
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

print("\nSucesso! Verificando...")
time.sleep(2)
raw2 = api_post(t, "/Maestro", {"Chave": "8195"}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
d2 = json.loads(raw2)
print("Fluxo len apos:", len(d2["TMaestro"]["Fluxo"]))
