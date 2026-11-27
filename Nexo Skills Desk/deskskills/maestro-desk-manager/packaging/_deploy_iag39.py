import json, urllib.parse, base64, sys, datetime, os
from _dm_conn import login, api_post, raw_post, HOST_ENV
from _lzss import compress, decode_template

CHAVE = "8238"
token = login()

# 1) reler o fluxo AO VIVO (fonte da verdade)
raw = api_post(token, "/Maestro", {"Chave": CHAVE},
               extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
d = json.loads(raw)
fluxo_str = d["TMaestro"]["Fluxo"]
plus_antes = fluxo_str.count("+")
fluxo = json.loads(fluxo_str)

# backup live pre-deploy
ts = datetime.datetime.now().strftime("%Y%m%dT%H%M%S")
bkdir = os.path.join("backups", "IAG-39-PRE-%s" % ts); os.makedirs(bkdir, exist_ok=True)
json.dump(d, open(os.path.join(bkdir, "maestro-8238.json"),"w",encoding="utf-8"), ensure_ascii=False, indent=2)

# 2) montar novo template comprimido a partir do arquivo editado
novo_html = open("_form_template.html", encoding="utf-8").read()
novo_b64 = compress(novo_html)
assert decode_template(novo_b64) == novo_html, "round-trip do novo template falhou"

# 3) substituir a constante no fluxo (constantes vivem em fluxo['constants'])
alterou = 0
for c in fluxo.get("constants", []):
    if c.get("key") == "CST_FORM_TEMPLATE_LZSS":
        c["value"] = novo_b64; alterou += 1
assert alterou == 1, "constante CST_FORM_TEMPLATE_LZSS nao encontrada (achei %d)" % alterou

# 4) reencode Fluxo: Base64(urlencode(json)), preservando '+'
fluxo_json = json.dumps(fluxo, ensure_ascii=False)
fluxo_urlenc = urllib.parse.quote(fluxo_json, safe='')
assert '+' not in fluxo_urlenc, "urlencode deixou '+' cru"
plus_depois = fluxo_urlenc.count("%2B")
fluxo_b64 = base64.b64encode(fluxo_urlenc.encode("utf-8")).decode("utf-8")

# 5) enviar via FluxoMConstrutor
dados = {"TMaestro": {"Chave": CHAVE, "Fluxo": fluxo_b64, "Panel": "FluxoMConstrutor"}}
body = "Dados=" + urllib.parse.quote(json.dumps(dados), safe='') + "&Menu=FluxoMConstrutor&App=Ticket"
resp = raw_post(token, "/Maestro", body, host=HOST_ENV)

open("_deploy_iag39.txt","w",encoding="utf-8").write(
    "PLUS_ANTES %d\nPLUS_DEPOIS(%%2B) %d\nB64_LEN %d\nRESP %s\n" % (plus_antes, plus_depois, len(fluxo_b64), resp[:300]))
print("PLUS_ANTES", plus_antes, "PLUS_DEPOIS", plus_depois)
print("RESP", resp[:200])
