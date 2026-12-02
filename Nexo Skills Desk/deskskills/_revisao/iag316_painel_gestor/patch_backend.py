# -*- coding: utf-8 -*-
"""Gera o PARSE_Dashboards novo (8543) a partir do original em live/.

Acrescenta o bloco "gestor" (painel do gestor, IAG-316) sem mexer no que ja existe:
- filtros opcionais por categoria e comprador (parametros "categoria" e "comprador");
- 8 indicadores do periodo atual e do periodo anterior (mesmo tamanho);
- metas (padrao no codigo, sobrescritas pelo evento T21 "CFG:metas_painel" se existir);
- serie mensal (12 meses), equipe por comprador, pendencias que precisam de decisao.
uso: python patch_backend.py  -> novo/PARSE_Dashboards.txt
"""
import os

AQUI = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(AQUI, "live", "PARSE_Dashboards.txt"), encoding="utf-8").read()
import sys as _sys
_sys.path.insert(0, AQUI)
import periodo_bloco
src = periodo_bloco.aplica(src, "PARSE_Dashboards")

# 1) filtros: logo depois do filtro de janela
ANCORA_FILTRO = "  propostas_f = [p for p in propostas if (not limite) or str(p.get(\"Campo26\") or \"\").strip() in rfq_cods]\n"
assert src.count(ANCORA_FILTRO) == 1, "ancora do filtro nao encontrada"
FILTRO = ANCORA_FILTRO + r'''
  # ---- filtros do painel do gestor (categoria / comprador) ----
  f_cat = str(b.get("categoria") or "").strip()
  f_comp = str(b.get("comprador") or "").strip().lower()
  opc_cat = sorted(set([str(r.get("Campo38") or "").strip() for r in rfqs] + [str(r.get("Campo37") or "").strip() for r in rcs]) - set([""]))
  opc_comp = sorted(set([str(r.get("Campo53") or "").strip() for r in rfqs]) - set([""]))
  def _ok_rfq(r):
   if f_cat and str(r.get("Campo38") or "").strip() != f_cat:
    return False
   if f_comp and str(r.get("Campo53") or "").strip().lower() != f_comp:
    return False
   return True
  if f_cat or f_comp:
   rfqs = [r for r in rfqs if _ok_rfq(r)]
   rfq_all_cods = set(str(r.get("Campo27") or "").strip() for r in rfqs)
   rc_de_rfq = set(str(r.get("Campo26") or "").strip() for r in rfqs)
   if f_comp:
    rcs = [r for r in rcs if str(r.get("Campo26") or "").strip() in rc_de_rfq]
   if f_cat:
    rcs = [r for r in rcs if str(r.get("Campo37") or "").strip() == f_cat]
   convites = [c for c in convites if str(c.get("Campo26") or "").strip() in rfq_all_cods]
   propostas = [p for p in propostas if str(p.get("Campo26") or "").strip() in rfq_all_cods]
   ocs = [o for o in ocs if str(o.get("Campo27") or "").strip() in rfq_all_cods]
   rcs_f = [r for r in rcs if _janela(_dt(r.get("Campo34")))] if limite else rcs
   rfqs_f = [r for r in rfqs if _janela(_dt(r.get("Campo35")))] if limite else rfqs
   ocs_f = [o for o in ocs if _janela(_dt(o.get("Campo37")))] if limite else ocs
   rfq_cods = set(str(r.get("Campo27") or "").strip() for r in rfqs_f if str(r.get("Campo27") or "").strip())
   convites_f = [c for c in convites if str(c.get("Campo26") or "").strip() in rfq_cods]
   propostas_f = [p for p in propostas if str(p.get("Campo26") or "").strip() in rfq_cods]
'''
src = src.replace(ANCORA_FILTRO, FILTRO)

