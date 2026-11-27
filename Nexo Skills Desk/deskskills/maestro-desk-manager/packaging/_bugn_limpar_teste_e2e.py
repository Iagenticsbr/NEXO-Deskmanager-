import json, requests
from _dm_conn import login, HOST_API

t = login()
H = {"Authorization": t, "Content-Type": "application/json"}

with open("_bugn_teste_e2e_resultado.json", encoding="utf-8") as f:
    st = json.load(f)

def excluir(tid, chave):
    r = requests.delete(HOST_API + "/TablesMaestro%d" % tid, headers=H, json={"Chave": str(chave)}, timeout=20)
    print("DELETE tid=%d chave=%s -> %s" % (tid, chave, r.text[:100]))

for chave in st["chaves_rc"]:
    excluir(1, chave)

r = requests.post(HOST_API + "/TablesMaestro26/lista", headers=H, json={"Pesquisa": st["bc"], "Ativo": "1"}, timeout=20)
for row in (r.json() or {}).get("root", []):
    if st["bc"] in str(row.get("Campo27", "")):
        excluir(26, row["Chave"])

print("\nLimpeza concluida.")
