# -*- coding: utf-8 -*-
"""SO LEITURA no cvhhmg: embeds do Nexo e situacao de cada pessoa da planilha."""
import sys, json, requests, openpyxl, unicodedata
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\_revisao")
from r23_env import Amb
OUT = r"C:\Users\Bueno\Documents\deskskills\_revisao\r41_cvhhmg"
XLSX = r"C:\Users\Bueno\OpenBot\Shared\Transfers\edd9aea0-b23e-4917-bfd6-b833a1e1393f\SOLICITANTES.xlsx"
A = Amb("cvhhmg"); A.login()
def api(path, body):
    r = requests.post("https://api.desk.ms" + path, headers={"Authorization": A.tok, "Content-Type": "application/json"}, json=body, timeout=60)
    try: return r.json()
    except Exception: return {"_raw": r.text[:300]}

# embeds
em = A.post("/EmbedMaestro/lista", {"Pesquisa": "", "Ativo": "1", "Ordem": []}, App="Panel", Mobile="false")
embeds = []
for e in em.get("root") or []:
    d = A.um("/EmbedMaestro", e.get("Chave")).get("TEmbedMaestro") or {}
    embeds.append(d)
    print("EMBED", e.get("Chave"), json.dumps({k: v for k, v in d.items() if k not in ("Html", "Codigo")}, ensure_ascii=False)[:900])

# planilha
wb = openpyxl.load_workbook(XLSX, data_only=True); ws = wb.worksheets[0]
pessoas = [dict(depto=r[0], nome=" ".join(str(r[1]).split()), email=str(r[2]).strip().lower()) for r in ws.iter_rows(values_only=True) if r[2]]
res = []
for p in pessoas:
    u = api("/Usuarios/lista", {"Pesquisa": p["email"], "Ativo": "", "Colunas": {"Chave": "on", "Email": "on", "Nome": "on", "Cliente": "on", "Ativo": "on"}, "Ordem": []})
    hits = [x for x in (u.get("root") or []) if str(x.get("Email", "")).strip().lower() == p["email"]]
    p["achados"] = hits
    res.append(p)
    print(p["email"], "->", [(h.get("Chave"), h.get("Nome"), h.get("Ativo"), h.get("Cliente")) for h in hits])
json.dump({"embeds": embeds, "pessoas": res}, open(OUT + r"\sonda2.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
print("existem:", sum(1 for p in res if p["achados"]), "faltam:", [p["email"] for p in res if not p["achados"]])
