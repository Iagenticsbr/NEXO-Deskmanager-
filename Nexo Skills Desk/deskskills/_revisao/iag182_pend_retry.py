import sys, json, time, ast
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\_revisao")
import dm_deploy as dd

# Re-apply ONLY the pendencias AUSENCIA patch, with persistence verification + retry cycles.
def apply_pend():
    d, fluxo, tok = dd.pull("8784")
    pend = next(b for b in fluxo["config"] if b["name"] == "PARSE_ListarPendenciasAprovadorIndicado")
    pj = pend["jsonata"]
    if "_efetivo_com_ausencia" in pj:
        return True, tok  # already landed
    anchor1 = '  auditoria = sorted(auditoria, key=lambda x: str(x.get("Campo29", "")))\n'
    assert anchor1 in pj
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
    anchor2 = '   aprovador_efetivo = info.get("efetivo", "")\n'
    assert anchor2 in pj
    pj = pj.replace(anchor2, anchor2 +
'   aprovador_efetivo = _efetivo_com_ausencia(aprovador_efetivo, str(r.get("Campo51","")).strip().lower(), str(r.get("Campo32","")).strip().lower())\n', 1)
    ast.parse(pj.split("\n", 1)[1])
    pend["jsonata"] = pj
    dd.put("8784", fluxo, tok)
    return False, tok

for cycle in range(1, 13):
    landed, tok = apply_pend()
    if landed:
        print("CYCLE %d: landed" % cycle); break
    time.sleep(5)
    d2, f2, _ = dd.pull("8784", tok)
    pj2 = next(b for b in f2["config"] if b["name"] == "PARSE_ListarPendenciasAprovadorIndicado")["jsonata"]
    if "_efetivo_com_ausencia" in pj2:
        print("CYCLE %d: PERSISTED OK" % cycle); break
    print("CYCLE %d: nao persistiu, repetindo..." % cycle)
else:
    print("FALHOU apos 12 ciclos"); sys.exit(1)
