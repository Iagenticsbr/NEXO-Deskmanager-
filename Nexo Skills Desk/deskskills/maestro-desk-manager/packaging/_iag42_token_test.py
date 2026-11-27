import json, urllib.parse
from _dm_conn import login, _req, HOST_API, HOST_ENV, api_post

t = login()

# 1) ler um Maestro
try:
    r = api_post(t, "/Maestro", {"Chave": "8451"}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
    print("Ler Maestro 8451:", "OK" if "TMaestro" in r else r[:100])
except Exception as e:
    print("Ler Maestro erro:", str(e)[:100])

def lista(host, tid):
    body = "Dados=" + urllib.parse.quote(json.dumps({"Pesquisa": "", "Ativo": "1"})) + "&App=Panel"
    try:
        return _req(host + "/TablesMaestro%d/lista" % tid, data=body,
            headers={"Authorization": t, "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
                     "X-Requested-With": "XMLHttpRequest"}, method="POST")[:100]
    except Exception as e:
        return "ERR " + str(e)[:80]

print("Table3 via ENV:", lista(HOST_ENV, 3))
print("Table3 via API:", lista(HOST_API, 3))
print("Table8 via ENV:", lista(HOST_ENV, 8))
print("Table8 via API:", lista(HOST_API, 8))
