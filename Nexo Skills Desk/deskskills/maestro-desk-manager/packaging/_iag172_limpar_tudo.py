import json, requests
from _dm_conn import login, HOST_API

t = login()
H = {"Authorization": t, "Content-Type": "application/json"}

def excluir(tid, chave):
    if not chave:
        return
    r = requests.delete(HOST_API + "/TablesMaestro%d" % tid, headers=H, json={"Chave": str(chave)}, timeout=20)
    print("DELETE tid=%d chave=%s -> %s" % (tid, chave, r.text[:100]))

def limpar_rfq(rfq_code, chave_rc):
    excluir(1, chave_rc)
    for tid, campo_match in [(26, "Campo27"), (6, "Campo26"), (7, "Campo26"), (10, "Campo26"), (25, "Campo26")]:
        r = requests.post(HOST_API + "/TablesMaestro%d/lista" % tid, headers=H, json={"Pesquisa": rfq_code, "Ativo": "1"}, timeout=20)
        for row in (r.json() or {}).get("root", []):
            if row.get(campo_match) == rfq_code:
                excluir(tid, row["Chave"])

print("== Limpando teste E2E (task 5) ==")
with open("_iag172_e2e_resultado.json", encoding="utf-8") as f:
    e2e = json.load(f)
limpar_rfq(e2e["rfqA"], e2e["chave_rcA"])
limpar_rfq(e2e["rfqB"], e2e["chave_rcB"])
excluir(27, e2e.get("chave_template"))

print("\n== Limpando teste de backend (task 3, pendente) ==")
with open("_iag172_teste_resultado.json", encoding="utf-8") as f:
    bk = json.load(f)
limpar_rfq(bk["rfq_code"], bk["chave_rc"])
excluir(27, bk.get("chave_template"))

print("\nLimpeza concluida.")
