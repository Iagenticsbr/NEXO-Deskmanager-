"""Verifica e limpa residuos dos testes A1 em Tables 1, 20, 21."""
import sys, json
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
import urllib.request, ssl
from _dm_conn import login
TOKEN = login()
TH = {"Authorization": TOKEN, "Content-Type": "application/json"}
ctx = ssl.create_default_context()


def lista(n, q=""):
    r = urllib.request.Request("https://api.desk.ms/TablesMaestro%d/lista" % n, data=json.dumps({"Pesquisa": q, "Ativo": "1"}).encode(), headers=TH, method="POST")
    return json.loads(urllib.request.urlopen(r, context=ctx, timeout=60).read().decode()).get("root") or []


def dele(n, chave):
    r = urllib.request.Request("https://api.desk.ms/TablesMaestro%d" % n, data=json.dumps({"Chave": chave}).encode(), headers=TH, method="DELETE")
    urllib.request.urlopen(r, context=ctx, timeout=60).read()


MARKERS = ["[TESTE REG]", "REG40", "REGIAG40", "ADM-REG", "Rascunho regressao", "teste.reg.iag40", "regressao.iag40"]
total = 0
for n in (1, 20, 21):
    rows = lista(n, "")
    hit = []
    for x in rows:
        blob = json.dumps(x, ensure_ascii=False)
        if any(m in blob for m in MARKERS):
            hit.append(x)
    print("Table %d: %d residuo(s)" % (n, len(hit)))
    for x in hit:
        try:
            dele(n, str(x.get("Chave")))
            total += 1
            print("  removido Chave=%s" % x.get("Chave"))
        except Exception as e:
            print("  falha remover %s: %s" % (x.get("Chave"), e))
print("TOTAL removido:", total)
