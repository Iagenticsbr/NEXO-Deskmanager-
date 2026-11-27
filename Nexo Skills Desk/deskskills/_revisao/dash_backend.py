# -*- coding: utf-8 -*-
"""Backend da acao 'Dashboards' do Maestro 8704 (Sala de Comando do master).
Protegida por ctx HMAC + email em nx_masters. Uma leitura por tabela. Tolerante a dados faltantes.
Tudo ANINHADO em logica() (o runtime do Maestro nao enxerga funcoes de modulo)."""

DASHBOARDS = r'''#python,resultado!
def logica(memoria):
 import requests, json as _j, datetime, time as _t
 b = memoria.get("BEGIN_init", {}) or {}
 token = memoria.get("PARSE_Authorization", {}).get("Authorization", "")
 H = {"Authorization": token, "Content-Type": "application/json"}
 def _negar(m):
  return {"ok": "N", "erro": m, "dados_json": ""}
 def _guard():
  import base64, hmac, hashlib
  cfg = memoria.get("PARSE_ConfigNX", {}) or {}
  sec = str(cfg.get("nx_secret") or "")
  masters = [x.strip().lower() for x in str(cfg.get("nx_masters") or "").split(",") if x.strip()]
  ctx = str(b.get("ctx") or "")
  if not sec or "." not in ctx:
   return None
  part, sig = ctx.rsplit(".", 1)
  esp = base64.urlsafe_b64encode(hmac.new(sec.encode(), ("nx1." + part).encode(), hashlib.sha256).digest()).decode().rstrip("=")
  if not hmac.compare_digest(esp, sig):
   return None
  try:
   dd = _j.loads(base64.urlsafe_b64decode(part + "=" * (-len(part) % 4)).decode())
  except Exception:
   return None
  if int(dd.get("x", 0)) < _t.time():
   return None
  email = str(dd.get("e", "")).strip().lower()
  if email and email in masters:
   return email
  if email:
   try:
    rr = requests.post("https://api.desk.ms/TablesMaestro21/lista", headers=H, json={"Pesquisa": "PERFIL:" + email, "Ativo": "1"}, timeout=30)
    linhas = [x for x in ((rr.json() or {}).get("root") or []) if x.get("Campo27") == "PerfilAcesso" and str(x.get("Campo26", "")) == "PERFIL:" + email]
    linhas.sort(key=lambda x: (str(x.get("Campo29", "")), int(x.get("Chave") or 0)))
    if linhas:
     pf = _j.loads(linhas[-1].get("Campo31") or "{}")
     if str(pf.get("ativo", "S")).upper() != "N" and "master" in (pf.get("perfis") or []):
      return email
   except Exception:
    pass
  return None
 quem = _guard()
 if not quem:
  return {"ok": "N", "erro": "Voce nao tem permissao para esta acao."}
 def _rows(tid):
  try:
   r = requests.post("https://api.desk.ms/TablesMaestro%d/lista" % tid, headers=H, json={"Pesquisa": "", "Ativo": "1"}, timeout=35)
   return (r.json() or {}).get("root") or []
  except Exception:
   return []
 def _f(v):
  try:
   s = str(v).strip().replace("R$", "").replace(" ", "")
   if not s:
    return 0.0
   if "," in s and "." in s:
    s = s.replace(".", "").replace(",", ".")
   elif "," in s:
    s = s.replace(",", ".")
   return float(s)
  except Exception:
   return 0.0
 def _dt(v):
  s = str(v or "").strip()
  if not s:
   return None
  for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d", "%d/%m/%Y %H:%M:%S", "%d/%m/%Y", "%Y-%m-%dT%H:%M:%S"):
   try:
    return datetime.datetime.strptime(s[:len(fmt) + 2] if "T" not in fmt else s[:19], fmt)
   except Exception:
    continue
  return None
 agora = datetime.datetime.now()
 try:
  dias = int(b.get("dias") or 0)
 except Exception:
  dias = 0
 limite = (agora - datetime.timedelta(days=dias)) if dias > 0 else None
 def _janela(dt):
  if limite is None:
   return True
  return (dt is not None) and (dt >= limite)
 out = {"ok": "N", "erro": "", "dados_json": ""}
 try:
  rcs = _rows(1)
  rfqs = _rows(26)
  convites = _rows(6)
  propostas = _rows(7)
  ocs = _rows(11)
  SLA_ALVO = 7

  # ---- filtro de janela por data de criacao (RC Campo34 / RFQ Campo35 / OC Campo37) ----
  rcs_f = [r for r in rcs if _janela(_dt(r.get("Campo34")))] if limite else rcs
  rfqs_f = [r for r in rfqs if _janela(_dt(r.get("Campo35")))] if limite else rfqs
  ocs_f = [o for o in ocs if _janela(_dt(o.get("Campo37")))] if limite else ocs
  rfq_cods = set(str(r.get("Campo27") or "").strip() for r in rfqs_f if str(r.get("Campo27") or "").strip())
  convites_f = [c for c in convites if (not limite) or str(c.get("Campo26") or "").strip() in rfq_cods]
  propostas_f = [p for p in propostas if (not limite) or str(p.get("Campo26") or "").strip() in rfq_cods]

  def _status(v):
   return str(v or "").strip()
  def _low(v):
   return str(v or "").strip().lower()

  # ---- 1. KPIs ----
  rcs_total = len(rcs_f)
  rcs_aguard = sum(1 for r in rcs_f if _low(r.get("Campo33")) in ("aguardando aprovacao", "aguardando aprovacao", "aberto", "em aprovacao", "pendente", "aguardando"))
  # cotacoes finalizadas = RFQ com status final (aprovado/concluido/fechado/cancelado) ; andamento = o resto
  def _rfq_final(st):
   return _low(st) in ("aprovado", "concluido", "concluida", "fechado", "fechada", "finalizado", "finalizada", "cancelado", "cancelada", "oc gerada")
  cot_fim = sum(1 for r in rfqs_f if _rfq_final(r.get("Campo33")))
  cot_and = len(rfqs_f) - cot_fim
  ocs_total = len(ocs_f)
  valor_total_oc = round(sum(_f(o.get("Campo41")) for o in ocs_f), 2)

  # ---- saving por cotacao (proposta vencedora: Campo33='Vencedora', Campo34 orig, Campo35 fechado) ----
  venc = {}
  for p in propostas_f:
   if _low(p.get("Campo33")) == "vencedora":
    cod = str(p.get("Campo26") or "").strip()
    orig = _f(p.get("Campo34"))
    fechado = _f(p.get("Campo35")) or orig
    venc[cod] = {"orig": orig, "fechado": fechado}
  rfq_info = {}
  for r in rfqs_f:
   cod = str(r.get("Campo27") or "").strip()
   if cod:
    rfq_info[cod] = {"item": r.get("Campo28") or "", "cat": r.get("Campo38") or "(sem categoria)", "estimado": _f(r.get("Campo31")), "qtd": _f(r.get("Campo29")) or 1, "status": _status(r.get("Campo33")), "rc": str(r.get("Campo26") or "").strip(), "criada": _dt(r.get("Campo35"))}

  saving_por_cot = []
  saving_total = 0.0
  base_total = 0.0
  sav_por_cat = {}
  for cod, v in venc.items():
   info = rfq_info.get(cod, {})
   qtd = info.get("qtd") or 1
   # proposta: Campo34/35 sao preco unitario -> totaliza por qtd quando houver
   orig_t = v["orig"] * qtd if v["orig"] else info.get("estimado", 0.0)
   fech_t = v["fechado"] * qtd if v["fechado"] else orig_t
   sav = orig_t - fech_t
   if orig_t <= 0 and fech_t <= 0:
    continue
   saving_total += sav
   base_total += orig_t
   cat = info.get("cat") or "(sem categoria)"
   sc = sav_por_cat.setdefault(cat, {"categoria": cat, "estimado": 0.0, "fechado": 0.0, "saving": 0.0})
   sc["estimado"] += orig_t
   sc["fechado"] += fech_t
   sc["saving"] += sav
   saving_por_cot.append({"rfq": cod, "item": info.get("item", ""), "estimado": round(orig_t, 2), "fechado": round(fech_t, 2), "saving": round(sav, 2), "saving_pct": round((sav / orig_t * 100) if orig_t > 0 else 0, 1)})
  saving_por_cot.sort(key=lambda x: -x["saving"])
  saving_total = round(saving_total, 2)
  saving_pct = round((saving_total / base_total * 100) if base_total > 0 else 0, 1)
  sav_cat_list = sorted(sav_por_cat.values(), key=lambda x: -x["saving"])
  for s in sav_cat_list:
   s["estimado"] = round(s["estimado"], 2); s["fechado"] = round(s["fechado"], 2); s["saving"] = round(s["saving"], 2)
   s["saving_pct"] = round((s["saving"] / s["estimado"] * 100) if s["estimado"] > 0 else 0, 1)
  saving_nota = ""
  if not saving_por_cot:
   saving_nota = "Ainda nao ha propostas vencedoras com valor negociado registrado; o saving aparece quando uma cotacao e fechada."

  # ---- convites por RFQ: convidados / respondidos / SLA ----
  conv_por_rfq = {}
  for c in convites_f:
   cod = str(c.get("Campo26") or "").strip()
   d = conv_por_rfq.setdefault(cod, {"convidados": 0, "respondidos": 0})
   d["convidados"] += 1
   if _low(c.get("Campo34")) in ("respondido", "homologado") or str(c.get("Campo37") or "").strip():
    d["respondidos"] += 1
  oc_por_rfq = {}
  for o in ocs_f:
   oc_por_rfq[str(o.get("Campo27") or "").strip()] = o.get("Campo26") or ""

  negoc_and = []
  negoc_fim = []
  sla_dias_list = []
  cot_fora_sla = 0
  for cod, info in rfq_info.items():
   cv = conv_por_rfq.get(cod, {"convidados": 0, "respondidos": 0})
   oc = oc_por_rfq.get(cod, "")
   final = _rfq_final(info.get("status"))
   criada = info.get("criada")
   # fim da negociacao: data da OC quando houver, senao agora
   fim = None
   for o in ocs_f:
    if str(o.get("Campo27") or "").strip() == cod:
     fim = _dt(o.get("Campo37")); break
   ref = fim or agora
   dias_aberto = (ref - criada).days if criada else None
   estourou = "S" if (dias_aberto is not None and dias_aberto > SLA_ALVO) else "N"
   if final and dias_aberto is not None:
    sla_dias_list.append(dias_aberto)
    if estourou == "S":
     cot_fora_sla += 1
   reg = {"rfq": cod, "item": info.get("item", ""), "categoria": info.get("cat", ""), "convidados": cv["convidados"], "respondidos": cv["respondidos"], "dias_em_aberto": dias_aberto if dias_aberto is not None else 0, "status": info.get("status", ""), "oc": oc, "sla_alvo": SLA_ALVO, "sla_estourou": estourou}
   (negoc_fim if final else negoc_and).append(reg)
  negoc_and.sort(key=lambda x: -(x["dias_em_aberto"] or 0))
  negoc_fim.sort(key=lambda x: -(x["dias_em_aberto"] or 0))
  sla_medio = round(sum(sla_dias_list) / len(sla_dias_list), 1) if sla_dias_list else 0

  # ---- 2. uso por area (centro de custo) e categoria + por usuario ----
  def _agg(rows, campo_chave, campo_valor):
   d = {}
   for r in rows:
    k = str(r.get(campo_chave) or "").strip() or "(sem info)"
    e = d.setdefault(k, {"nome": k, "rcs": 0, "valor": 0.0})
    e["rcs"] += 1
    e["valor"] += _f(r.get(campo_valor))
   return d
  area_cc = _agg(rcs_f, "Campo31", "Campo30")
  area_cat = _agg(rcs_f, "Campo37", "Campo30")
  tot_valor_rc = sum(e["valor"] for e in area_cc.values()) or 1
  def _topn(d, n=15):
   lst = sorted(d.values(), key=lambda x: -x["rcs"])
   for e in lst:
    e["valor"] = round(e["valor"], 2)
    e["pct"] = round(e["valor"] / tot_valor_rc * 100, 1)
   return lst[:n]
  uso_cc = _topn(area_cc)
  uso_cat = _topn(area_cat)

  usuarios = {}
  for r in rcs_f:
   u = str(r.get("Campo32") or "").strip() or "(sem solicitante)"
   e = usuarios.setdefault(u, {"nome": u, "rcs": 0, "valor": 0.0, "ultima_atividade": ""})
   e["rcs"] += 1
   e["valor"] += _f(r.get("Campo30"))
   dt = _dt(r.get("Campo34"))
   if dt:
    cur = e["ultima_atividade"]
    nova = dt.strftime("%Y-%m-%d %H:%M:%S")
    if not cur or nova > cur:
     e["ultima_atividade"] = nova
  uso_user = sorted(usuarios.values(), key=lambda x: -x["rcs"])[:15]
  for e in uso_user:
   e["valor"] = round(e["valor"], 2)

  # ---- 5. estrategico ----
  # spend por categoria = valor de OC por categoria da RFQ correspondente
  rfq_cat = {cod: info.get("cat") for cod, info in rfq_info.items()}
  spend_cat = {}
  fornecedores = {}
  for o in ocs_f:
   cod_rfq = str(o.get("Campo27") or "").strip()
   val = _f(o.get("Campo41"))
   cat = rfq_cat.get(cod_rfq) or "(sem categoria)"
   spend_cat[cat] = spend_cat.get(cat, 0.0) + val
   forn = str(o.get("Campo31") or "").strip() or "(sem fornecedor)"
   fornecedores[forn] = fornecedores.get(forn, 0.0) + val
  spend_cat_list = sorted(([{"categoria": k, "valor": round(v, 2)} for k, v in spend_cat.items()]), key=lambda x: -x["valor"])
  forn_list = sorted(([{"fornecedor": k, "valor": round(v, 2)} for k, v in fornecedores.items()]), key=lambda x: -x["valor"])
  top5_forn = forn_list[:5]
  total_oc_val = sum(f["valor"] for f in forn_list) or 1
  conc_top3 = round(sum(f["valor"] for f in forn_list[:3]) / total_oc_val * 100, 1)

  # ciclo medio RC->OC
  rc_data = {}
  for r in rcs_f:
   cod = str(r.get("Campo26") or "").strip()
   if cod:
    rc_data[cod] = _dt(r.get("Campo34"))
  ciclos = []
  for o in ocs_f:
   cod_rc = str(o.get("Campo28") or "").strip()
   d_oc = _dt(o.get("Campo37"))
   d_rc = rc_data.get(cod_rc)
   if d_rc and d_oc and d_oc >= d_rc:
    ciclos.append((d_oc - d_rc).days)
  ciclo_medio = round(sum(ciclos) / len(ciclos), 1) if ciclos else 0

  # taxa de aprovacao de RCs
  rc_aprov = sum(1 for r in rcs_f if _low(r.get("Campo33")) in ("aprovado", "aprovada"))
  rc_repr = sum(1 for r in rcs_f if _low(r.get("Campo33")) in ("reprovado", "reprovada", "rejeitado", "recusado"))
  taxa_aprov = round(rc_aprov / (rc_aprov + rc_repr) * 100, 1) if (rc_aprov + rc_repr) > 0 else (100.0 if rc_aprov else 0.0)

  # funil
  funil = [
   {"etapa": "RC", "qtd": rcs_total},
   {"etapa": "Aprovadas (alcada)", "qtd": rc_aprov},
   {"etapa": "RFQ", "qtd": len(rfqs_f)},
   {"etapa": "OC", "qtd": ocs_total},
  ]
  for i in range(len(funil)):
   base = funil[i - 1]["qtd"] if i > 0 else funil[0]["qtd"]
   funil[i]["conv_pct"] = round(funil[i]["qtd"] / base * 100, 1) if base > 0 else 0

  # insights por regra
  insights = []
  if spend_cat_list and total_oc_val > 0:
   top = spend_cat_list[0]
   pct = round(top["valor"] / total_oc_val * 100, 0)
   if pct >= 1:
    insights.append("%.0f%% do gasto em OC esta concentrado na categoria %s." % (pct, top["categoria"]))
  if cot_fora_sla > 0:
   insights.append("%d cotacao(oes) finalizada(s) estouraram o SLA de %d dias." % (cot_fora_sla, SLA_ALVO))
  if conc_top3 and len(forn_list) >= 1:
   insights.append("Os 3 maiores fornecedores concentram %.0f%% do valor de OC." % conc_top3)
  if saving_total > 0:
   insights.append("Saving acumulado de R$ %s (%.1f%%) nas cotacoes fechadas." % ("{:,.2f}".format(saving_total).replace(",", "X").replace(".", ",").replace("X", "."), saving_pct))
  if rcs_aguard > 0:
   insights.append("%d RC(s) aguardando aprovacao no momento." % rcs_aguard)
  insights = insights[:3] if len(insights) >= 3 else insights

  dados = {
   "periodo_dias": dias,
   "gerado_em": agora.strftime("%Y-%m-%d %H:%M:%S"),
   "kpis": {
    "rcs_total": rcs_total,
    "rcs_aguardando_aprovacao": rcs_aguard,
    "cotacoes_em_andamento": cot_and,
    "cotacoes_finalizadas": cot_fim,
    "ocs_total": ocs_total,
    "valor_total_oc": valor_total_oc,
    "saving_total": saving_total,
    "saving_pct": saving_pct,
    "sla_medio_dias": sla_medio,
    "cotacoes_fora_do_sla": cot_fora_sla,
   },
   "uso_por_area": {"centro_custo": uso_cc, "categoria": uso_cat},
   "uso_por_usuario": uso_user,
   "saving": {"por_cotacao": saving_por_cot[:50], "por_categoria": sav_cat_list, "nota": saving_nota},
   "negociacoes": {"em_andamento": negoc_and[:50], "finalizadas": negoc_fim[:50], "sla_alvo_dias": SLA_ALVO, "sla_regra": "7 dias corridos da criacao da RFQ ate a OC (ou ate hoje, se em aberto)."},
   "estrategico": {
    "spend_por_categoria": spend_cat_list,
    "top_fornecedores": top5_forn,
    "concentracao_top3_pct": conc_top3,
    "ciclo_medio_rc_oc_dias": ciclo_medio,
    "taxa_aprovacao_rc_pct": taxa_aprov,
    "funil": funil,
    "insights": insights,
   },
  }
  out["dados_json"] = _j.dumps(dados, ensure_ascii=False)
  out["ok"] = "S"
 except Exception as e:
  out["erro"] = str(e)[:300]
 return out
resultado = logica(memoria)
'''
