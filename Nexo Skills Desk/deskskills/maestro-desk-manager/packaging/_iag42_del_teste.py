import json, urllib.parse, urllib.request, ssl
from _dm_conn import login, HOST_API

t = login()
CTX = ssl.create_default_context()

# tentar variacoes de DELETE de definicao de tabela
def try_delete(body, label):
    r = urllib.request.Request(HOST_API + "/TablesCMaestro", data=body.encode(),
        headers={"Authorization": t, "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"}, method="DELETE")
    try:
        with urllib.request.urlopen(r, context=CTX, timeout=30) as resp:
            print("%s -> %s" % (label, resp.read().decode()[:100]))
    except Exception as e:
        print("%s -> ERRO %s" % (label, str(e)[:100]))

try_delete("Dados=" + urllib.parse.quote(json.dumps({"Chave": "000024"})) + "&Menu=TablesCMaestro&App=Panel", "v1 Chave simples")
try_delete("Chave=000024&Menu=TablesCMaestro&App=Panel", "v2 Chave form")
