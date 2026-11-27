import sys, json, urllib.request, ssl
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
from _dm_conn import login, api_post, HOST_ENV
t = login()
d = json.loads(api_post(t, "/Maestro", {"Chave": "8784"}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV))
URL = d["TMaestro"]["Token"]
json.dump({"url8784": URL}, open("tok8784.json", "w"))
ctx = ssl.create_default_context()
def call(p):
    r = urllib.request.Request(URL, data=json.dumps(p).encode(), headers={"Content-Type": "application/json"}, method="POST")
    return json.loads(urllib.request.urlopen(r, context=ctx, timeout=90).read().decode("utf-8", "replace"))
if "--seed" in sys.argv:
    print(call({"acao": "SalvarPerfil", "email": "ronaldo.bueno@iagentics.com.br", "nome": "Ronaldo Bueno", "chave_operador": "4", "perfis": ["master", "comprador", "gestor"], "por": "seed-revisao"}))
print(call({"acao": "ListarPerfis"}))