# 2) bloco gestor: antes de montar "dados"
ANCORA_DADOS = "  dados = {\n   \"periodo_dias\": dias,\n"
assert src.count(ANCORA_DADOS) == 1, "ancora de dados nao encontrada"
GESTOR = r'''  # ==== Painel do gestor (IAG-316) ====
  METAS = {"valor_oc": None, "saving_pct": [5, "min"], "sob_gestao_pct": [80, "min"], "fora_processo_pct": [10, "max"],
           "ciclo_dias": [15, "max"], "sla_pct": [90, "min"], "backlog_atrasado": [0, "max"], "aprovacao_pct": None}
  metas_origem = "padrao"
  try:
   rr = requests.post("https://api.desk.ms/TablesMaestro21/lista", headers=H, json={"Pesquisa": "CFG:metas_painel", "Ativo": "1"}, timeout=20)
   lm = [x for x in ((rr.json() or {}).get("root") or []) if str(x.get("Campo26") or "") == "CFG:metas_painel"]
   lm.sort(key=lambda x: int(x.get("Chave") or 0))
   if lm:
    cfgm = _j.loads(lm[-1].get("Campo31") or "{}")
    for km, vm in cfgm.items():
     if km in METAS:
      METAS[km] = vm
    metas_origem = "config"
  except Exception:
   pass

  n_prop = {}
  for p in propostas:
   cp = str(p.get("Campo26") or "").strip()
   n_prop[cp] = n_prop.get(cp, 0) + 1
  venc_all = {}
  for p in propostas:
   if _low(p.get("Campo33")) == "vencedora":
    cp = str(p.get("Campo26") or "").strip()
    o1 = _f(p.get("Campo34"))
    venc_all[cp] = {"orig": o1, "fechado": _f(p.get("Campo35")) or o1}
  rc_dt_all = {}
  for r in rcs:
   cr = str(r.get("Campo26") or "").strip()
   if cr:
    rc_dt_all[cr] = _dt(r.get("Campo34"))
  oc_dt_rfq = {}
  for o in ocs:
   cq = str(o.get("Campo27") or "").strip()
   if cq and cq not in oc_dt_rfq:
    oc_dt_rfq[cq] = _dt(o.get("Campo37"))

  def _entre(dt, ini, fim):
   return dt is not None and (ini is None or dt >= ini) and dt < fim

  def _core(ini, fim):
   R = [r for r in rcs if _entre(_dt(r.get("Campo34")), ini, fim)]
   Q = [r for r in rfqs if _entre(_dt(r.get("Campo35")), ini, fim)]
   O = [o for o in ocs if _entre(_dt(o.get("Campo37")), ini, fim)]
   v_oc = sum(_f(o.get("Campo41")) for o in O)
   sv = 0.0
   bs = 0.0
   n_sla = 0
   n_fin = 0
   for r in Q:
    cq = str(r.get("Campo27") or "").strip()
    w = venc_all.get(cq)
    if w:
     qt = _f(r.get("Campo29")) or 1
     ot = w["orig"] * qt if w["orig"] else _f(r.get("Campo31"))
     ft = w["fechado"] * qt if w["fechado"] else ot
     if ot > 0 or ft > 0:
      sv += ot - ft
      bs += ot
    if _rfq_final(r.get("Campo33")):
     cr = _dt(r.get("Campo35"))
     if cr:
      n_fin += 1
      if ((oc_dt_rfq.get(cq) or agora) - cr).days <= SLA_ALVO:
       n_sla += 1
   cic = []
   for o in O:
    d_rc = rc_dt_all.get(str(o.get("Campo28") or "").strip())
    d_oc = _dt(o.get("Campo37"))
    if d_rc and d_oc and d_oc >= d_rc:
     cic.append((d_oc - d_rc).days)
   ap = sum(1 for r in R if _low(r.get("Campo33")) in ("aprovado", "aprovada"))
   rp = sum(1 for r in R if _low(r.get("Campo33")) in ("reprovado", "reprovada", "rejeitado", "recusado"))
   v_gest = sum(_f(o.get("Campo41")) for o in O if n_prop.get(str(o.get("Campo27") or "").strip(), 0) >= 2)
   fora = sum(1 for o in O if not str(o.get("Campo27") or "").strip() or not str(o.get("Campo28") or "").strip())
   return {
    "rcs": len(R), "rfqs": len(Q), "ocs": len(O),
    "valor_oc": round(v_oc, 2),
    "saving": round(sv, 2),
    "saving_pct": round(sv / bs * 100, 1) if bs > 0 else None,
    "sob_gestao_pct": round(v_gest / v_oc * 100, 1) if v_oc > 0 else None,
    "fora_processo_pct": round(fora / len(O) * 100, 1) if O else None,
    "ciclo_dias": round(sum(cic) / len(cic), 1) if cic else None,
    "sla_pct": round(n_sla / n_fin * 100, 1) if n_fin else None,
    "aprovacao_pct": round(ap / (ap + rp) * 100, 1) if (ap + rp) else None,
   }

  fim_at = fim_per or (agora + datetime.timedelta(seconds=1))
  g_atual = _core(limite, fim_at)
  g_ant = None
  ini_ant = None
  if limite is not None:
   ini_ant = limite - datetime.timedelta(days=dias)
   g_ant = _core(ini_ant, limite)
  if g_atual.get("ciclo_dias") is not None:
   ciclo_medio = g_atual["ciclo_dias"]

  # pendencias: situacao de hoje (nao depende do periodo)
  AGUARD = ("aguardando aprovacao", "aberto", "em aprovacao", "pendente", "aguardando")
  pend = []
  for r in rcs:
   if _low(r.get("Campo33")) in AGUARD:
    d0 = _dt(r.get("Campo34"))
    dd = (agora - d0).days if d0 else 0
    if dd >= 3:
     pend.append({"tipo": "RC aguardando aprova\u00e7\u00e3o", "codigo": str(r.get("Campo26") or ""), "item": str(r.get("Campo27") or ""),
                  "responsavel": str(r.get("Campo42") or r.get("Campo50") or "") or "(sem aprovador)", "dias": dd, "valor": round(_f(r.get("Campo30")), 2)})
  for r in rfqs:
   if not _rfq_final(r.get("Campo33")):
    d0 = _dt(r.get("Campo35"))
    dd = (agora - d0).days if d0 else 0
    if dd > SLA_ALVO:
     pend.append({"tipo": "Cota\u00e7\u00e3o fora do SLA", "codigo": str(r.get("Campo27") or ""), "item": str(r.get("Campo28") or ""),
                  "responsavel": str(r.get("Campo53") or "") or "(sem comprador)", "dias": dd, "valor": round(_f(r.get("Campo31")), 2)})
  for o in ocs:
   if _low(o.get("Campo35")) == "erro erp":
    d0 = _dt(o.get("Campo37"))
    pend.append({"tipo": "OC com erro no ERP", "codigo": str(o.get("Campo26") or ""), "item": str(o.get("Campo29") or ""),
                 "responsavel": str(o.get("Campo36") or "") or "(sem aprovador)", "dias": (agora - d0).days if d0 else 0, "valor": round(_f(o.get("Campo41")), 2)})
  pend.sort(key=lambda x: -(x.get("dias") or 0))
  backlog_rc = sum(1 for r in rcs if _low(r.get("Campo33")) in AGUARD)
  backlog_rfq = sum(1 for r in rfqs if not _rfq_final(r.get("Campo33")))
  g_atual["backlog"] = backlog_rc + backlog_rfq
  g_atual["backlog_rc"] = backlog_rc
  g_atual["backlog_rfq"] = backlog_rfq
  g_atual["backlog_atrasado"] = len(pend)

  # serie mensal: ultimos 12 meses
  mensal = []
  ano, mes = agora.year, agora.month
  meses_ref = []
  for i in range(12):
   meses_ref.append((ano, mes))
   mes -= 1
   if mes == 0:
    mes = 12
    ano -= 1
  for (a1, m1) in reversed(meses_ref):
   ini_m = datetime.datetime(a1, m1, 1)
   fim_m = datetime.datetime(a1 + 1, 1, 1) if m1 == 12 else datetime.datetime(a1, m1 + 1, 1)
   cm = _core(ini_m, fim_m)
   cm["mes"] = "%04d-%02d" % (a1, m1)
   mensal.append(cm)

  # equipe por comprador (cotacoes criadas no periodo)
  eq = {}
  for r in rfqs_f:
   nm = str(r.get("Campo53") or "").strip() or "(sem comprador)"
   e = eq.setdefault(nm, {"comprador": nm, "abertas": 0, "concluidas": 0, "atrasadas": 0, "no_sla": 0, "ciclo_soma": 0, "ciclo_n": 0, "saving": 0.0, "valor_oc": 0.0})
   cq = str(r.get("Campo27") or "").strip()
   cr = _dt(r.get("Campo35"))
   ref = oc_dt_rfq.get(cq) or agora
   dd = (ref - cr).days if cr else 0
   if _rfq_final(r.get("Campo33")):
    e["concluidas"] += 1
    if dd <= SLA_ALVO:
     e["no_sla"] += 1
    if oc_dt_rfq.get(cq) and cr:
     e["ciclo_soma"] += dd
     e["ciclo_n"] += 1
   else:
    e["abertas"] += 1
    if dd > SLA_ALVO:
     e["atrasadas"] += 1
   w = venc_all.get(cq)
   if w:
    qt = _f(r.get("Campo29")) or 1
    ot = w["orig"] * qt if w["orig"] else _f(r.get("Campo31"))
    ft = w["fechado"] * qt if w["fechado"] else ot
    e["saving"] += ot - ft
  for o in ocs_f:
   cq = str(o.get("Campo27") or "").strip()
   for r in rfqs_f:
    if str(r.get("Campo27") or "").strip() == cq:
     nm = str(r.get("Campo53") or "").strip() or "(sem comprador)"
     if nm in eq:
      eq[nm]["valor_oc"] += _f(o.get("Campo41"))
     break
  equipe = []
  for e in eq.values():
   e["ciclo_dias"] = round(e["ciclo_soma"] / e["ciclo_n"], 1) if e["ciclo_n"] else None
   e["sla_pct"] = round(e["no_sla"] / e["concluidas"] * 100, 1) if e["concluidas"] else None
   e["saving"] = round(e["saving"], 2)
   e["valor_oc"] = round(e["valor_oc"], 2)
   del e["ciclo_soma"]
   del e["ciclo_n"]
   equipe.append(e)
  equipe.sort(key=lambda x: -(x["abertas"] + x["concluidas"]))

  gestor = {
   "atual": g_atual, "anterior": g_ant, "metas": METAS, "metas_origem": metas_origem,
   "periodo": {"ini": limite.strftime("%Y-%m-%d") if limite else "", "fim": ((fim_per - datetime.timedelta(days=1)) if fim_per else agora).strftime("%Y-%m-%d"),
               "personalizado": "S" if fim_per else "N",
               "ant_ini": ini_ant.strftime("%Y-%m-%d") if ini_ant else "", "ant_fim": (limite - datetime.timedelta(days=1)).strftime("%Y-%m-%d") if limite else ""},
   "mensal": mensal, "equipe": equipe[:30], "pendencias": pend[:30], "pendencias_total": len(pend),
   "opcoes": {"categorias": opc_cat[:200], "compradores": opc_comp[:200]},
   "filtros": {"categoria": f_cat, "comprador": str(b.get("comprador") or "").strip()},
   "sla_alvo_dias": SLA_ALVO,
  }
'''
src = src.replace(ANCORA_DADOS, GESTOR + ANCORA_DADOS)

