# -*- coding: utf-8 -*-
"""R19 (SO LEITURA): categorias usadas no roteamento comprador<->categoria e nas RCs."""
import sys, json, collections
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
from _dm_conn import login
import requests
H = {"Authorization": login(), "Content-Type": "application/json"}
r = requests.post("https://api.desk.ms/TablesMaestro21/lista", headers=H, json={"Pesquisa": "COMP:", "Ativo": "1"}, timeout=120)
ev = [x for x in (r.json() or {}).get("root") or [] if str(x.get("Campo26", "")).startswith("COMP:")]
ev.sort(key=lambda x: (str(x.get("Campo29", "")), int(x.get("Chave") or 0)))
ult = {}
for x in ev:
    ult[x["Campo26"]] = x
cats = collections.Counter()
for k, x in ult.items():
    try:
        d = json.loads(x.get("Campo31") or "{}")
    except Exception:
        d = {}
    for c in d.get("categorias") or []:
        cats[(c.get("nome") or c.get("categoria") or json.dumps(c, ensure_ascii=False)[:60]) if isinstance(c, dict) else c] += 1
print("compradores:", len(ult), "categorias vinculadas:", cats.most_common())
r = requests.post("https://api.desk.ms/TablesMaestro1/lista", headers=H, json={"Pesquisa": "", "Ativo": "1"}, timeout=120)
rc = (r.json() or {}).get("root") or []
print("RCs:", len(rc), "categorias (Campo37):", collections.Counter(str(x.get("Campo37", "")) for x in rc).most_common(12))
print("centro de custo (Campo31):", collections.Counter(str(x.get("Campo31", "")) for x in rc).most_common(8))
print("conta contabil (Campo41):", collections.Counter(str(x.get("Campo41", "")) for x in rc).most_common(6))
print("cod item (Campo36) preenchido:", sum(1 for x in rc if str(x.get("Campo36", "")).strip()))
