import json, urllib.parse, base64, sys
from _dm_conn import login, api_post, HOST_ENV
ch = sys.argv[1]
t = login()
raw = api_post(t, "/Maestro", {"Chave": ch}, extra={"Origem":"Construtor","App":"Ticket"}, host=HOST_ENV)
d = json.loads(raw)
fx = d["TMaestro"]["Fluxo"]
fj = fx if isinstance(fx,str) else json.dumps(fx, ensure_ascii=False)
b = len(base64.b64encode(urllib.parse.quote(fj, safe='').encode()).decode())
nome = d["TMaestro"].get("Nome","")
with open("_deploy_sizes.txt","a",encoding="utf-8") as f:
    f.write("%s | %-38s | json=%6d | b64=%6d | %s\n" % (ch, nome, len(fj), b, "SIM" if b<150000 else "NAO"))
print(ch, "done")
