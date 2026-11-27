import json, urllib.parse, base64
from _dm_conn import login, api_post, HOST_ENV

token = login()
raw = api_post(token, "/Maestro", {"Chave": "8238"}, extra={"Origem":"Construtor","App":"Ticket"}, host=HOST_ENV)
d = json.loads(raw)
fluxo = json.loads(d["TMaestro"]["Fluxo"])
rows=[]
for b in fluxo.get("config",[]):
    js = b.get("jsonata") or ""
    extra = json.dumps({k:v for k,v in b.items() if k not in ("name","jsonata")}, ensure_ascii=False)
    rows.append(("BLOCO", b.get("name"), len(js), len(extra)))
for c in fluxo.get("constants",[]):
    rows.append(("CONST", c.get("key"), len(str(c.get("value",""))), 0))
rows.sort(key=lambda r: -(r[2]+r[3]))
out=["tipo | nome | tam_code | tam_extra"]
for r in rows[:25]:
    out.append("%-6s | %-32s | %7d | %7d" % r)
total=sum(r[2]+r[3] for r in rows)
out.append("TOTAL_CONTEUDO %d" % total)
open("_composicao.txt","w",encoding="utf-8").write("\n".join(out))
print("done")
