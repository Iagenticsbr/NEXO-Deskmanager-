"""Limpa os dados de teste criados nesta sessao (IAG-180 fase 2 parte B):
RC, RFQ, fornecedor, proposta, OC, Timeline -- usando _e2e_hoje_resultado.json.
"""
import json, requests
from _dm_conn import login, HOST_API

t = login()
H = {"Authorization": t, "Content-Type": "application/json"}

with open("_e2e_hoje_resultado.json", encoding="utf-8") as f:
    st = json.load(f)

def excluir(tid, chave):
    r = requests.delete(HOST_API + "/TablesMaestro%d" % tid, headers=H, json={"Chave": str(chave)}, timeout=20)
    print("DELETE tid=%d chave=%s -> %s" % (tid, chave, r.text[:100]))

excluir(1, st["chave_rc"])

r = requests.post(HOST_API + "/TablesMaestro26/lista", headers=H, json={"Pesquisa": st["rfq_code"], "Ativo": "1"}, timeout=20)
for row in (r.json() or {}).get("root", []):
    if row.get("Campo27") == st["rfq_code"]:
        excluir(26, row["Chave"])

r = requests.post(HOST_API + "/TablesMaestro6/lista", headers=H, json={"Pesquisa": st["rfq_code"], "Ativo": "1"}, timeout=20)
for row in (r.json() or {}).get("root", []):
    if row.get("Campo26") == st["rfq_code"]:
        excluir(6, row["Chave"])

r = requests.post(HOST_API + "/TablesMaestro7/lista", headers=H, json={"Pesquisa": st["rfq_code"], "Ativo": "1"}, timeout=20)
for row in (r.json() or {}).get("root", []):
    if row.get("Campo26") == st["rfq_code"]:
        excluir(7, row["Chave"])

r = requests.post(HOST_API + "/TablesMaestro11/lista", headers=H, json={"Pesquisa": st["rfq_code"], "Ativo": "1"}, timeout=20)
for row in (r.json() or {}).get("root", []):
    if row.get("Campo27") == st["rfq_code"]:
        excluir(11, row["Chave"])

r = requests.post(HOST_API + "/TablesMaestro10/lista", headers=H, json={"Pesquisa": st["rfq_code"], "Ativo": "1"}, timeout=20)
for row in (r.json() or {}).get("root", []):
    if row.get("Campo26") == st["rfq_code"]:
        excluir(10, row["Chave"])

r = requests.post(HOST_API + "/TablesMaestro25/lista", headers=H, json={"Pesquisa": st["rfq_code"], "Ativo": "1"}, timeout=20)
for row in (r.json() or {}).get("root", []):
    if row.get("Campo26") == st["rfq_code"]:
        excluir(25, row["Chave"])

print("\nLimpeza concluida.")
