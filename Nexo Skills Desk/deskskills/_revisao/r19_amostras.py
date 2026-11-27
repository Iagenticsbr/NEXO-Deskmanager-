# -*- coding: utf-8 -*-
"""R19 (SO LEITURA): amostras do catalogo (categorias/subcategorias) e dos fornecedores para planejar a correcao."""
import sys, os, json, collections, re
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
from _dm_conn import login
import requests
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "r19_live")
cat = json.load(open(os.path.join(OUT, "t17.json"), encoding="utf-8"))
por = collections.defaultdict(list)
for r in cat:
    por[r.get("Campo28")].append(r)
for c, rs in sorted(por.items(), key=lambda x: -len(x[1])):
    subs = collections.Counter(r.get("Campo29") for r in rs)
    print("%-22s %3d subs=%s" % (c, len(rs), dict(subs)))
    for r in rs[:3]:
        print("     ", r.get("Campo26"), "|", r.get("Campo27"), "|", r.get("Campo30"), "|", r.get("Campo31"), "|", r.get("Campo33"), "|", r.get("Campo34"), "|", str(r.get("Campo37"))[:70])
H = {"Authorization": login(), "Content-Type": "application/json"}
rc = requests.post("https://api.desk.ms/Clientes/lista", headers=H, json={"Pesquisa": "", "Ativo": "1", "Colunas": {"Chave": "on", "Fornecedor": "on", "Fantasia": "on", "RazaoSocial": "on", "Email": "on", "Cnpj": "on", "Observacoes": "on"}}, timeout=120)
cli = [c for c in ((rc.json() or {}).get("root") or []) if str(c.get("Fornecedor", "")).upper() == "S"]
json.dump(cli, open(os.path.join(OUT, "fornecedores.json"), "w", encoding="utf-8"), ensure_ascii=False)
bycat = collections.defaultdict(list)
for c in cli:
    m = re.search(r"Categoria:\s*([^\n\r]+)", str(c.get("Observacoes") or ""), re.I)
    bycat[m.group(1).strip() if m else ""].append(c)
for k, v in bycat.items():
    print("\n## forn cat", repr(k), len(v))
    for c in v[:4]:
        print("   ", c.get("Chave"), "|", c.get("Fantasia"), "|", c.get("RazaoSocial"), "|", c.get("Email"), "|", c.get("Cnpj"), "|", repr(str(c.get("Observacoes"))[:120]))
nomes = collections.Counter(str(c.get("Fantasia", "")).strip().lower() for c in cli)
print("\nnomes repetidos:", sum(1 for n, k in nomes.items() if k > 1), nomes.most_common(5))
cn = collections.Counter(re.sub(r"\D", "", str(c.get("Cnpj", ""))) for c in cli)
print("cnpj repetidos:", sum(1 for n, k in cn.items() if k > 1 and n))
print("fornecedor_padrao do catalogo:", collections.Counter(r.get("Campo33") for r in cat).most_common(20))
