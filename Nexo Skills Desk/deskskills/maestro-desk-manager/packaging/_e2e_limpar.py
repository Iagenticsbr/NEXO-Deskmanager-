"""Limpa os dados de teste E2E pos-migracao (RC, RFQ, fornecedor, proposta, OC).
"""
import json, requests
from _dm_conn import login, HOST_API

t = login()
H = {"Authorization": t, "Content-Type": "application/json"}

with open("_e2e_posmigracao_resultado.json", encoding="utf-8") as f:
    st = json.load(f)

def excluir(tid, chave):
    r = requests.delete(HOST_API + "/TablesMaestro%d" % tid, headers=H, json={"Chave": str(chave)}, timeout=20)
    print("DELETE tid=%d chave=%s -> %s" % (tid, chave, r.text[:100]))

# RC (tabela 1)
excluir(1, st["chave_rc"])

# RFQ (tabela 26 -- nova)
r = requests.post(HOST_API + "/TablesMaestro26/lista", headers=H, json={"Pesquisa": st["rfq_code"], "Ativo": "1"}, timeout=20)
for row in (r.json() or {}).get("root", []):
    if row.get("Campo27") == st["rfq_code"]:
        excluir(26, row["Chave"])

# Fornecedor (tabela 6)
r = requests.post(HOST_API + "/TablesMaestro6/lista", headers=H, json={"Pesquisa": st["rfq_code"], "Ativo": "1"}, timeout=20)
for row in (r.json() or {}).get("root", []):
    if row.get("Campo26") == st["rfq_code"]:
        excluir(6, row["Chave"])

# Proposta (tabela 7)
r = requests.post(HOST_API + "/TablesMaestro7/lista", headers=H, json={"Pesquisa": st["rfq_code"], "Ativo": "1"}, timeout=20)
for row in (r.json() or {}).get("root", []):
    if row.get("Campo26") == st["rfq_code"]:
        excluir(7, row["Chave"])

# OC (tabela 11)
r = requests.post(HOST_API + "/TablesMaestro11/lista", headers=H, json={"Pesquisa": st["rfq_code"], "Ativo": "1"}, timeout=20)
for row in (r.json() or {}).get("root", []):
    if row.get("Campo27") == st["rfq_code"]:
        excluir(11, row["Chave"])

# FUP/Timeline (tabela 10)
r = requests.post(HOST_API + "/TablesMaestro10/lista", headers=H, json={"Pesquisa": st["rfq_code"], "Ativo": "1"}, timeout=20)
for row in (r.json() or {}).get("root", []):
    if row.get("Campo26") == st["rfq_code"]:
        excluir(10, row["Chave"])

# ConfigSnapshot (tabela 25, criada na fase anterior IAG-42)
r = requests.post(HOST_API + "/TablesMaestro25/lista", headers=H, json={"Pesquisa": st["rfq_code"], "Ativo": "1"}, timeout=20)
for row in (r.json() or {}).get("root", []):
    if row.get("Campo26") == st["rfq_code"]:
        excluir(25, row["Chave"])

print("\nLimpeza concluida.")
