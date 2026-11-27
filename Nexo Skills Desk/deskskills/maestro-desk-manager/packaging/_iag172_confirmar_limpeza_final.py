import json, requests
from _dm_conn import login, HOST_API

t = login()
H = {"Authorization": t, "Content-Type": "application/json"}

termos = ["TESTE-IAG172", "TESTE IAG-172", "Template Teste IAG-172", "Template E2E Servico Hora"]
for tid in [1, 6, 7, 10, 25, 26, 27]:
    total = 0
    for termo in termos:
        r = requests.post(HOST_API + "/TablesMaestro%d/lista" % tid, headers=H, json={"Pesquisa": termo, "Ativo": "1"}, timeout=20)
        rows = (r.json() or {}).get("root", [])
        total += len(rows)
    print("tabela %d: %d linhas com termos de teste IAG-172" % (tid, total))
