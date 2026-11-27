import sys, json, ast
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\_revisao")
import dm_deploy as dd
from iag182_backend import SALVAR, LISTAR, CANCELAR

APPLY = "--apply" in sys.argv

for nm, code in (("SalvarAusencia", SALVAR), ("ListarAusencia", LISTAR), ("CancelarAusencia", CANCELAR)):
    ast.parse(code.split("\n", 1)[1])
print("ast.parse OK para as 3 acoes")

d, fluxo, tok = dd.pull("8784")
orig = json.loads(d["TMaestro"]["Fluxo"])
names = {b["name"]: b for b in fluxo["config"]}
base = "BEGIN_init.PARSE_Config28.PARSE_Authorization.IF_Existe_Tipo_de_Acao.TRUE_Existe_Tipo_de_Acao"
rm_salvar = {"ok": "", "erro": "", "transferidas": "", "aviso": ""}
rm_listar = {"ok": "", "erro": "", "ausencia_json": "", "ativa": "", "hoje": ""}
rm_cancel = {"ok": "", "erro": ""}
paths = fluxo["tree"].split(";")
for acao, code, rm in (("SalvarAusencia", SALVAR, rm_salvar), ("ListarAusencia", LISTAR, rm_listar), ("CancelarAusencia", CANCELAR, rm_cancel)):
    if "PARSE_" + acao in names:
        names["PARSE_" + acao]["jsonata"] = code
        print("updated PARSE_%s" % acao)
    else:
        fluxo["config"].append({"name": "CASE_" + acao, "statement": '{{BEGIN_init.acao}}="%s"' % acao})
        fluxo["config"].append({"name": "PARSE_" + acao, "response_model": rm, "jsonata": code})
        paths.append(base + ".CASE_" + acao)
        paths.append(base + ".CASE_" + acao + ".PARSE_" + acao)
        print("added CASE/PARSE_%s" % acao)
fluxo["tree"] = ";".join(paths)

# --- patch ListarPendenciasAprovadorIndicado: ausencia redirect (read-time, by date) ---
pend = next(b for b in fluxo["config"] if b["name"] == "PARSE_ListarPendenciasAprovadorIndicado")
pj = pend["jsonata"]
if "AUSENCIA:" not in pj:
    # load ausencias once, right after 'auditoria = sorted(...)'
    anchor1 = '  auditoria = sorted(auditoria, key=lambda x: str(x.get("Campo29", "")))\n'
    assert anchor1 in pj, "ancora auditoria sorted nao encontrada"
    ausload = anchor1 + (
'  import datetime as _dt\n'
'  _hoje = _dt.date.today().strftime("%Y-%m-%d")\n'
'  _ausencias = {}\n'
'  for a in auditoria:\n'
'   if str(a.get("Campo27")) != "Ausencia":\n'
'    continue\n'
'   try:\n'
'    _d = _j.loads(a.get("Campo31") or "{}")\n'
'   except Exception:\n'
'    _d = {}\n'
'   _tit = str(_d.get("titular_nome") or a.get("Campo28") or "").strip().lower()\n'
'   if _tit:\n'
'    _ausencias[_tit] = _d\n'
'  def _efetivo_com_ausencia(nome, sol_email, sol_nome):\n'
'   nm = str(nome or "").strip().lower()\n'
'   au = _ausencias.get(nm)\n'
'   if au and str(au.get("ativo", "S")).upper() != "N" and str(au.get("inicio", "")) <= _hoje <= str(au.get("fim", "")):\n'
'    deleg = str(au.get("delegado") or "").strip()\n'
'    deleg_em = str(au.get("delegado_email") or "").strip().lower()\n'
'    if deleg and deleg.strip().lower() not in (sol_email, sol_nome) and (not deleg_em or deleg_em != sol_email):\n'
'     return deleg\n'
'   return nome\n')
    pj = pj.replace(anchor1, ausload, 1)
    # apply the redirect where aprovador_efetivo is computed
    anchor2 = '   aprovador_efetivo = info.get("efetivo", "")\n'
    assert anchor2 in pj, "ancora aprovador_efetivo nao encontrada"
    pj = pj.replace(anchor2, anchor2 +
'   aprovador_efetivo = _efetivo_com_ausencia(aprovador_efetivo, str(r.get("Campo51","")).strip().lower(), str(r.get("Campo32","")).strip().lower())\n', 1)
    pend["jsonata"] = pj
    print("patched ListarPendenciasAprovadorIndicado (ausencia redirect)")
