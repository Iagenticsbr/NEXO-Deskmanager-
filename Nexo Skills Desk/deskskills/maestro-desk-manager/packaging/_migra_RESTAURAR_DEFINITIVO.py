"""RESTAURACAO DEFINITIVA (formato correto = base64): reconstroi o Fluxo
completo do 8195 a partir do backup valido (77960 chars), aplica:
1. _rows(H,3,...)/_put(H,3,...) -> 26 (Listar, Dossie, GerarRFQ)
2. PARSE_Page_Html -> proxy pequeno que busca do Maestro UI (008731)
e grava usando o formato BASE64 (correto, confirmado por teste), nao o
formato JSON-string-direto (que corrompe o Fluxo).
"""
import json, re, sys, time, base64, urllib.parse
from _dm_conn import login, _req, HOST_ENV, api_post

BACKUP_PATH = "backups/IAG-42-APONTAR26-8195-20260929T174353/maestro-8195.json"
UI_TOKEN_GET = json.load(open("_ui_maestro_info.json", encoding="utf-8"))["token_get"]

def substituir_3_por_26(texto):
    nova = re.sub(r"_rows\(H,\s*3\b", "_rows(H, 26", texto)
    nova = re.sub(r"_rows\(H,\s*3,", "_rows(H, 26,", nova)
    nova = re.sub(r"_put\(H,\s*3,", "_put(H, 26,", nova)
    return nova

with open(BACKUP_PATH, "r", encoding="utf-8") as f:
    d = json.load(f)
tm_backup = d["TMaestro"]
fluxo = json.loads(tm_backup["Fluxo"])
blocos = fluxo["config"]
print("Blocos no backup:", [b["name"] for b in blocos])

for b in blocos:
    if b["name"] in ("PARSE_Listar", "PARSE_Dossie", "PARSE_GerarRFQ"):
        antigo = b["jsonata"]
        novo = substituir_3_por_26(antigo)
        n = len(re.findall(r"_rows\(H,\s*3\b|_put\(H,\s*3,", antigo))
        print("Bloco %s: %d substituicoes" % (b["name"], n))
        b["jsonata"] = novo
    elif b["name"] == "PARSE_Page_Html":
        tam_antes = len(b["jsonata"])
        proxy_code = (
            "#python,resultado!\n"
            "def logica(memoria):\n"
            " import requests\n"
            " try:\n"
            "  r = requests.get(%r, timeout=20)\n"
            "  return r.text\n"
            " except Exception as e:\n"
            "  return \"<html><body>Erro ao carregar UI: %%s</body></html>\" %% str(e)[:200]\n"
            "resultado = logica(memoria)\n"
        ) % UI_TOKEN_GET
        b["jsonata"] = proxy_code
        print("Bloco PARSE_Page_Html: %d -> %d bytes" % (tam_antes, len(proxy_code)))

fluxo["config"] = blocos
fjson = json.dumps(fluxo, ensure_ascii=False)
print("Novo Fluxo (JSON) len:", len(fjson))

# validacao local
checagem = json.loads(fjson)
assert len(checagem["config"]) == len(blocos)
print("Validacao local OK.")

fb64 = base64.b64encode(urllib.parse.quote(fjson).encode()).decode()
print("Fluxo base64 len:", len(fb64))

dados2 = json.dumps({"TMaestro": {"Chave": "008195", "Fluxo": fb64, "Panel": "FluxoMConstrutor"}}, ensure_ascii=False)
body2 = "Dados=" + urllib.parse.quote(dados2) + "&Menu=FluxoMConstrutor&App=Ticket"
print("Payload final (form-urlencoded):", len(body2.encode()), "bytes")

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

print("\nVerificando resultado...")
time.sleep(2)
raw2 = api_post(t, "/Maestro", {"Chave": "8195"}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
d2 = json.loads(raw2)
fluxo2_str = d2["TMaestro"]["Fluxo"]
print("Fluxo len apos gravacao:", len(fluxo2_str))
try:
    fluxo2 = json.loads(fluxo2_str)
    print("Blocos apos gravacao:", [b["name"] for b in fluxo2["config"]])
except Exception as e:
    print("ERRO ao parsear Fluxo gravado:", e)
