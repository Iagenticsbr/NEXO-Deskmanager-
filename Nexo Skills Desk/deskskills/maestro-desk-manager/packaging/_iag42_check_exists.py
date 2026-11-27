import json, urllib.parse
from _dm_conn import login, _req, HOST_ENV, HOST_API

t = login()

# 1) listar todas as TablesCMaestro (definicoes de tabela) para ver se 000003 aparece
def lista_tables():
    body = "Dados=" + urllib.parse.quote(json.dumps({"Pesquisa": "", "Ativo": "1", "Ordem": []})) + "&App=Panel&Mobile=false"
    return _req(HOST_ENV + "/TablesCMaestro/lista", data=body,
        headers={"Authorization": t, "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
                 "X-Requested-With": "XMLHttpRequest"}, method="POST")

raw = lista_tables()
try:
    j = json.loads(raw)
    rows = j.get("root", [])
    print("TOTAL TABLES:", len(rows))
    for r in rows:
        print("  ", r.get("Chave"), "|", r.get("Titulo"))
except Exception as e:
    print("erro lista:", str(e)[:150], "| raw:", raw[:200])

# 2) schema da 000003
def schema(ch):
    body = "Chave=%s&OrigemID=&App=Panel" % str(ch).zfill(6)
    return _req(HOST_API + "/TablesCMaestro", data=body,
        headers={"Authorization": t, "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"}, method="POST")

print("\n--- schema 000003 ---")
s = schema(3)
print(s[:300])
