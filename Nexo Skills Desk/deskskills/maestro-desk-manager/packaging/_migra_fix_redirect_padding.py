import json, sys, time, base64, urllib.parse
from _dm_conn import login, _req, HOST_ENV, api_post

UI_TOKEN_GET = json.load(open("_ui_maestro_info.json", encoding="utf-8"))["token_get"]

t = login()
raw = api_post(t, "/Maestro", {"Chave": "8195"}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
d = json.loads(raw)
tm = d["TMaestro"]
fluxo = json.loads(tm["Fluxo"])
blocos = fluxo["config"]

padding = "<!-- " + ("x" * 2000) + " -->"
redirect_html = (
    "<!DOCTYPE html><html><head><meta charset=\"UTF-8\">"
    "<meta http-equiv=\"refresh\" content=\"0;url=%s\">"
    "<script>window.location.replace(%s);</script>"
    "</head><body>Carregando...%s</body></html>"
) % (UI_TOKEN_GET, json.dumps(UI_TOKEN_GET), padding)

for b in blocos:
    if b["name"] == "PARSE_Page_Html":
        print("Novo len (com padding):", len(redirect_html))
        b["jsonata"] = redirect_html

fluxo["config"] = blocos
fjson = json.dumps(fluxo, ensure_ascii=False)
json.loads(fjson)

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

time.sleep(2)
import urllib.request, ssl
CTX = ssl.create_default_context()
raw2 = api_post(t, "/Maestro", {"Chave": "8195"}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
d2 = json.loads(raw2)
tok_get2 = d2["TMaestro"]["TokenGet"]
req2 = urllib.request.Request(tok_get2, method="GET")
with urllib.request.urlopen(req2, context=CTX, timeout=30) as resp:
    html_out = resp.read().decode("utf-8", errors="replace")
print("RESULTADO (300 chars):", html_out[:300])
