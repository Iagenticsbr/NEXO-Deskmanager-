import sys, json, urllib.request, ssl, re, base64
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
from _dm_conn import login, api_post, HOST_ENV
t = login()
d = json.loads(api_post(t, "/Maestro", {"Chave": "8238"}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV))
URL = d["TMaestro"]["Token"]
ctx = ssl.create_default_context()
op = sys.argv[1] if len(sys.argv) > 1 else "4"
r = urllib.request.Request(URL, data=json.dumps({"operador_cod": op}).encode(), headers={"Content-Type": "application/json"}, method="POST")
try:
    body = urllib.request.urlopen(r, context=ctx, timeout=120).read().decode("utf-8", "replace")
except Exception as e:
    body = "ERRO " + str(e)
print(len(body), body[:300].replace("\n", " | "))
open("live_shell_op%s.html" % op, "w", encoding="utf-8").write(body)
m = re.search(r'data-nx="([^"]*)"', body)
if m and m.group(1):
    nx = json.loads(base64.b64decode(m.group(1)).decode())
    print("NX:", nx["nome"], nx["perfis"], sorted(nx["frames"]), nx["ok"], nx.get("erro"))
else:
    print("sem data-nx no retorno")
