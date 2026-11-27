import json, requests
from _dm_conn import login, HOST_API

t = login()
H = {"Authorization": t, "Content-Type": "application/json"}

with open("_bugn_teste_final_resultado.json", encoding="utf-8") as f:
    st = json.load(f)

def excluir(tid, chave):
    if not chave: return
    r = requests.delete(HOST_API + "/TablesMaestro%d" % tid, headers=H, json={"Chave": str(chave)}, timeout=20)
    print("DELETE tid=%d chave=%s -> %s" % (tid, chave, r.text[:100]))

for chave in st["chaves_rc"]:
    excluir(1, chave)

for tid, campo_prefix in [(26, "Campo27"), (25, "Campo26"), (11, "Campo27")]:
    r = requests.post(HOST_API + "/TablesMaestro%d/lista" % tid, headers=H, json={"Pesquisa": st["bc"], "Ativo": "1"}, timeout=20)
    for row in (r.json() or {}).get("root", []):
        if st["bc"] in str(row.get(campo_prefix, "")):
            excluir(tid, row["Chave"])

excluir(7, st.get("chave_proposta"))
excluir(6, st.get("chave_convite"))

r3 = requests.post(HOST_API + "/TablesMaestro10/lista", headers=H, json={"Pesquisa": st["bc"], "Ativo": "1"}, timeout=20)
for row in (r3.json() or {}).get("root", []):
    if st["bc"] in str(row.get("Campo26", "")):
        excluir(10, row["Chave"])

print("\nLimpeza concluida.")
