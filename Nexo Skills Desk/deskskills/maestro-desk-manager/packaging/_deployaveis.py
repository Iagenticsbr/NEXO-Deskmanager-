import json, urllib.parse, base64
from _dm_conn import login, api_post, HOST_ENV

token = login()
def b64len(chave):
    raw = api_post(token, "/Maestro", {"Chave":str(chave)}, extra={"Origem":"Construtor","App":"Ticket"}, host=HOST_ENV)
    d = json.loads(raw)
    fx = d["TMaestro"]["Fluxo"]
    fj = fx if isinstance(fx,str) else json.dumps(fx, ensure_ascii=False)
    fu = urllib.parse.quote(fj, safe='')
    fb = base64.b64encode(fu.encode()).decode()
    return d["TMaestro"].get("Nome"), len(fj), len(fb)

out=["chave | nome | json | b64 | deployavel(<150k)"]
import io
for ch in [8162,8657,8195,8495,8474,8451,8276,8197,8653,8704,8557,8684]:
    try:
        nome,j,b = b64len(ch)
        line = "%s | %-38s | %7d | %7d | %s" % (ch, nome, j, b, "SIM" if b<150000 else "NAO")
    except Exception as e:
        line = "%s | ERRO %s" % (ch, str(e)[:80])
    out.append(line)
    open("_deployaveis2.txt","w",encoding="utf-8").write("\n".join(out))
print("done")
