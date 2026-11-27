import json, urllib.parse, base64, re
from _dm_conn import login, api_post, HOST_ENV

token = login()
raw = api_post(token, "/Maestro", {"Chave":"8238"}, extra={"Origem":"Construtor","App":"Ticket"}, host=HOST_ENV)
d = json.loads(raw)
fluxo = json.loads(d["TMaestro"]["Fluxo"])

def enc_len(fluxo_obj):
    fj = json.dumps(fluxo_obj, ensure_ascii=False)
    fu = urllib.parse.quote(fj, safe='')
    fb = base64.b64encode(fu.encode()).decode()
    return len(fj), len(fb)

print(">", enc_len(fluxo))
# Python nao pode ter indentacao removida sem quebrar. Mas linhas em branco e
# espacos a direita sim. Vamos so medir removendo linhas vazias e trailing ws
# nos blocos PARSE (jsonata) que sao Python/JS.
import copy
f2 = copy.deepcopy(fluxo)
for b in f2["config"]:
    js = b.get("jsonata")
    if isinstance(js, str) and js:
        # remove trailing whitespace por linha e linhas totalmente vazias
        lines = [ln.rstrip() for ln in js.split("\n")]
        lines = [ln for ln in lines if ln.strip() != ""]
        b["jsonata"] = "\n".join(lines)
open("_min_probe.txt","w",encoding="utf-8").write(
    "ORIG json=%d b64=%d\nMIN  json=%d b64=%d\nTETO_B64~=150000\n" % (enc_len(fluxo)+enc_len(f2)))
print("done")
