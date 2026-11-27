import json, urllib.parse, base64
from _dm_conn import login, api_post, HOST_ENV
from _lzss import compress, decode_template

token = login()
raw = api_post(token, "/Maestro", {"Chave": "8238"}, extra={"Origem":"Construtor","App":"Ticket"}, host=HOST_ENV)
d = json.loads(raw)
fluxo_str_live = d["TMaestro"]["Fluxo"]
fluxo = json.loads(fluxo_str_live)

# tamanho do body se reenviarmos o fluxo LIVE sem mudanca
def body_size(fluxo_obj):
    fj = json.dumps(fluxo_obj, ensure_ascii=False)
    fu = urllib.parse.quote(fj, safe='')
    fb = base64.b64encode(fu.encode()).decode()
    dados = {"TMaestro":{"Chave":"8238","Fluxo":fb,"Panel":"FluxoMConstrutor"}}
    body = "Dados=" + urllib.parse.quote(json.dumps(dados), safe='') + "&Menu=FluxoMConstrutor&App=Ticket"
    return len(body.encode()), len(fb)

# original live
b_live, fb_live = body_size(fluxo)

# com template novo
novo_html = open("_form_template.html", encoding="utf-8").read()
novo_b64 = compress(novo_html)
for c in fluxo["constants"]:
    if c["key"]=="CST_FORM_TEMPLATE_LZSS":
        old_b64 = c["value"]; c["value"]=novo_b64
b_new, fb_new = body_size(fluxo)

open("_size.txt","w",encoding="utf-8").write(
 "LIVE_body=%d fb=%d\nNEW_body=%d fb=%d\nold_tpl_b64=%d new_tpl_b64=%d\n" % (b_live, fb_live, b_new, fb_new, len(old_b64), len(novo_b64)))
print("done")
