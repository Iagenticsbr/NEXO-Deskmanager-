# -*- coding: utf-8 -*-
"""Remove os dados de demonstracao/teste do Nexo Spend NF para operar so com dados reais.
Antes de apagar, salva TODAS as linhas tocadas em backups/LIMPEZA-<data>/ (JSON por Table).
Apaga: notas e arquivos de origem Demonstracao, fornecedores/recomendacoes/regras/avisos que dependiam delas,
e o CNPJ de demonstracao em Configuracoes > Empresas. Mantem categorias, preferencias, usuarios, cambio e auditoria.
Uso: python tools/limpar_demo.py            (so mostra o que faria)
     python tools/limpar_demo.py --apply"""
import os, sys, json, datetime, zlib, base64
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dm import Amb, RAIZ, ESTADO, carregar
APPLY = "--apply" in sys.argv
st = carregar(ESTADO)
A = Amb(); A.login()
T = st["tables"]


def dec(nome, r):
    return dict((lab, r.get(cn)) for lab, cn in T[nome]["cols"].items())


def uz(s):
    s = s or ""
    try:
        if s.startswith("z:"):
            return json.loads(zlib.decompress(base64.urlsafe_b64decode(s[2:].encode())).decode())
        return json.loads(s) if s else None
    except Exception:
        return None


def z(o):
    return "z:" + base64.urlsafe_b64encode(zlib.compress(json.dumps(o, ensure_ascii=False, separators=(",", ":")).encode(), 9)).decode()


rows = dict((k, A.rows(T[k]["tid"])) for k in ("notas", "arquivos", "fornecedores", "recomendacoes", "regras", "avisos", "config"))
notas = rows["notas"]
demo = [r for r in notas if "Demonstracao" in (uz(dec("notas", r)["origens"]) or [])]
reais = [r for r in notas if r not in demo]
print("notas: %d no total, %d de demonstracao, %d reais" % (len(notas), len(demo), len(reais)))
ch_demo = set(dec("notas", r)["chave_unica"] for r in demo)
ch_reais = set(dec("notas", r)["chave_unica"] for r in reais)
docs_reais = set(dec("notas", r)["fornecedor_doc"] for r in reais)
k_demo = set(str(r["Chave"]) for r in demo)
apagar = [("notas", r) for r in demo]
apagar += [("arquivos", r) for r in rows["arquivos"] if dec("arquivos", r)["nota_chave"] not in ch_reais]
apagar += [("fornecedores", r) for r in rows["fornecedores"] if dec("fornecedores", r)["documento"] not in docs_reais]
apagar += [("regras", r) for r in rows["regras"] if dec("regras", r)["fornecedor_doc"] not in docs_reais]
apagar += [("avisos", r) for r in rows["avisos"]]
if not reais:
    apagar += [("recomendacoes", r) for r in rows["recomendacoes"]]
else:
    for r in rows["recomendacoes"]:
        ns = [x[0] for x in ((uz(dec("recomendacoes", r)["notas_json"]) or {}).get("notas") or [])]
        if not ns or all(x in k_demo for x in ns):
            apagar.append(("recomendacoes", r))
cont = {}
for t, r in apagar:
    cont[t] = cont.get(t, 0) + 1
print("a apagar:", cont)
emp_row = [r for r in rows["config"] if dec("config", r)["chave"] == "empresas"]
emps = uz(dec("config", emp_row[0])["valor_json"]) if emp_row else []
emps_novas = [e for e in (emps or []) if not str(e.get("cnpj", "")).startswith("73100001")]
print("empresas: %s -> %s" % ([e.get("cnpj") for e in emps or []], [e.get("cnpj") for e in emps_novas]))
mot = [r for r in rows["config"] if dec("config", r)["chave"] in ("motor_estado", "onboarding")]
if not APPLY:
    print("dry-run: nada apagado. Rode com --apply.")
    sys.exit()
pasta = os.path.join(RAIZ, "backups", "LIMPEZA-" + datetime.datetime.now().strftime("%Y%m%dT%H%M%S"))
os.makedirs(pasta)
for k, v in rows.items():
    json.dump(v, open(os.path.join(pasta, "%s_T%d.json" % (k, T[k]["tid"])), "w", encoding="utf-8"), ensure_ascii=False)
print("backup:", pasta)
with ThreadPoolExecutor(max_workers=6) as ex:
    res = list(ex.map(lambda tr: A.del_row(T[tr[0]]["tid"], tr[1]["Chave"])[0], apagar))
print("apagados: %d ok, %d falha" % (sum(1 for c in res if c == 200), sum(1 for c in res if c != 200)))
cc = T["config"]["cols"]
agora = (datetime.datetime.utcnow() - datetime.timedelta(hours=3)).strftime("%Y-%m-%d %H:%M:%S")
if emp_row:
    print("empresas:", A.put_row(T["config"]["tid"], {"Chave": str(emp_row[0]["Chave"]), cc["valor_json"]: z(emps_novas), cc["alterado_por"]: "limpeza", cc["alterado_em"]: agora})[0])
for r in mot:
    A.del_row(T["config"]["tid"], r["Chave"])
print("estado do motor e onboarding zerados")
