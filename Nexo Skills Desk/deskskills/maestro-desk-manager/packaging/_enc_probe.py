import json, urllib.parse, base64, ssl, urllib.request
from _dm_conn import login, api_post, HOST_ENV

token = login()
raw = api_post(token, "/Maestro", {"Chave":"8238"}, extra={"Origem":"Construtor","App":"Ticket"}, host=HOST_ENV)
d = json.loads(raw)
fluxo = json.loads(d["TMaestro"]["Fluxo"])
fj = json.dumps(fluxo, ensure_ascii=False)
fu = urllib.parse.quote(fj, safe='')
fb = base64.b64encode(fu.encode()).decode()

# medir cada estagio
print_lines=[]
print_lines.append("fj(json)=%d" % len(fj))
print_lines.append("fu(urlenc json)=%d" % len(fu))
print_lines.append("fb(b64 of fu)=%d" % len(fb))
# outer: Dados = urlencode(json({TMaestro:{Fluxo:fb}}))
dados = {"TMaestro":{"Chave":"8238","Fluxo":fb,"Panel":"FluxoMConstrutor"}}
dj = json.dumps(dados)
outer = urllib.parse.quote(dj, safe='')
print_lines.append("outer_quote(dados)=%d" % len(outer))
# quanto do outer eh so o Fluxo? o fb tem +,/,= que viram %2B %2F %3D
print_lines.append("fb_quoted=%d" % len(urllib.parse.quote(fb, safe='')))

# ALTERNATIVA: quote com safe deixando alfanumerico b64 intacto (só encode +/=)
outer_safe = urllib.parse.quote(dj, safe='')  # ja padrao
open("_enc_probe.txt","w",encoding="utf-8").write("\n".join(print_lines))
print("done")
