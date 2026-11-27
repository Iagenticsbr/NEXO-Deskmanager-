import requests
from _dm_conn import login, HOST_API

t = login()
H = {"Authorization": t, "Content-Type": "application/json"}

def excluir(tid, chave):
    r = requests.delete(HOST_API + "/TablesMaestro%d" % tid, headers=H, json={"Chave": str(chave)}, timeout=20)
    print("DELETE tid=%d chave=%s -> %s" % (tid, chave, r.text[:100]))

for chave in [994, 993]:
    excluir(1, chave)
excluir(6, 1000)
excluir(7, 1002)
for chave in [1003, 1001]:
    excluir(10, chave)
for chave in [998, 996]:
    excluir(25, chave)
for chave in [997, 995]:
    excluir(26, chave)

print("\nLimpeza dos residuos concluida.")
