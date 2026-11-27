import sys, json
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\_revisao")
import dm_deploy as dd
from iag36_backend import CADEIA

APPLY = "--apply" in sys.argv

# compile check (strip the runtime trailer that references 'memoria'/'resultado')
import ast
src = CADEIA.split("\n", 1)[1]  # drop '#python,resultado!'
# wrap 'resultado = logica(memoria)' is fine for ast.parse with memoria undefined? ast.parse is static.
ast.parse(src)
print("ast.parse OK (%d bytes)" % len(CADEIA))

d, fluxo, tok = dd.pull("8784")
orig = json.loads(d["TMaestro"]["Fluxo"])
names = {b["name"]: b for b in fluxo["config"]}
base = "BEGIN_init.PARSE_Config28.PARSE_Authorization.IF_Existe_Tipo_de_Acao.TRUE_Existe_Tipo_de_Acao"
rm = {"ok": "", "erro": "", "cadeia_json": "", "rc": "", "pacote": "", "status_rc": "", "etapa_atual": "", "valor_total": ""}

acao = "CadeiaAprovacaoRC"
if "PARSE_" + acao in names:
    names["PARSE_" + acao]["jsonata"] = CADEIA
    print("updated existing PARSE_%s" % acao)
else:
    fluxo["config"].append({"name": "CASE_" + acao, "statement": '{{BEGIN_init.acao}}="%s"' % acao})
    fluxo["config"].append({"name": "PARSE_" + acao, "response_model": rm, "jsonata": CADEIA})
    paths = fluxo["tree"].split(";")
    paths.append(base + ".CASE_" + acao)
    paths.append(base + ".CASE_" + acao + ".PARSE_" + acao)
    fluxo["tree"] = ";".join(paths)
    print("added CASE_%s + PARSE_%s" % (acao, acao))

# only our blocks changed
difs = [x["name"] for x in fluxo["config"] if x not in orig["config"]]
print("blocos alterados/novos:", difs)
assert set(difs) <= {"CASE_" + acao, "PARSE_" + acao}, difs

if not APPLY:
    print("DRY RUN (use --apply)"); sys.exit(0)
bk = dd.backup("8784", d, "IAG-36-8784-CADEIA")
n = dd.put("8784", fluxo, tok)
d2, f2, _ = dd.pull("8784", tok)
assert any(b["name"] == "PARSE_" + acao for b in f2["config"]), "PARSE ausente pos-PUT"
assert ("CASE_" + acao) in f2["tree"], "tree sem CASE pos-PUT"
print("DEPLOY OK b64=%d backup=%s" % (n, bk))
