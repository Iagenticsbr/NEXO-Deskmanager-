"""Corrige definitivamente o PARSE_Page_Html: em vez de um bloco Python que
tenta devolver uma string HTML gigante (causa erro de serializacao interna),
usa um bloco HTML LITERAL pequeno (igual ao padrao original, sem #python)
que faz um redirect JS para a URL do Maestro UI. O navegador (dentro do
iframe do 8238) segue o redirect e carrega o HTML completo direto do
Maestro UI -- sem qualquer bloco Python no meio.
"""
import json, sys, time, base64, urllib.parse
from _dm_conn import login, _req, HOST_ENV, api_post

UI_TOKEN_GET = json.load(open("_ui_maestro_info.json", encoding="utf-8"))["token_get"]

t = login()
raw = api_post(t, "/Maestro", {"Chave": "8195"}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
d = json.loads(raw)
tm = d["TMaestro"]
fluxo = json.loads(tm["Fluxo"])
blocos = fluxo["config"]

redirect_html = (
    "<!DOCTYPE html><html><head><meta charset=\"UTF-8\">"
    "<meta http-equiv=\"refresh\" content=\"0;url=%s\">"
    "<script>window.location.replace(%s);</script>"
    "</head><body>Carregando…</body></html>"
) % (UI_TOKEN_GET, json.dumps(UI_TOKEN_GET))

for b in blocos:
    if b["name"] == "PARSE_Page_Html":
        print("Antigo len:", len(b["jsonata"]))
        b["jsonata"] = redirect_html
        print("Novo len:", len(redirect_html))

fluxo["config"] = blocos
fjson = json.dumps(fluxo, ensure_ascii=False)
json.loads(fjson)
print("Fluxo JSON len:", len(fjson))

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
