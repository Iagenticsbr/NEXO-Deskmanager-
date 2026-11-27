import sys, json
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
import urllib.request, urllib.error, ssl
from _dm_conn import login
t = login()
H = {"Authorization": t, "Content-Type": "application/json"}
ctx = ssl.create_default_context()


def call(method, url, body):
    r = urllib.request.Request(url, data=json.dumps(body).encode(), headers=H, method=method)
    try:
        with urllib.request.urlopen(r, context=ctx, timeout=60) as x:
            return x.status, x.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")[:300]


st, b = call("POST", "https://api.desk.ms/TablesMaestro28", {"Chave": 1365})
print("GET 28/1365", st, b[:500])
row = json.loads(b).get("TTableMaestro") if st == 200 else None
if row:
    st, b = call("PUT", "https://api.desk.ms/TablesMaestro28", {"TTableMaestro": row})
    print("PUT 28/1365 (mesmo valor)", st, b[:200])
st, b = call("POST", "https://api.desk.ms/TablesMaestro28/lista", {"Pesquisa": "", "Ativo": "1"})
print("LISTA 28", st, b[:200])
st, b = call("POST", "https://api.desk.ms/TablesMaestro5", {"Chave": 70})
print("GET 5/70", st, b[:1500])
st, b = call("POST", "https://api.desk.ms/TablesMaestro21/lista", {"Pesquisa": "CFG:", "Ativo": "1"})
print("LISTA 21 CFG:", st, b[:300])
