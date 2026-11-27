import sys, time, ast
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\_revisao")
import dm_deploy as dd

MARK = "_ausredir_mia"

def apply_once():
    d, fluxo, tok = dd.pull("8784")
    mia = next(b for b in fluxo["config"] if b["name"] == "PARSE_MiaHome")
    mj = mia["jsonata"]
    if MARK in mj:
        return True, tok
    # after building ap{} from events, apply ausencia redirect to ap values
    anchor = ('   for r in T1:\n'
              '    if str(r.get("Campo33", "")).lower().startswith("aguardando aprovador") and (eh_master or ap.get(str(r.get("Campo52") or r.get("Campo26")), "") == meunome):\n'
              '     pend_gestor.append(r)\n')
    assert anchor in mj, "ancora pend_gestor nao encontrada"
    patch = (
'   import datetime as _dtm\n'
'   _hojem = _dtm.date.today().strftime("%Y-%m-%d")  # ' + MARK + '\n'
'   _ausm = {}\n'
'   for a in linhas(21):\n'
'    if str(a.get("Campo27")) != "Ausencia":\n'
'     continue\n'
'    try:\n'
'     _dd2 = _j.loads(a.get("Campo31") or "{}")\n'
'    except Exception:\n'
'     _dd2 = {}\n'
'    _titm = str(_dd2.get("titular_nome") or a.get("Campo28") or "").strip().lower()\n'
'    if _titm:\n'
'     _ausm[_titm] = _dd2\n'
'   def _redir_ap(pac):\n'
'    base = ap.get(pac, "")\n'
'    au = _ausm.get(base)\n'
'    if au and str(au.get("ativo","S")).upper() != "N" and str(au.get("inicio","")) <= _hojem <= str(au.get("fim","")):\n'
'     dl = str(au.get("delegado") or "").strip().lower()\n'
'     if dl:\n'
'      return dl\n'
'    return base\n'
              '   for r in T1:\n'
              '    if str(r.get("Campo33", "")).lower().startswith("aguardando aprovador") and (eh_master or _redir_ap(str(r.get("Campo52") or r.get("Campo26"))) == meunome):\n'
              '     pend_gestor.append(r)\n')
    mj = mj.replace(anchor, patch, 1)
    ast.parse(mj.split("\n", 1)[1])
    mia["jsonata"] = mj
    dd.put("8784", fluxo, tok)
    return False, tok

for c in range(1, 13):
    landed, tok = apply_once()
    if landed:
        print("MIA ausredir landed (cycle %d)" % c); break
    time.sleep(5)
    d2, f2, _ = dd.pull("8784", tok)
    if MARK in next(b for b in f2["config"] if b["name"] == "PARSE_MiaHome")["jsonata"]:
        print("MIA ausredir PERSISTED (cycle %d)" % c); break
    print("cycle %d nao persistiu" % c)
else:
    print("FALHOU"); sys.exit(1)