# 2b) funil por coorte (pedido 02/12): parte das RCs abertas no periodo e conta ate onde cada uma chegou
ANCORA_FUNIL = '''  funil = [
   {"etapa": "RC", "qtd": rcs_total},
   {"etapa": "Aprovadas (alcada)", "qtd": rc_aprov},
   {"etapa": "RFQ", "qtd": len(rfqs_f)},
   {"etapa": "OC", "qtd": ocs_total},
  ]
'''
assert src.count(ANCORA_FUNIL) == 1, "ancora do funil nao encontrada"
FUNIL = '''  # funil por coorte (IAG-316): RCs abertas no periodo e ate onde cada uma chegou
  coorte = set(str(r.get("Campo26") or "").strip() for r in rcs_f) - set([""])
  rc_com_rfq = set(str(r.get("Campo26") or "").strip() for r in rfqs) & coorte
  rfq_da_rc = {}
  for r in rfqs:
   rfq_da_rc.setdefault(str(r.get("Campo27") or "").strip(), str(r.get("Campo26") or "").strip())
  rc_com_oc = set()
  for o in ocs:
   cr = str(o.get("Campo28") or "").strip() or rfq_da_rc.get(str(o.get("Campo27") or "").strip(), "")
   if cr in coorte:
    rc_com_oc.add(cr)
  rc_aprov_c = set(str(r.get("Campo26") or "").strip() for r in rcs_f if _low(r.get("Campo33")) in ("aprovado", "aprovada")) | rc_com_rfq | rc_com_oc
  funil = [
   {"etapa": "RCs abertas", "qtd": len(coorte)},
   {"etapa": "Aprovadas", "qtd": len(rc_aprov_c & coorte)},
   {"etapa": "Viraram RFQ", "qtd": len(rc_com_rfq | rc_com_oc)},
   {"etapa": "Chegaram a OC", "qtd": len(rc_com_oc)},
  ]
'''
src = src.replace(ANCORA_FUNIL, FUNIL)

# 3) inclui o bloco no retorno
ANCORA_FIM = "  out[\"dados_json\"] = _j.dumps(dados, ensure_ascii=False)\n"
assert src.count(ANCORA_FIM) == 1
src = src.replace(ANCORA_FIM, "  dados[\"gestor\"] = gestor\n" + ANCORA_FIM)

assert "{{" not in src, "o Maestro interpreta {{ como variavel"
src.encode("cp1252")  # a plataforma grava em cp1252
os.makedirs(os.path.join(AQUI, "novo"), exist_ok=True)
open(os.path.join(AQUI, "novo", "PARSE_Dashboards.txt"), "w", encoding="utf-8").write(src)
print("PARSE_Dashboards novo:", len(src), "chars")
