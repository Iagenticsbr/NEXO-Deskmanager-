import json, requests
from _dm_conn import login, HOST_API
from collections import Counter

t = login()
H = {"Authorization": t, "Content-Type": "application/json"}
r = requests.post(HOST_API + "/TablesMaestro1/lista", headers=H, json={"Pesquisa": "", "Ativo": "1"}, timeout=20)
rows = (r.json() or {}).get("root", [])
print("Total RCs:", len(rows))
com_pacote = [x for x in rows if str(x.get("Campo52") or "").strip()]
print("RCs com Campo52 preenchido:", len(com_pacote))
sem_pacote = [x for x in rows if not str(x.get("Campo52") or "").strip()]
print("RCs SEM Campo52:", len(sem_pacote))

c = Counter(x.get("Campo52") for x in rows if x.get("Campo52"))
multi_item = {k: v for k, v in c.items() if v > 1}
print("Pacotes com mais de 1 item:", len(multi_item), multi_item)

for x in rows[:5]:
    print(" Chave=%s Campo26(rc)=%s Campo52(pac)=%s Campo27(item)=%s" % (x.get("Chave"), x.get("Campo26"), x.get("Campo52"), x.get("Campo27")))
