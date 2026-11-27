import json, requests, sys
from _dm_conn import login, HOST_API

t = login()
H = {"Authorization": t, "Content-Type": "application/json"}
r = requests.post(HOST_API + "/TablesMaestro1/lista", headers=H, json={"Pesquisa": "", "Ativo": "1"}, timeout=20)
rows = (r.json() or {}).get("root", [])
rows_pac = [x for x in rows if x.get("Campo52") == "PAC-4B92BC3119774040"]

r2 = requests.post(HOST_API + "/TablesMaestro26/lista", headers=H, json={"Pesquisa": "", "Ativo": "1"}, timeout=20)
rows26 = (r2.json() or {}).get("root", [])

out = []
out.append("n itens pacote: %d" % len(rows_pac))
out.append("n RFQs total: %d" % len(rows26))
for x in rows_pac:
    rc = str(x.get("Campo26") or "")
    rfq_esperada = rc.replace("RC-", "RFQ-", 1) if rc.startswith("RC-") else "RFQ-" + rc
    achadas = [y for y in rows26 if y.get("Campo27") == rfq_esperada]
    out.append("Chave=%s RC=%s Item=%s Status=%s -> RFQ esperada=%s existe=%s" % (
        x.get("Chave"), rc, x.get("Campo27"), x.get("Campo33"), rfq_esperada, bool(achadas)))

texto = "\n".join(out)
with open("_bugn_pacote_real_resultado.txt", "w", encoding="utf-8") as f:
    f.write(texto)
sys.stdout.write(texto + "\n")
sys.stdout.flush()
