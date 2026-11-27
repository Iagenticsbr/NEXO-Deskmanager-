# -*- coding: utf-8 -*-
"""R19 (SO LEITURA): qualidade dos dados que vieram das planilhas (catalogo T17, fornecedores, centros de custo, T2/T23, T5 Chave 70)."""
import sys, os, json, re, collections
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
from _dm_conn import login
import requests

tok = login()
H = {"Authorization": tok, "Content-Type": "application/json"}
API = "https://api.desk.ms"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "r19_live")

def lista(tid, q=""):
    r = requests.post(API + "/TablesMaestro%d/lista" % tid, headers=H, json={"Pesquisa": q, "Ativo": "1"}, timeout=120)
    try:
        return (r.json() or {}).get("root") or []
    except Exception:
        return []

def fill(rows, mapa):
    n = len(rows)
    print("  registros:", n)
    for nome, col in mapa.items():
        vals = [str(r.get(col, "") or "").strip() for r in rows]
        cheios = [v for v in vals if v]
        dist = len(set(cheios))
        print("  %-20s %-8s preenchido %4d/%-4d (%3.0f%%)  distintos=%d  ex=%s" % (nome, col, len(cheios), n, 100.0 * len(cheios) / n if n else 0, dist, (cheios[0][:50] if cheios else "")))

# ---- catalogo T17
cat = lista(17)
json.dump(cat, open(os.path.join(OUT, "t17.json"), "w", encoding="utf-8"), ensure_ascii=False)
M17 = {"codigo": "Campo26", "descricao": "Campo27", "categoria": "Campo28", "subcategoria": "Campo29", "unidade": "Campo30", "preco_referencia": "Campo31", "moeda": "Campo32", "fornecedor_padrao": "Campo33", "ncm": "Campo34", "conta_contabil": "Campo35", "ativo": "Campo36", "palavras_chave": "Campo37", "busca": "Campo38"}
print("== T17 Catalogo")
fill(cat, M17)
print("  categorias:", collections.Counter(str(r.get("Campo28", "")) for r in cat).most_common(15))
print("  unidades:", collections.Counter(str(r.get("Campo30", "")) for r in cat).most_common(12))
pr = [r for r in cat if not re.match(r"^\d+(\.\d+)?$", str(r.get("Campo31", "")).strip())]
print("  preco nao numerico (ponto decimal):", len(pr), [r.get("Campo31") for r in pr[:8]])
cod = collections.Counter(str(r.get("Campo26", "")).strip() for r in cat)
print("  codigos duplicados:", [c for c, k in cod.items() if k > 1][:10])
curtas = [r.get("Campo27") for r in cat if len(str(r.get("Campo27", "")).split()) < 3]
print("  descricoes com <3 palavras:", len(curtas), curtas[:8])

# ---- T5 chave 70 (categorias da alcada)
r = requests.post(API + "/TablesMaestro5", headers=H, json={"Chave": 70}, timeout=60)
try:
    t5 = r.json()
    t5 = t5.get("TTableMaestro") or t5.get("root") or t5
    if isinstance(t5, list): t5 = t5[0]
except Exception:
    t5 = {}
print("== T5 Chave 70 categorias (C27):", str(t5.get("Campo27", ""))[:300], "| auto cats (C31):", str(t5.get("Campo31", ""))[:200])

# ---- fornecedores (Clientes)
rc = requests.post(API + "/Clientes/lista", headers=H, json={"Pesquisa": "", "Ativo": "1", "Colunas": {"Chave": "on", "Fornecedor": "on", "Fantasia": "on", "RazaoSocial": "on", "Email": "on", "Cnpj": "on", "Observacoes": "on"}}, timeout=120)
cli = [c for c in ((rc.json() or {}).get("root") or []) if str(c.get("Fornecedor", "")).upper() == "S"]
print("== Fornecedores (Clientes Fornecedor=S):", len(cli))
def desc_de(obs):
    m = re.search(r"(?is)descri[cç][aã]o(?:\s+do\s+que\s+(?:faz|fornece))?\s*:\s*(.+?)(?:\n\s*\n|\n\s*(?:categoria|justificativa|observa[cç][oõ]es)\s*:|\Z)", str(obs or ""))
    return " ".join(m.group(1).split()) if m else ""
def cat_de(obs):
    m = re.search(r"Categoria:\s*([^\n\r]+)", str(obs or ""), re.I)
    return m.group(1).strip() if m else ""
com_desc = [c for c in cli if len(desc_de(c.get("Observacoes"))) >= 15]
print("  com descricao valida: %d | com categoria: %d | com email: %d | com CNPJ: %d" % (len(com_desc), sum(1 for c in cli if cat_de(c.get("Observacoes"))), sum(1 for c in cli if "@" in str(c.get("Email", ""))), sum(1 for c in cli if len(re.sub(r"\D", "", str(c.get("Cnpj", "")))) == 14)))
print("  categorias:", collections.Counter(cat_de(c.get("Observacoes")) for c in cli).most_common(15))

# ---- centros de custo (T21 CFG:centros_custo)
ev = [x for x in lista(21, "CFG:centros_custo") if x.get("Campo26") == "CFG:centros_custo"]
vers = collections.defaultdict(list)
for x in ev:
    v = str(x.get("Campo30", "")).split(":")[0]
    vers[v].append(x)
print("== Centros de custo: eventos=%d versoes=%s" % (len(ev), sorted(vers)[-3:]))
if vers:
    ult = sorted(vers)[-1]
    parts = sorted(vers[ult], key=lambda x: int(str(x.get("Campo30")).split(":")[1].split("/")[0]))
    blob = "".join(json.loads(p.get("Campo31") or "{}").get("d", "") for p in parts)
    try:
        cc = json.loads(blob)
    except Exception as e:
        cc = []; print("  erro ao montar:", e)
    print("  ultima versao", ult, "linhas:", len(cc))
    for k in ("empresa", "unidade", "codigo", "descricao", "pai", "ativo"):
        print("   %-10s preenchido %d/%d" % (k, sum(1 for c in cc if str(c.get(k, "")).strip()), len(cc)))
    print("  amostra:", cc[:4])

# ---- T2 fornecedores ERP / T23 financeiro
for tid, nome in ((2, "Fornecedores ERP"), (23, "Financeiro")):
    rows = lista(tid)
    print("== T%d %s: %d registros" % (tid, nome, len(rows)))
