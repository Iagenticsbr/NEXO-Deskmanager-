"""IAG-176 — Bloqueio no BACKEND (8495): EmpacotarOC e AprovarCotacao recusam avanco quando existe
selecao por linha concluida (SelecaoConcluida) mas a aprovacao da selecao ainda nao foi dada
(SelecaoAprovada), desde que haja faixas de alcada configuradas (CFG:alcada_compra).

Regra: se NAO ha selecao por linha concluida => comportamento classico (nao bloqueia).
Se ha selecao concluida: exige SelecaoAprovada quando houver faixas configuradas e o total cair numa faixa.
Se nao houver faixas configuradas => nao bloqueia.

Patch cirurgico: injeta helper _bloqueio_aprov_sel apos 'def logica(memoria):' e um guard apos a validacao
de 'cotacao aprovada' (EmpacotarOC) / apos a checagem de OC existente (AprovarCotacao). So estes 2 blocos mudam.
"""
import sys
from dm_deploy import pull, backup, put, bloco

APPLY = "--apply" in sys.argv

GUARD_SEL = '''
 def _bloqueio_aprov_sel(H, pacote):
  import json as _js2
  def _rws(tid, q=""):
   import requests as _rq
   _r = _rq.post("https://api.desk.ms/TablesMaestro%d/lista" % tid, headers=H, json={"Pesquisa": q, "Ativo": "1"}, timeout=30)
   try:
    return (_r.json() or {}).get("root") or []
   except Exception:
    return []
  _ch = "SELECAO:" + pacote
  _evs = [x for x in _rws(21, _ch) if str(x.get("Campo26")) == _ch and str(x.get("Campo27")) == "SelecaoConcluida"]
  if not _evs:
   return (False, "")
  _evs.sort(key=lambda x: (str(x.get("Campo29", "")), int(x.get("Chave") or 0)))
  try:
   _sel = _js2.loads(_evs[-1].get("Campo31") or "{}")
  except Exception:
   _sel = {}
  _total = float(_sel.get("total_geral") or 0)
  _rf = _rws(21, "CFG:alcada_compra")
  _fev = [x for x in _rf if x.get("Campo27") == "ConfigNexo" and str(x.get("Campo26")) == "CFG:alcada_compra"]
  _fev.sort(key=lambda x: (str(x.get("Campo29", "")), int(x.get("Chave") or 0)))
  _faixas = []
  if _fev:
   try:
    _faixas = (_js2.loads(_fev[-1].get("Campo31") or "{}").get("faixas")) or []
   except Exception:
    _faixas = []
  def _nf(v):
   try:
    return float(str(v).replace(",", "."))
   except Exception:
    return 0.0
  _na_faixa = False
  for _f in _faixas:
   _lo = _nf(_f.get("min", 0))
   _mx = _f.get("max")
   _hi = (_nf(_mx) if str(_mx or "").strip() not in ("", "None") else None)
   if _total >= _lo and (_hi is None or _total <= _hi):
    _na_faixa = True
    break
  if not _faixas or not _na_faixa:
   return (False, "")
  _ca = "APROVSEL:" + pacote
  _ap = [x for x in _rws(21, _ca) if str(x.get("Campo26")) == _ca]
  _ap.sort(key=lambda x: (str(x.get("Campo29", "")), int(x.get("Chave") or 0)))
  if _ap and str(_ap[-1].get("Campo27")) == "SelecaoAprovada":
   return (False, "")
  if _ap and str(_ap[-1].get("Campo27")) == "AprovacaoSelecaoSolicitada":
   return (True, "A selecao esta aguardando aprovacao por alcada de valor. Avanco bloqueado ate a aprovacao.")
  return (True, "A selecao precisa ser aprovada por alcada de valor antes de avancar (gerar OC / aprovar cotacao).")
'''

EMP_ANCHOR = '''  for _q in rfqs:
   if str(_q.get("Campo33", "")).lower() != "cotacao aprovada":
    out["erro"] = "A cotacao precisa estar aprovada antes de empacotar a OC"
    return out
'''
EMP_INSERT = EMP_ANCHOR + '''  _blk_sel, _blk_msg = _bloqueio_aprov_sel(H, _pacote_rfq)
  if _blk_sel:
   out["erro"] = _blk_msg
   out["aprovacao_pendente"] = "S"
   return out
'''

APR_ANCHOR = '''  if [o for o in _rows(H, 11) if str(o.get("Campo27")) == rfq]:
   out["erro"] = "Ja existe OC gerada para esta RFQ — a cotacao vencedora nao pode ser trocada"
   return out
'''
APR_INSERT = APR_ANCHOR + '''  _blk_sel, _blk_msg = _bloqueio_aprov_sel(H, _pacote_rfq_bugn)
  if _blk_sel:
   out["erro"] = _blk_msg
   out["aprovacao_pendente"] = "S"
   return out
'''


def patch_emp(src):
    assert EMP_ANCHOR in src, "ancora EmpacotarOC nao encontrada"
    assert "def _bloqueio_aprov_sel" not in src
    s = src.replace("def logica(memoria):\n", "def logica(memoria):" + GUARD_SEL, 1)
    s = s.replace(EMP_ANCHOR, EMP_INSERT, 1)
    return s


def patch_apr(src):
    assert APR_ANCHOR in src, "ancora AprovarCotacao nao encontrada"
    assert "def _bloqueio_aprov_sel" not in src
    s = src.replace("def logica(memoria):\n", "def logica(memoria):" + GUARD_SEL, 1)
    s = s.replace(APR_ANCHOR, APR_INSERT, 1)
    return s


d, fluxo, token = pull("8495")
emp = bloco(fluxo, "PARSE_EmpacotarOC")
apr = bloco(fluxo, "PARSE_AprovarCotacao")
emp_new = patch_emp(emp["jsonata"])
apr_new = patch_apr(apr["jsonata"])
compile(emp_new.split("\n", 1)[1], "<EmpacotarOC>", "exec")
compile(apr_new.split("\n", 1)[1], "<AprovarCotacao>", "exec")
print("EmpacotarOC:    %d -> %d bytes" % (len(emp["jsonata"]), len(emp_new)))
print("AprovarCotacao: %d -> %d bytes" % (len(apr["jsonata"]), len(apr_new)))

if not APPLY:
    print("DRY-RUN (use --apply). Nada gravado.")
    sys.exit(0)

backup("8495", d, "B3-8495-bloqueio-aprovsel")
emp["jsonata"] = emp_new
apr["jsonata"] = apr_new
n = put("8495", fluxo, token)
d2, f2, _ = pull("8495", token)
assert bloco(f2, "PARSE_EmpacotarOC")["jsonata"] == emp_new, "EmpacotarOC divergiu pos-PUT"
assert bloco(f2, "PARSE_AprovarCotacao")["jsonata"] == apr_new, "AprovarCotacao divergiu pos-PUT"
print("DEPLOY 8495 OK (b64=%d). Blocos EmpacotarOC/AprovarCotacao atualizados." % n)
