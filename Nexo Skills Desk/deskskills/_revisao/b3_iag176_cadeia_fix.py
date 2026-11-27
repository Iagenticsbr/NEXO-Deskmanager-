"""Melhoria do IAG-176/IAG-36: a etapa 'Aprovacao da selecao' da cadeia resolve o(s) pacote(s) de RFQ
a partir do codigo da RC (Table26 Campo26 = cod RC) e procura APROVSEL:<pacote_rfq>. Substitui o bloco
APROVSEL ja injetado por uma versao que varre os pacotes de RFQ da RC. So PARSE_CadeiaAprovacaoRC muda.
"""
import sys, re
from dm_deploy import pull, backup, put, bloco

APPLY = "--apply" in sys.argv

OLD = '''  # IAG-176: etapa 'Aprovacao da selecao' da RFQ (eventos APROVSEL:<pacote>)
  try:
   _rsel = requests.post("https://api.desk.ms/TablesMaestro21/lista", headers=H, json={"Pesquisa": "APROVSEL:" + pacote, "Ativo": "1"}, timeout=30)
   _apsel = [x for x in ((_rsel.json() or {}).get("root") or []) if str(x.get("Campo26")) == ("APROVSEL:" + pacote)]
   _apsel.sort(key=lambda x: (str(x.get("Campo29", "")), int(x.get("Chave") or 0)))
   if _apsel:
    _ult = _apsel[-1]
    try:
     _ped = _j.loads(_ult.get("Campo31") or "{}")
    except Exception:
     _ped = {}
    _acao_sel = str(_ult.get("Campo27"))
    _st_sel = {"AprovacaoSelecaoSolicitada": "pendente", "SelecaoAprovada": "aprovado", "SelecaoReprovada": "reprovado"}.get(_acao_sel, "pendente")
    _quem_sel = _ped.get("aprovado_por") or _ped.get("aprovador") or ""
    cadeia.append({"etapa": "Aprovacao da selecao (RFQ)", "aprovador": _quem_sel or "(a definir)",
     "status": _st_sel, "quando": _ped.get("decidido_em", "") if _st_sel in ("aprovado", "reprovado") else "",
     "motivo": _ped.get("motivo", ""), "nota": ("total %.2f" % float(_ped.get("total") or 0)), "data_inicio": _ped.get("solicitado_em", "")})
  except Exception:
   pass
'''

NEW = '''  # IAG-176: etapa 'Aprovacao da selecao' da RFQ (eventos APROVSEL:<pacote_rfq>).
  # Resolve os pacotes de RFQ a partir do codigo da RC (Table26 Campo26 = cod RC) + o proprio pacote.
  try:
   _pacs_rfq = set()
   if pacote:
    _pacs_rfq.add(pacote)
   _codigos_rc = set([str(base.get("Campo26") or "")] + [str(x.get("Campo26") or "") for x in rows])
   _codigos_rc = set([c for c in _codigos_rc if c])
   try:
    _rr26 = requests.post("https://api.desk.ms/TablesMaestro26/lista", headers=H, json={"Pesquisa": "", "Ativo": "1"}, timeout=40)
    for _q in ((_rr26.json() or {}).get("root") or []):
     if str(_q.get("Campo26") or "") in _codigos_rc:
      _rfqc = str(_q.get("Campo27") or "")
      _m = re.match(r"^(RFQ-.+)-(\\d{2})$", _rfqc)
      _pacs_rfq.add(_m.group(1) if _m else _rfqc)
   except Exception:
    pass
   _rsel = requests.post("https://api.desk.ms/TablesMaestro21/lista", headers=H, json={"Pesquisa": "APROVSEL:", "Ativo": "1"}, timeout=30)
   _all_sel = [x for x in ((_rsel.json() or {}).get("root") or []) if str(x.get("Campo26", "")).startswith("APROVSEL:")]
   for _pr in _pacs_rfq:
    _chv = "APROVSEL:" + _pr
    _apsel = [x for x in _all_sel if str(x.get("Campo26")) == _chv]
    _apsel.sort(key=lambda x: (str(x.get("Campo29", "")), int(x.get("Chave") or 0)))
    if not _apsel:
     continue
    _ult = _apsel[-1]
    try:
     _ped = _j.loads(_ult.get("Campo31") or "{}")
    except Exception:
     _ped = {}
    _acao_sel = str(_ult.get("Campo27"))
    _st_sel = {"AprovacaoSelecaoSolicitada": "pendente", "SelecaoAprovada": "aprovado", "SelecaoReprovada": "reprovado"}.get(_acao_sel, "pendente")
    _quem_sel = _ped.get("aprovado_por") or _ped.get("aprovador") or ""
    cadeia.append({"etapa": "Aprovacao da selecao (RFQ)", "aprovador": _quem_sel or "(a definir)",
     "status": _st_sel, "quando": _ped.get("decidido_em", "") if _st_sel in ("aprovado", "reprovado") else "",
     "motivo": _ped.get("motivo", ""), "nota": ("total %.2f" % float(_ped.get("total") or 0)) + (" | " + _pr), "data_inicio": _ped.get("solicitado_em", "")})
  except Exception:
   pass
'''


d, fluxo, token = pull("8784")
cad = bloco(fluxo, "PARSE_CadeiaAprovacaoRC")
assert OLD in cad["jsonata"], "bloco OLD do APROVSEL nao encontrado (ja repatchado?)"
new = cad["jsonata"].replace(OLD, NEW, 1)
compile(new.split("\n", 1)[1], "<Cadeia>", "exec")
print("CadeiaAprovacaoRC: %d -> %d bytes" % (len(cad["jsonata"]), len(new)))

if not APPLY:
    print("DRY-RUN (use --apply)")
    sys.exit(0)

backup("8784", d, "B3-8784-cadeia-sel")
cad["jsonata"] = new
n = put("8784", fluxo, token)
d2, f2, _ = pull("8784", token)
assert bloco(f2, "PARSE_CadeiaAprovacaoRC")["jsonata"] == new, "divergiu pos-PUT"
print("DEPLOY 8784 OK (b64=%d). CadeiaAprovacaoRC repatchado." % n)