else:
    print("ListarPendencias ja tem ausencia")

# --- patch CadeiaAprovacaoRC: annotate ausencia-based delegation on step 1 ---
cad = next(b for b in fluxo["config"] if b["name"] == "PARSE_CadeiaAprovacaoRC")
cj = cad["jsonata"]
if "AUSENCIA:" not in cj:
    anchor3 = '  # ESCOPO: solicitante, aprovador (indicado/efetivo/delegador), comprador, master\n'
    assert anchor3 in cj, "ancora escopo nao encontrada no cadeia"
    ausblock = (
'  # ausencia ativa do aprovador efetivo (redireciona por data, sem evento Delegacao)\n'
'  try:\n'
'   import datetime as _dt2\n'
'   _hoje2 = _dt2.date.today().strftime("%Y-%m-%d")\n'
'   if efetivo and not delegado_por and decisao not in ("aprovado", "reprovado"):\n'
'    ra = requests.post("https://api.desk.ms/TablesMaestro21/lista", headers=H, json={"Pesquisa": "AUSENCIA:", "Ativo": "1"}, timeout=30)\n'
'    for a in ((ra.json() or {}).get("root") or []):\n'
'     if str(a.get("Campo27")) != "Ausencia":\n'
'      continue\n'
'     try:\n'
'      ad = _j.loads(a.get("Campo31") or "{}")\n'
'     except Exception:\n'
'      ad = {}\n'
'     if str(ad.get("titular_nome") or "").strip().lower() == norm(efetivo) and str(ad.get("ativo","S")).upper() != "N" and str(ad.get("inicio","")) <= _hoje2 <= str(ad.get("fim","")):\n'
'      _deleg = str(ad.get("delegado") or "").strip()\n'
'      if _deleg and norm(_deleg) not in (email_sol, nome_sol):\n'
'       delegado_por = efetivo\n'
'       efetivo = _deleg\n'
'       break\n'
'  except Exception:\n'
'   pass\n')
    cj = cj.replace(anchor3, ausblock + anchor3, 1)
    cad["jsonata"] = cj
    print("patched CadeiaAprovacaoRC (ausencia annotation)")
else:
    print("Cadeia ja tem ausencia")

difs = sorted(x["name"] for x in fluxo["config"] if x not in orig["config"])
print("blocos alterados/novos:", difs)
expected = {"CASE_SalvarAusencia","PARSE_SalvarAusencia","CASE_ListarAusencia","PARSE_ListarAusencia","CASE_CancelarAusencia","PARSE_CancelarAusencia","PARSE_ListarPendenciasAprovadorIndicado","PARSE_CadeiaAprovacaoRC"}
assert set(difs) <= expected, set(difs) - expected

# node/py compile already via ast; verify changed PARSE blocks parse
for nm in ("PARSE_ListarPendenciasAprovadorIndicado","PARSE_CadeiaAprovacaoRC"):
    bb = next(b for b in fluxo["config"] if b["name"]==nm)
    ast.parse(bb["jsonata"].split("\n",1)[1])
print("ast.parse OK nos blocos alterados")

if not APPLY:
    print("DRY RUN (use --apply)"); sys.exit(0)
bk = dd.backup("8784", d, "IAG-182-8784")
n = dd.put("8784", fluxo, tok)
d2, f2, _ = dd.pull("8784", tok)
for nm in ("PARSE_SalvarAusencia","PARSE_ListarAusencia","PARSE_CancelarAusencia"):
    assert any(b["name"]==nm for b in f2["config"]), nm
assert "AUSENCIA:" in next(b for b in f2["config"] if b["name"]=="PARSE_ListarPendenciasAprovadorIndicado")["jsonata"]
print("DEPLOY OK b64=%d backup=%s" % (n, bk))
