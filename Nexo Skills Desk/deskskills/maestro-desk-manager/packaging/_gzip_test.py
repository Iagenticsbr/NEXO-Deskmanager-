import json, urllib.parse, base64, gzip, ssl, urllib.request
from _dm_conn import login, api_post, HOST_ENV, _OPERADOR  # noqa

token = login()
raw = api_post(token, "/Maestro", {"Chave":"8238"}, extra={"Origem":"Construtor","App":"Ticket"}, host=HOST_ENV)
d = json.loads(raw)
fluxo = json.loads(d["TMaestro"]["Fluxo"])

fj = json.dumps(fluxo, ensure_ascii=False)
fu = urllib.parse.quote(fj, safe='')
fb = base64.b64encode(fu.encode()).decode()
dados = {"TMaestro":{"Chave":"8238","Fluxo":fb,"Panel":"FluxoMConstrutor"}}
body = "Dados=" + urllib.parse.quote(json.dumps(dados), safe='') + "&Menu=FluxoMConstrutor&App=Ticket"
body_bytes = body.encode()
gz = gzip.compress(body_bytes)

ctx = ssl.create_default_context()
def try_send(label, data, headers):
    req = urllib.request.Request(HOST_ENV + "/Maestro", data=data, headers=headers, method="PUT")
    try:
        with urllib.request.urlopen(req, context=ctx, timeout=90) as r:
            return "%s OK %d %s" % (label, r.status, r.read().decode('utf-8','replace')[:150])
    except urllib.error.HTTPError as e:
        return "%s HTTP %d %s" % (label, e.code, (e.read().decode('utf-8','replace')[:150] if e.fp else ""))
    except Exception as e:
        return "%s ERR %s" % (label, e)

H = {"Authorization": token, "Content-Type":"application/x-www-form-urlencoded; charset=UTF-8", "X-Requested-With":"XMLHttpRequest"}
res=[]
res.append("body=%d gz=%d" % (len(body_bytes), len(gz)))
res.append(try_send("GZIP", gz, {**H, "Content-Encoding":"gzip"}))
open("_gzip_test.txt","w",encoding="utf-8").write("\n".join(res))
print("done")
