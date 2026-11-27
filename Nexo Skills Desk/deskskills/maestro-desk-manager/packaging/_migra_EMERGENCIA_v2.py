"""RESTAURACAO DE EMERGENCIA v2: reconstroi o Fluxo completo (com a correcao
3->26 + proxy do Page_Html) a partir do backup VALIDO (77960 chars), e grava
essa versao REDUZIDA (que tem mais chance de passar pelo teto de payload).
"""
import json, re, sys, time
from _dm_conn import login, raw_put, HOST_ENV

BACKUP_PATH = "backups/IAG-42-APONTAR26-8195-20260929T174353/maestro-8195.json"
UI_TOKEN_GET = json.load(open("_ui_maestro_info.json", encoding="utf-8"))["token_get"]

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
novo_fluxo_str = json.dumps(fluxo, ensure_ascii=False)
print("Novo Fluxo len:", len(novo_fluxo_str))

# validar que o novo fluxo parseia de volta corretamente ANTES de enviar
checagem = json.loads(novo_fluxo_str)
assert len(checagem["config"]) == len(blocos), "contagem de blocos nao bate"
print("Validacao local OK.")

tm["Fluxo"] = novo_fluxo_str
body = json.dumps({"TMaestro": tm}, ensure_ascii=False)

# validar que o body inteiro reparse corretamente e o Fluxo interno bate
checagem2 = json.loads(body)
assert len(checagem2["TMaestro"]["Fluxo"]) == len(novo_fluxo_str), "Fluxo nao bateu no reparse do body"
print("Validacao do body OK. Tamanho body:", len(body))

t = login()
form = {"Dados": body, "Menu": "FluxoMConstrutor", "App": "Ticket"}
ultimo = None
for i in range(1, 15):
    try:
        out = raw_put(t, "/Maestro", form, host=HOST_ENV)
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

print("\nGravado. Verificando resultado...")
from _dm_conn import api_post
raw2 = api_post(t, "/Maestro", {"Chave": "8195"}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
d2 = json.loads(raw2)
print("Fluxo len apos gravacao:", len(d2["TMaestro"]["Fluxo"]))
print("Versao:", d2["TMaestro"].get("Versao"))
