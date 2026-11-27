"""Corrige o bloco PARSE_Page_Html do 8195: o proxy precisa devolver o HTML
como resultado de um bloco Python que retorna STRING pura (nao dict), e a
plataforma parece exigir que caracteres de controle (\r, etc.) sejam
removidos/normalizados antes. Ajusta e regrava (formato base64 correto).
"""
import json, re, sys, time, base64, urllib.parse
from _dm_conn import login, _req, HOST_ENV, api_post

UI_TOKEN_GET = json.load(open("_ui_maestro_info.json", encoding="utf-8"))["token_get"]

t = login()
raw = api_post(t, "/Maestro", {"Chave": "8195"}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
d = json.loads(raw)
tm = d["TMaestro"]
fluxo = json.loads(tm["Fluxo"])
blocos = fluxo["config"]

for b in blocos:
    if b["name"] == "PARSE_Page_Html":
        proxy_code = (
            "#python,resultado!\n"
            "def logica(memoria):\n"
            " import requests\n"
            " try:\n"
            "  r = requests.get(%r, timeout=20)\n"
            "  txt = r.text\n"
            "  txt = txt.replace(chr(13), '')\n"
            "  return txt\n"
            " except Exception as e:\n"
            "  return \"<html><body>Erro ao carregar UI: %%s</body></html>\" %% str(e)[:200]\n"
            "resultado = logica(memoria)\n"
        ) % UI_TOKEN_GET
        b["jsonata"] = proxy_code
        print("Novo proxy_code len:", len(proxy_code))

fluxo["config"] = blocos
fjson = json.dumps(fluxo, ensure_ascii=False)
print("Fluxo JSON len:", len(fjson))
json.loads(fjson)  # valida

fb64 = base64.b64encode(urllib.parse.quote(fjson).encode()).decode()
dados2 = json.dumps({"TMaestro": {"Chave": "008195", "Fluxo": fb64, "Panel": "FluxoMConstrutor"}}, ensure_ascii=False)
body2 = "Dados=" + urllib.parse.quote(dados2) + "&Menu=FluxoMConstrutor&App=Ticket"
print("Payload:", len(body2.encode()), "bytes")

ultimo = None
for i in range(1, 12):
    try:
        out = _req(HOST_ENV + "/Maestro", data=body2,
            headers={"Authorization": t, "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"}, method="PUT")
        print("PUT (tentativa %d):" % i, out[:150])
        ultimo = None
        break
    except Exception as e:
        ultimo = e
        print("tentativa %d falhou: %s" % (i, str(e)[:150]))
        time.sleep(min(4 * i, 15))
if ultimo:
    print("FALHOU:", str(ultimo)[:200])
    sys.exit(1)
