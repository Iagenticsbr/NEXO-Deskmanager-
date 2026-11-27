"""Levantamento IAG-42: le Config_RFQ (000008), RFQ_Compras (000003), Templates (000009)
e a estrutura de colunas de cada uma. Grava em _iag42_levantamento.txt (UTF-8).
Nao expoe segredos (mascara senha SMTP).
"""
import json, urllib.parse
from _dm_conn import login, _req, HOST_API

t = login()
def lista(tid, q=""):
    body = "Dados=" + urllib.parse.quote(json.dumps({"Pesquisa": q, "Ativo": "1"})) + "&App=Panel"
    return json.loads(_req(HOST_API + "/TablesMaestro%d/lista" % tid, data=body,
        headers={"Authorization": t, "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
                 "X-Requested-With": "XMLHttpRequest"}, method="POST"))

out = []
def dump(tid, nome, mask_keys=()):
    j = lista(tid)
    rows = j.get("root", [])
    out.append("===== Table %06d (%s) — total=%d =====" % (tid, nome, len(rows)))
    if rows:
        # todas as chaves de campo presentes
        keys = sorted({k for r in rows for k in r.keys()})
        out.append("COLUNAS: %s" % ", ".join(keys))
        for r in rows[:3]:
            r2 = {k: ("<oculto>" if k in mask_keys and r.get(k) else v) for k, v in r.items()}
            out.append("  " + json.dumps(r2, ensure_ascii=False)[:1200])
    out.append("")

dump(8, "Config_RFQ", mask_keys=())
dump(3, "RFQ_Compras")
dump(9, "RFQ_Templates")
dump(4, "Config_EmailSMTP", mask_keys=("Campo28",))
open("_iag42_levantamento.txt", "w", encoding="utf-8").write("\n".join(out))
print("ok - ver _iag42_levantamento.txt")
