import sys, json, io
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
import urllib.request, urllib.error, ssl
from _dm_conn import login
t = login()
H = {"Authorization": t, "Content-Type": "application/json"}
ctx = ssl.create_default_context()


def call(url, body, method="POST"):
    r = urllib.request.Request(url, data=json.dumps(body).encode(), headers=H, method=method)
    with urllib.request.urlopen(r, context=ctx, timeout=90) as x:
        return x.read().decode("utf-8", "replace")


o = io.open('probe_cli_out.txt', 'w', encoding='utf-8')
b = call("https://api.desk.ms/Clientes/lista", {"Pesquisa": "", "Ativo": "1", "Colunas": {"Chave": "on", "Fornecedor": "on", "Fantasia": "on", "RazaoSocial": "on", "Email": "on", "Cnpj": "on", "Observacoes": "on"}})
j = json.loads(b)
o.write("total %s\n" % len(j.get("root", [])))
for c in j.get("root", [])[:6]:
    o.write(json.dumps(c, ensure_ascii=False) + "\n")
o.close()
