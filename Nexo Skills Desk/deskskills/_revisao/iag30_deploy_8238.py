"""IAG-30 (8238 PARSE_App): adiciona o case 'listar_centros_custo' que le a mesma
arvore gravada pelo 8784 (Table 21, chave CFG:centros_custo, JSON em chunks) e devolve
a lista de centros ativos + arvore. Usado pelo seletor em cascata do formulario da RC.
Uso: python iag30_deploy_8238.py [--apply]"""
import sys, json
from dm_deploy import pull, backup, put

APPLY = "--apply" in sys.argv
CHAVE = "8238"
BLOCO = "PARSE_App"

FUNC = '''    def listar_centros_custo():
        try:
            data = api_request("POST", api_base + "/TablesMaestro21/lista", {"Pesquisa": "CFG:centros_custo", "Ativo": "1"})
        except Exception as exc:
            return {"ok": False, "error": str(exc)[:200], "centros": [], "tem_hierarquia": False}
        linhas = [x for x in (data.get("root", []) if isinstance(data, dict) else []) if str(x.get("Campo26", "")) == "CFG:centros_custo" and str(x.get("Campo27", "")) == "CentrosCusto"]
        if not linhas:
            return {"ok": True, "centros": [], "arvore": {}, "tem_hierarquia": False}
        por_versao = {}
        for x in linhas:
            versao = str(x.get("Campo30", "")).split(":", 1)[0]
            try:
                dd = json.loads(x.get("Campo31") or "{}")
            except Exception:
                dd = {}
            meta = dd.get("meta") or {}
            info = por_versao.setdefault(versao, {"chunks": {}, "total": meta.get("total", 1)})
            info["chunks"][int(meta.get("chunk", 0))] = dd.get("d", "")
            info["total"] = meta.get("total", info["total"])
        versao = sorted(por_versao.keys())[-1]
        info = por_versao[versao]
        blob = "".join(info["chunks"].get(i, "") for i in range(info["total"]))
        try:
            centros = json.loads(blob) if blob else []
        except Exception:
            centros = []
        ativos = [c for c in centros if str(c.get("ativo", "S")).upper() != "N"]
        arvore = {}
        for c in ativos:
            emp = c.get("empresa") or "(sem empresa)"
            uni = c.get("unidade") or "(sem unidade)"
            arvore.setdefault(emp, {}).setdefault(uni, []).append({"codigo": c.get("codigo"), "descricao": c.get("descricao"), "pai": c.get("pai", "")})
        return {"ok": True, "centros": ativos, "arvore": arvore, "versao": versao, "tem_hierarquia": bool(ativos)}
'''

d, fluxo, token = pull(CHAVE)
orig = json.loads(d["TMaestro"]["Fluxo"])
by = {b["name"]: b for b in fluxo["config"]}
code = by[BLOCO]["jsonata"]
assert "def listar_centros_custo" not in code, "ja aplicado?"

# insere a funcao antes de 'def mia_chat' (ancora unica)
anc = "    def mia_chat():"
assert code.count(anc) == 1, "ancora mia_chat nao unica"
code = code.replace(anc, FUNC + anc, 1)

# dispatch
anc_disp = '    if caso == "mia_chat": return mia_chat()'
assert code.count(anc_disp) == 1
code = code.replace(anc_disp, anc_disp + '\n    if caso == "listar_centros_custo": return listar_centros_custo()', 1)

compile(code.split("\n", 1)[1], BLOCO, "exec")
print("compile OK | %s %d -> %d bytes" % (BLOCO, len(by[BLOCO]["jsonata"]), len(code)))
by[BLOCO]["jsonata"] = code
difs = [x["name"] for x in fluxo["config"] if x != next(o for o in orig["config"] if o["name"] == x["name"])]
assert difs == [BLOCO], difs

if not APPLY:
    print("DRY-RUN")
    sys.exit(0)

bk = backup(CHAVE, d, "IAG-30-8238-CC")
n = put(CHAVE, fluxo, token)
d2, f2, _ = pull(CHAVE, token)
assert "def listar_centros_custo" in {b["name"]: b for b in f2["config"]}[BLOCO]["jsonata"]
print("DEPLOY OK b64=%d backup=%s" % (n, bk))
