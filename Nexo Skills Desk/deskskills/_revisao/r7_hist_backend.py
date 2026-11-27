# -*- coding: utf-8 -*-
"""Acao 'Historicos' do Maestro 8704 (Sala de Comando, master-only). Somente leitura.
Devolve 3 historicos para as abas novas: RFQs (com detalhe de propostas/OCs), RCs e Spend (mensal, categoria, fornecedor, centro de custo, livro de OCs).
Reaproveita o guard/ helpers do Dashboards (corte textual antes do corpo) para manter a mesma protecao HMAC + nx_masters."""
import dash_backend

_src = dash_backend.DASHBOARDS
_cut = _src.index(' out = {"ok": "N", "erro": "", "dados_json": ""}')
_HEAD = _src[:_cut]

_BODY = r'''
 out = {"ok": "N", "erro": "", "dados_json": ""}
 try:
  import re as _re
  rcs = _rows(1)
  rfqs = _rows(26)
  convites = _rows(6)
  propostas = _rows(7)
  ocs = _rows(11)
  LIM = 1000
  def _low(v):
   return str(v or "").strip().lower()
  def _pac(c):
   m = _re.match(r"^(RFQ-.+)-(\d{2})$", str(c or ""))
   return m.group(1) if m else str(c or "")
  def _d(v):
   x = _dt(v)
   return x.strftime("%Y-%m-%d") if x else ""
  def _r2(v):
   return round(float(v or 0), 2)
  conv = {}
  for c in convites:
   conv.setdefault(str(c.get("Campo26") or "").strip(), []).append(c)
  props = {}
  for p in propostas:
   props.setdefault(str(p.get("Campo26") or "").strip(), []).append(p)
  oc_rfq = {}
  for o in ocs:
   oc_rfq.setdefault(str(o.get("Campo27") or "").strip(), []).append(o)
  rfq_rc = {}
  for q in rfqs:
   rfq_rc.setdefault(str(q.get("Campo26") or "").strip(), []).append(q)
  rfq_cat = {}
  for q in rfqs:
   rfq_cat[str(q.get("Campo27") or "").strip()] = str(q.get("Campo38") or "").strip()

  # ---------------- Historico de RFQs (por pacote) ----------------
  grupos = {}
  for q in rfqs:
   if limite and not _janela(_dt(q.get("Campo35"))):
    continue
   cod = str(q.get("Campo27") or "").strip()
   if cod:
    grupos.setdefault(_pac(cod), []).append(q)
  h_rfq = []
  for pac, qs in grupos.items():
   qs.sort(key=lambda x: str(x.get("Campo27")))
   q0 = qs[0]
   codes = set([pac] + [str(x.get("Campo27") or "").strip() for x in qs])
   cs = conv.get(pac) or conv.get(str(q0.get("Campo27") or "").strip()) or []
   ps = []
   for cd in codes:
    ps += props.get(cd, [])
   os_ = []
   for x in qs:
    os_ += oc_rfq.get(str(x.get("Campo27") or "").strip(), [])
   st = str(q0.get("Campo33") or "").strip()
   sl = _low(st)
   if "cancel" in sl:
    sit, grp = "Cancelada", "cancelada"
   elif os_:
    sit, grp = "OC emitida", "fechada"
   elif "cota" in sl and "aprovad" in sl:
    sit, grp = "Cotação aprovada", "fechada"
   elif ps:
    sit, grp = "Propostas recebidas", "aberta"
   elif cs:
    sit, grp = "Aguardando propostas", "aberta"
   else:
    sit, grp = "Criada, sem convites", "aberta"
   criada = _dt(q0.get("Campo35"))
   fim = None
   for o in os_:
    dd = _dt(o.get("Campo37"))
    if dd and (fim is None or dd < fim):
     fim = dd
   ref = fim or agora
   dias_ab = max(0, (ref - criada).days) if criada else None
   nomes = set()
   for c in cs:
    if str(c.get("Campo31") or "").strip():
     nomes.add(str(c.get("Campo31")).strip())
   for p in ps:
    if str(p.get("Campo28") or "").strip():
     nomes.add(str(p.get("Campo28")).strip())
   venc = sorted(set(str(p.get("Campo28") or "").strip() for p in ps if _low(p.get("Campo33")) == "vencedora"))
   est = sum(_f(x.get("Campo31")) for x in qs)
   voc = sum(_f(o.get("Campo41")) for o in os_)
   h_rfq.append({"rfq": pac, "rc": str(q0.get("Campo26") or ""), "item": str(q0.get("Campo28") or "")[:70] + ((" +%d" % (len(qs) - 1)) if len(qs) > 1 else ""),
    "linhas": len(qs), "categoria": str(q0.get("Campo38") or ""), "solicitante": str(q0.get("Campo34") or ""), "status": st, "situacao": sit, "grupo": grp,
    "criada": _d(q0.get("Campo35")), "necessidade": _d(q0.get("Campo36")), "dias": dias_ab if dias_ab is not None else "",
    "convidados": len(cs), "respondidos": len([c for c in cs if _low(c.get("Campo34")) == "respondido" or str(c.get("Campo37") or "").strip()]), "propostas": len(ps),
    "fornecedores": sorted(nomes)[:12], "vencedor": venc, "estimado": _r2(est), "valor_oc": _r2(voc),
    "saving": _r2(est - voc) if (os_ and est > 0) else "",
    "props": [{"fornecedor": str(p.get("Campo28") or ""), "preco": _r2(_f(p.get("Campo34"))), "prazo": str(p.get("Campo29") or ""), "cond": str(p.get("Campo30") or ""), "status": str(p.get("Campo33") or ""), "data": _d(p.get("Campo32"))} for p in ps[:12]],
    "ocs": [{"oc": str(o.get("Campo26") or ""), "fornecedor": str(o.get("Campo31") or ""), "status": str(o.get("Campo35") or ""), "valor": _r2(_f(o.get("Campo41"))), "data": _d(o.get("Campo37"))} for o in os_[:10]]})
  h_rfq.sort(key=lambda x: x["criada"], reverse=True)
  h_rfq = h_rfq[:LIM]

  # ---------------- Historico de RCs (por pacote) ----------------
  rc_ok = [r for r in rcs if str(r.get("Campo26") or "").startswith("RC-") and _low(r.get("Campo33")) != "sistema"]
  if limite:
   rc_ok = [r for r in rc_ok if _janela(_dt(r.get("Campo34")))]
  pp = {}
  for r in rc_ok:
   pp.setdefault(str(r.get("Campo52") or r.get("Campo26")), []).append(r)
  h_rc = []
  for k, v in pp.items():
   v.sort(key=lambda x: str(x.get("Campo26")))
   r0 = v[0]
   sl = _low(r0.get("Campo33"))
   rfq_l = []
   for x in v:
    rfq_l += rfq_rc.get(str(x.get("Campo26")), [])
   oc_l = []
   for q in rfq_l:
    oc_l += oc_rfq.get(str(q.get("Campo27") or "").strip(), [])
   if "reprov" in sl:
    et, grp = "Reprovada", "reprovada"
   elif sl.startswith("aguardando aprovador"):
    et, grp = "Aguardando aprovador indicado", "andamento"
   elif sl.startswith("aprovado"):
    if oc_l:
     et, grp = "OC emitida", "concluida"
    elif rfq_l and any(("cota" in _low(q.get("Campo33")) and "aprovad" in _low(q.get("Campo33"))) for q in rfq_l):
     et, grp = "Cotação aprovada", "andamento"
    elif rfq_l:
     et, grp = "Em cotação", "andamento"
    else:
     et, grp = "Aprovada, sem cotação", "andamento"
   else:
    et, grp = "Em aprovação", "andamento"
   tot = sum(_f(x.get("Campo30")) for x in v)
   h_rc.append({"rc": str(r0.get("Campo26") or ""), "pacote": k, "itens": len(v), "item": str(r0.get("Campo27") or "")[:70] + ((" +%d" % (len(v) - 1)) if len(v) > 1 else ""),
    "categoria": str(r0.get("Campo37") or ""), "solicitante": str(r0.get("Campo32") or ""), "cc": str(r0.get("Campo31") or ""), "urgencia": str(r0.get("Campo29") or ""),
    "status": str(r0.get("Campo33") or ""), "etapa": et, "grupo": grp, "aprovador": str(r0.get("Campo42") or ""), "valor": _r2(tot),
    "data": _d(r0.get("Campo34")), "necessidade": _d(r0.get("Campo35")),
    "rfq": sorted(set(_pac(str(q.get("Campo27") or "")) for q in rfq_l))[:4], "oc": sorted(set(str(o.get("Campo26") or "") for o in oc_l))[:4],
    "itens_det": [{"item": str(x.get("Campo27") or "")[:80], "qtd": str(x.get("Campo28") or ""), "un": str(x.get("Campo38") or ""), "valor": _r2(_f(x.get("Campo30")))} for x in v[:20]]})
  h_rc.sort(key=lambda x: x["data"], reverse=True)
  h_rc = h_rc[:LIM]

  # ---------------- Historico de Spend ----------------
  ocs_j = [o for o in ocs if (not limite) or _janela(_dt(o.get("Campo37")))]
  val_rc = [r for r in rc_ok if "reprov" not in _low(r.get("Campo33"))]
  por_mes = {}
  for r in val_rc:
   m = _d(r.get("Campo34"))[:7]
   if m:
    e = por_mes.setdefault(m, {"mes": m, "rcs": 0, "solicitado": 0.0, "ocs": 0, "valor_oc": 0.0})
    e["rcs"] += 1
    e["solicitado"] += _f(r.get("Campo30"))
  for o in ocs_j:
   m = _d(o.get("Campo37"))[:7]
   if m:
    e = por_mes.setdefault(m, {"mes": m, "rcs": 0, "solicitado": 0.0, "ocs": 0, "valor_oc": 0.0})
    e["ocs"] += 1
    e["valor_oc"] += _f(o.get("Campo41"))
  s_mes = sorted(por_mes.values(), key=lambda x: x["mes"])
  for e in s_mes:
   e["solicitado"] = _r2(e["solicitado"])
   e["valor_oc"] = _r2(e["valor_oc"])
  por_cat = {}
  for r in val_rc:
   k = str(r.get("Campo37") or "").strip() or "(sem categoria)"
   e = por_cat.setdefault(k, {"categoria": k, "rcs": 0, "solicitado": 0.0, "ocs": 0, "valor_oc": 0.0})
   e["rcs"] += 1
   e["solicitado"] += _f(r.get("Campo30"))
  for o in ocs_j:
   k = rfq_cat.get(str(o.get("Campo27") or "").strip()) or "(sem categoria)"
   e = por_cat.setdefault(k, {"categoria": k, "rcs": 0, "solicitado": 0.0, "ocs": 0, "valor_oc": 0.0})
   e["ocs"] += 1
   e["valor_oc"] += _f(o.get("Campo41"))
  s_cat = sorted(por_cat.values(), key=lambda x: -x["solicitado"])
  for e in s_cat:
   e["solicitado"] = _r2(e["solicitado"])
   e["valor_oc"] = _r2(e["valor_oc"])
  por_f = {}
  for o in ocs_j:
   k = str(o.get("Campo31") or "").strip() or "(sem fornecedor)"
   e = por_f.setdefault(k, {"fornecedor": k, "ocs": 0, "valor_oc": 0.0, "ultima": ""})
   e["ocs"] += 1
   e["valor_oc"] += _f(o.get("Campo41"))
   dd = _d(o.get("Campo37"))
   if dd > e["ultima"]:
    e["ultima"] = dd
  s_forn = sorted(por_f.values(), key=lambda x: -x["valor_oc"])
  for e in s_forn:
   e["valor_oc"] = _r2(e["valor_oc"])
  por_cc = {}
  for r in val_rc:
   k = str(r.get("Campo31") or "").strip() or "(sem centro de custo)"
   e = por_cc.setdefault(k, {"cc": k, "rcs": 0, "solicitado": 0.0})
   e["rcs"] += 1
   e["solicitado"] += _f(r.get("Campo30"))
  s_cc = sorted(por_cc.values(), key=lambda x: -x["solicitado"])
  for e in s_cc:
   e["solicitado"] = _r2(e["solicitado"])
  rc_item = {}
  for r in rc_ok:
   rc_item[str(r.get("Campo26") or "")] = str(r.get("Campo27") or "")
  livro = []
  for o in ocs_j:
   livro.append({"oc": str(o.get("Campo26") or ""), "rfq": _pac(str(o.get("Campo27") or "")), "rc": str(o.get("Campo28") or ""), "item": str(o.get("Campo29") or "")[:70],
    "fornecedor": str(o.get("Campo31") or ""), "status": str(o.get("Campo35") or ""), "valor": _r2(_f(o.get("Campo41"))), "data": _d(o.get("Campo37")),
    "erro": str(o.get("Campo40") or "")[:80]})
  livro.sort(key=lambda x: x["data"], reverse=True)
  tot_sol = sum(e["solicitado"] for e in s_mes)
  tot_oc = sum(e["valor_oc"] for e in s_mes)
  n_rc = len([x for x in h_rc if x["grupo"] != "reprovada"])
  dados = {"periodo_dias": dias, "gerado_em": agora.strftime("%Y-%m-%d %H:%M:%S"),
   "rfqs": h_rfq, "rcs": h_rc,
   "spend": {"kpis": {"solicitado": _r2(tot_sol), "valor_oc": _r2(tot_oc), "ocs": len(ocs_j), "rcs": n_rc,
     "ticket_medio": _r2(tot_sol / n_rc) if n_rc else 0, "comprado_pct": round(tot_oc / tot_sol * 100, 1) if tot_sol else 0},
    "por_mes": s_mes[-36:], "por_categoria": s_cat[:50], "por_fornecedor": s_forn[:50], "por_cc": s_cc[:50], "ocs": livro[:LIM]}}
  out["dados_json"] = _j.dumps(dados, ensure_ascii=False)
  out["ok"] = "S"
 except Exception as e:
  out["erro"] = str(e)[:300]
 return out
resultado = logica(memoria)
'''

HISTORICOS = _HEAD + _BODY

if __name__ == "__main__":
    compile(HISTORICOS.split("\n", 1)[1], "<Historicos>", "exec")
    HISTORICOS.encode("cp1252")
    print("compile OK + cp1252 OK:", len(HISTORICOS), "bytes")
