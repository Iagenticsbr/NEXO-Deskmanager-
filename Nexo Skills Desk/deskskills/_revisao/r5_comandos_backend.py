"""MiaComando v2 (8784): comandos de barra personalizados.
  /rc                 -> lista todas as RCs do escopo (com etapa/status)
  /rc <codigo>        -> status atual da RC (RC-xxx ou PAC-xxx): etapa, itens, aprovador, RFQ, OC, trilha
  /rc <texto>         -> filtra a lista por item/solicitante/categoria/status
  /rfq                -> lista as RFQs do escopo
  /rfq <cod da RC>    -> status atual da RFQ da RC (tambem aceita RFQ-xxx ou PAC-xxx)
  /rfq <texto>        -> busca (comportamento anterior)
  /mia spend          -> resumo + graficos de spend (tambem /spend)
  /mia <pergunta>     -> encaminha a pergunta ao agente MIA
  /nova [descricao]   -> abre uma nova RC com a MIA (antigo /rc)
Somente leitura (exceto /lembrete, que ja existia). Parte do c1_home_backend.COMANDO por patch textual."""
import c1_home_backend as c1

HELP2 = r'''
  _C = {}
  def _tab(n):
   if n not in _C:
    _C[n] = _rows(n)
   return _C[n]
  def _dbr(s):
   d = _dt(s)
   return d.strftime("%d/%m/%Y") if d else ""
  def _periodo(txt):
   import calendar, unicodedata
   t = unicodedata.normalize("NFKD", str(txt or "").lower())
   t = " ".join("".join(c for c in t if not unicodedata.combining(c)).split())
   hoje = agora.replace(hour=0, minute=0, second=0, microsecond=0)
   fimdia = hoje.replace(hour=23, minute=59, second=59)
   F = "%d/%m/%Y"
   MESES = {"jan": 1, "janeiro": 1, "fev": 2, "fevereiro": 2, "mar": 3, "marco": 3, "abr": 4, "abril": 4, "mai": 5, "maio": 5, "jun": 6, "junho": 6, "jul": 7, "julho": 7, "ago": 8, "agosto": 8, "set": 9, "setembro": 9, "out": 10, "outubro": 10, "nov": 11, "novembro": 11, "dez": 12, "dezembro": 12}
   NOMES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"]
   def mes_r(y, m):
    return (datetime.datetime(y, m, 1), datetime.datetime(y, m, calendar.monthrange(y, m)[1], 23, 59, 59), "%s de %d" % (NOMES[m - 1], y))
   def soma_m(d, n):
    mm = d.month - 1 + n
    y = d.year + mm // 12
    m = mm % 12 + 1
    return d.replace(year=y, month=m, day=min(d.day, calendar.monthrange(y, m)[1]))
   def ult_dias(n):
    return (hoje - datetime.timedelta(days=max(n, 1) - 1), fimdia, "últimos %d dia(s)" % max(n, 1))
   if t in ("", "tudo", "todo", "todos", "total", "all", "geral", "sempre", "todo periodo"):
    return (None, None, "todo o período")
   if t == "hoje":
    return (hoje, fimdia, "hoje")
   if t in ("semana", "esta semana", "ultima semana"):
    return ult_dias(7)
   if t in ("mes", "este mes", "mes atual", "mes corrente", "mensal"):
    return mes_r(hoje.year, hoje.month)
   if t in ("mes passado", "mes anterior", "ultimo mes fechado"):
    d0 = soma_m(hoje.replace(day=1), -1)
    return mes_r(d0.year, d0.month)
   if t in ("ano", "este ano", "ano atual", "ano corrente", "anual"):
    return (datetime.datetime(hoje.year, 1, 1), datetime.datetime(hoje.year, 12, 31, 23, 59, 59), "ano de %d" % hoje.year)
   if t in ("ano passado", "ano anterior"):
    return (datetime.datetime(hoje.year - 1, 1, 1), datetime.datetime(hoje.year - 1, 12, 31, 23, 59, 59), "ano de %d" % (hoje.year - 1))
   if t in ("trimestre", "este trimestre", "trimestre atual"):
    q0 = (hoje.month - 1) // 3 * 3 + 1
    return (datetime.datetime(hoje.year, q0, 1), mes_r(hoje.year, q0 + 2)[1], "trimestre atual")
   m = _re.match(r"^(20\d{2})$", t)
   if m:
    y = int(m.group(1))
    return (datetime.datetime(y, 1, 1), datetime.datetime(y, 12, 31, 23, 59, 59), "ano de %d" % y)
   m = _re.match(r"^(?:ultimos?\s+)?(\d{1,4})\s*(?:d|dia|dias)?$", t)
   if m and (_re.search(r"[a-z]", t) or t.isdigit()):
    return ult_dias(int(m.group(1)))
   m = _re.match(r"^(?:ultimos?\s+)?(\d{1,3})\s*(?:m|mes|meses)$", t)
   if m:
    n = int(m.group(1))
    return (soma_m(hoje, -n) + datetime.timedelta(days=1), fimdia, "últimos %d mês(es)" % n)
   m = _re.match(r"^(?:ultimos?\s+)?(\d{1,2})\s*(?:a|ano|anos)$", t)
   if m:
    n = int(m.group(1))
    return (soma_m(hoje, -12 * n) + datetime.timedelta(days=1), fimdia, "últimos %d ano(s)" % n)
   m = _re.match(r"^(20\d{2})$", t)
   if m:
    y = int(m.group(1))
    return (datetime.datetime(y, 1, 1), datetime.datetime(y, 12, 31, 23, 59, 59), "ano de %d" % y)
   m = _re.match(r"^(20\d{2})-(\d{1,2})$", t) or _re.match(r"^(\d{1,2})/(20\d{2})$", t)
   if m:
    a_, b_ = int(m.group(1)), int(m.group(2))
    y, mo = (a_, b_) if a_ > 99 else (b_, a_)
    if 1 <= mo <= 12:
     return mes_r(y, mo)
   m = _re.match(r"^([a-z]+)\s*[/\-]?\s*(\d{2,4})?$", t)
   if m and m.group(1) in MESES:
    mo = MESES[m.group(1)]
    if m.group(2):
     y = int(m.group(2))
     y = y + 2000 if y < 100 else y
    else:
     y = hoje.year if mo <= hoje.month else hoje.year - 1
    return mes_r(y, mo)
   m = _re.match(r"^(?:de\s+)?(\d{1,2})/(\d{1,2})/(\d{4})\s*(?:a|ate|-)\s*(\d{1,2})/(\d{1,2})/(\d{4})$", t)
   if m:
    try:
     a0 = datetime.datetime(int(m.group(3)), int(m.group(2)), int(m.group(1)))
     b0 = datetime.datetime(int(m.group(6)), int(m.group(5)), int(m.group(4)), 23, 59, 59)
     if a0 <= b0:
      return (a0, b0, "%s a %s" % (a0.strftime(F), b0.strftime(F)))
    except Exception:
     pass
   m = _re.match(r"^(?:de\s+)?(\d{4})-(\d{2})-(\d{2})\s*(?:a|ate)\s*(\d{4})-(\d{2})-(\d{2})$", t)
   if m:
    try:
     a0 = datetime.datetime(int(m.group(1)), int(m.group(2)), int(m.group(3)))
     b0 = datetime.datetime(int(m.group(4)), int(m.group(5)), int(m.group(6)), 23, 59, 59)
     if a0 <= b0:
      return (a0, b0, "%s a %s" % (a0.strftime(F), b0.strftime(F)))
    except Exception:
     pass
   return None
  def _escopo_rcs():
   cats = _minhas_cats(email, op) if (eh_comp and not eh_gestor) else set()
   rcs = [r for r in _tab(1) if str(r.get("Campo26", "")).startswith("RC-") and _norm(r.get("Campo33")) != "sistema"]
   if eh_comp or eh_gestor:
    if cats:
     rcs = [r for r in rcs if (not _norm(r.get("Campo37"))) or _norm(r.get("Campo37")) in cats]
    return rcs
   return [r for r in rcs if (email and _norm(r.get("Campo51")) == email) or (nl and _norm(r.get("Campo32")) == nl)]
  def _rel():
   if "rel" not in _C:
    conv = {}
    for c in _tab(6):
     conv.setdefault(str(c.get("Campo26")), []).append(c)
    rfq_rc = {}
    for q in _tab(26):
     rfq_rc.setdefault(str(q.get("Campo26")), []).append(q)
    oc_rfq = {}
    for o in _tab(11):
     oc_rfq.setdefault(str(o.get("Campo27")), []).append(o)
    _C["rel"] = (conv, rfq_rc, oc_rfq)
   return _C["rel"]
  def _convs(q):
   conv = _rel()[0]
   cod = str(q.get("Campo27", ""))
   return conv.get(_pacote(cod)) or conv.get(cod) or []
  def _resp(cs):
   return len([c for c in cs if _norm(c.get("Campo34")) == "respondido"])
  def _etapa(r):
   conv, rfq_rc, oc_rfq = _rel()
   sl = _norm(r.get("Campo33"))
   cod = str(r.get("Campo26"))
   if "reprov" in sl:
    return ("Reprovada", "err")
   if sl.startswith("aguardando aprovador"):
    return ("Aguardando aprovador indicado", "warn")
   if sl.startswith("aprovado"):
    qs = rfq_rc.get(cod, [])
    if not qs:
     return ("Aprovada, aguardando abertura da cotação", "warn")
    q = qs[0]
    if oc_rfq.get(str(q.get("Campo27"))):
     return ("OC emitida", "ok")
    if "cota" in _norm(q.get("Campo33")) and "aprovada" in _norm(q.get("Campo33")):
     return ("Cotação aprovada, aguardando OC", "ok")
    cs = _convs(q)
    return ("Em cotação: %d de %d fornecedores responderam" % (_resp(cs), len(cs)), "info")
   return ("Em aprovação (%s)" % str(r.get("Campo33", "")).strip(), "warn")
  def _pacotes(rcs):
   pp = {}
   for r in rcs:
    pp.setdefault(str(r.get("Campo52") or r.get("Campo26")), []).append(r)
   res = []
   for k, v in pp.items():
    v.sort(key=lambda x: str(x.get("Campo26")))
    e = _etapa(v[0])
    tot = sum(_num(x.get("Campo30")) for x in v)
    res.append({"pacote": k, "rc": str(v[0].get("Campo26")), "itens": len(v),
     "item": str(v[0].get("Campo27", ""))[:50] + ((" +%d" % (len(v) - 1)) if len(v) > 1 else ""),
     "valor": tot, "valor_fmt": _brl(tot), "etapa": e[0], "tom": e[1],
     "data": str(v[0].get("Campo34", ""))[:10], "data_fmt": _dbr(v[0].get("Campo34")), "dias": max(0, _dias(v[0].get("Campo34"))),
     "solicitante": str(v[0].get("Campo32", "")), "categoria": str(v[0].get("Campo37", "")),
     "status": str(v[0].get("Campo33", "")), "_rows": v})
   res.sort(key=lambda x: x["data"], reverse=True)
   return res
  def _pub(p):
   return dict((k, v) for k, v in p.items() if not k.startswith("_"))
  _COD = r"^(rc|pac|rfq)-[a-z0-9\-]{4,}$"
  def _sel_status(pac):
   ROT = {"SelecaoSalva": "Seleção em andamento", "SelecaoConcluida": "Seleção concluída, em aprovação", "SelecaoAprovada": "Seleção aprovada", "SelecaoReprovada": "Seleção reprovada"}
   ult = None
   for a in sorted([x for x in _tab(21) if str(x.get("Campo26")) in ("SELECAO:" + pac, "APROVSEL:" + pac)], key=lambda z: (str(z.get("Campo29", "")), int(z.get("Chave") or 0))):
    if str(a.get("Campo27")) in ROT:
     ult = ROT[str(a.get("Campo27"))]
   return ult or ""
'''

AJUDA2 = '''  AJUDA = ("**Comandos da MIA**\\n"
   "- **/rc** — lista todas as suas requisições (RCs) com a situação de cada uma.\\n"
   "- **/rc** _codigo_ — status atual da RC (etapa, itens, aprovador, cotação e OC).\\n"
   "- **/rfq** — lista as cotações (RFQs) do seu escopo.\\n"
   "- **/rfq** _codigo da RC_ — status atual da cotação daquela RC (convites, propostas, seleção e OC).\\n"
   "- **/mia spend** _período_ — resumo e gráficos de spend do sistema (ex.: 30d, 3 meses, mes, ano, setembro, 01/09/2026 a 30/09/2026).\\n"
   "- **/mia** _pergunta_ — pergunta livre à MIA (gráficos, listas, análises).\\n"
   "- **/nova** _descricao_ — abre uma nova requisição já com o seu texto.\\n"
   "- **/lembrete fornecedor|aprovador** _codigo_ — cobra o fornecedor (FUP) ou o aprovador da RC/RFQ.\\n"
   "- **/aprovar** _codigo_ — mostra o resumo da RC e os botões para aprovar ou reprovar.\\n"
   "- **/ajuda** — mostra esta lista.")
'''

# ----------------------------------------------------------------- /rc e /nova
RC_BRANCH = r'''  elif cmd in ("nova", "abrir", "novarc"):
   res = {"tipo": "abrir_rc", "texto_rc": arg, "resposta": ("Vou abrir a requisição com: _%s_" % arg) if arg else "Vou abrir uma nova requisição com a MIA."}
  elif cmd == "rc":
   pk = _pacotes(_escopo_rcs())
   termo = arg.strip()
   if termo and _re.match(_COD, termo, _re.I):
    tl = termo.lower()
    ach = [p for p in pk if tl in (p["rc"].lower(), p["pacote"].lower()) or any(str(x.get("Campo26")).lower() == tl for x in p["_rows"])]
    if not ach:
     ach = [p for p in pk if tl in p["rc"].lower() or tl in p["pacote"].lower()]
    if not ach:
     res = {"tipo": "info", "resposta": "Não encontrei a RC **%s** na sua visão. Confira o código ou use **/rc** para ver a lista." % termo}
    else:
     p = ach[0]
     rws = p["_rows"]
     conv, rfq_rc, oc_rfq = _rel()
     ROT = {"AprovadorIndicadoPendente": "Enviada ao aprovador indicado", "Delegacao": "Aprovação delegada", "AprovadoPeloAprovadorIndicado": "Aprovada pelo aprovador indicado",
      "ReprovadoPeloAprovadorIndicado": "Reprovada pelo aprovador indicado", "RCDestravada": "Destravada pelo superaprovador", "RCEditada": "Editada pelo solicitante", "AvisoLembrete": "Lembrete enviado ao aprovador"}
     trilha = []
     apr = str(rws[0].get("Campo42", ""))
     for a in sorted([x for x in _tab(21) if str(x.get("Campo26")) in (p["pacote"], p["rc"])], key=lambda z: (str(z.get("Campo29", "")), int(z.get("Chave") or 0))):
      ac = str(a.get("Campo27"))
      if ac == "AprovadorIndicadoPendente":
       apr = str(a.get("Campo28", "")) or apr
      if ac in ROT:
       trilha.append({"quando": _dbr(a.get("Campo29")), "evento": ROT[ac], "por": str(a.get("Campo28", ""))})
     rfqs = []
     vistos = set()
     for x in rws:
      for q in rfq_rc.get(str(x.get("Campo26")), []):
       pac = _pacote(str(q.get("Campo27")))
       if pac in vistos:
        continue
       vistos.add(pac)
       cs = _convs(q)
       ocs = oc_rfq.get(str(q.get("Campo27")), [])
       rfqs.append({"rfq": str(q.get("Campo27")), "status": str(q.get("Campo33", "")), "convites": len(cs), "respondidos": _resp(cs),
        "ocs": [{"oc": str(o.get("Campo26")), "fornecedor": str(o.get("Campo31", "")), "status": str(o.get("Campo35", "")), "valor_fmt": _brl(_num(o.get("Campo41")))} for o in ocs[:5]]})
     res = {"tipo": "status_rc", "resposta": "**%s** — %s" % (p["rc"], p["etapa"]), "rc": p["rc"], "pacote": p["pacote"], "solicitante": p["solicitante"],
      "data_fmt": p["data_fmt"], "dias": p["dias"], "categoria": p["categoria"], "status": p["status"], "etapa": p["etapa"], "tom": p["tom"],
      "total_fmt": p["valor_fmt"], "centro_custo": str(rws[0].get("Campo31", "")), "urgencia": str(rws[0].get("Campo29", "")), "necessidade": _dbr(rws[0].get("Campo35")),
      "aprovador": apr, "itens": [{"item": str(x.get("Campo27", ""))[:60], "qtd": str(x.get("Campo28", "")), "un": str(x.get("Campo38", "")), "valor_fmt": _brl(_num(x.get("Campo30")))} for x in rws[:15]],
      "rfqs": rfqs[:5], "trilha": trilha[-8:]}
   else:
    f = termo.lower()
    if f:
     pk = [p for p in pk if f in " ".join([p["rc"], p["item"], p["solicitante"], p["categoria"], p["etapa"], p["status"]]).lower()]
    tot = len(pk)
    if not pk:
     res = {"tipo": "info", "resposta": ("Não encontrei requisições para _%s_ na sua visão." % termo) if termo else "Você ainda não tem requisições na sua visão."}
    else:
     res = {"tipo": "lista_rc", "resposta": "Encontrei **%d** requisição(ões)%s%s:" % (tot, (" para _%s_" % termo) if termo else "", (" (mostrando as 40 mais recentes)" if tot > 40 else "")),
      "total": tot, "itens": [_pub(p) for p in pk[:40]]}
'''

# ----------------------------------------------------------------- /rfq <codigo> (antes do /rfq antigo)
RFQ_STATUS_BRANCH = r'''  elif cmd == "rfq" and _re.match(_COD, arg.strip(), _re.I):
   cl = arg.strip().lower()
   conv, rfq_rc, oc_rfq = _rel()
   rc_esc = _escopo_rcs()
   cods_rc = set(str(r.get("Campo26")) for r in rc_esc)
   alvo_rc = set(str(r.get("Campo26")) for r in rc_esc if cl in (str(r.get("Campo26")).lower(), str(r.get("Campo52") or "").lower()))
   grupos = {}
   for q in _tab(26):
    c27 = str(q.get("Campo27", ""))
    c26 = str(q.get("Campo26", ""))
    if not (cl in (c27.lower(), c26.lower(), _pacote(c27).lower()) or c26 in alvo_rc):
     continue
    if not (c26 in cods_rc or eh_master or eh_gestor):
     continue
    grupos.setdefault(_pacote(c27), []).append(q)
   if not grupos:
    rc_existe = [r for r in rc_esc if cl in (str(r.get("Campo26")).lower(), str(r.get("Campo52") or "").lower())]
    if rc_existe:
     res = {"tipo": "info", "resposta": "A RC **%s** existe (situação: **%s**), mas ainda não tem cotação aberta." % (rc_existe[0].get("Campo26"), _etapa(rc_existe[0])[0])}
    else:
     res = {"tipo": "info", "resposta": "Não encontrei cotação para **%s** na sua visão. Confira o código ou use **/rfq** para ver a lista." % arg.strip()}
   else:
    props_all = _tab(7)
    itens = []
    for pac, qs in list(grupos.items())[:5]:
     q0 = qs[0]
     cs = conv.get(pac) or conv.get(str(q0.get("Campo27"))) or []
     codes = set([pac] + [str(x.get("Campo27")) for x in qs])
     props = []
     for p in props_all:
      if str(p.get("Campo26")) in codes:
       props.append({"fornecedor": str(p.get("Campo28", "")), "status": str(p.get("Campo33", "")), "preco_fmt": _brl(_num(p.get("Campo34"))), "prazo": str(p.get("Campo29", ""))})
     ocs = []
     for x in qs:
      ocs += oc_rfq.get(str(x.get("Campo27")), [])
     st_raw = str(q0.get("Campo33", ""))
     if ocs:
      sit = "OC emitida"
     elif "cota" in _norm(st_raw) and "aprovada" in _norm(st_raw):
      sit = "Cotação aprovada, aguardando OC"
     elif props:
      sit = "Propostas recebidas (%d)" % len(props)
     elif cs:
      sit = "Aguardando propostas (%d de %d responderam)" % (_resp(cs), len(cs))
     else:
      sit = "Cotação criada, sem convites enviados"
     itens.append({"rfq": str(q0.get("Campo27")), "pacote": pac, "rc": str(q0.get("Campo26")), "item": str(q0.get("Campo28", ""))[:60] + ((" +%d" % (len(qs) - 1)) if len(qs) > 1 else ""),
      "categoria": str(q0.get("Campo38", "")), "situacao": sit, "status": st_raw, "criada": _dbr(q0.get("Campo35")), "dias": max(0, _dias(q0.get("Campo35"))),
      "linhas": len(qs), "convites": len(cs), "respondidos": _resp(cs), "propostas": props[:8], "selecao": _sel_status(pac),
      "ocs": [{"oc": str(o.get("Campo26")), "fornecedor": str(o.get("Campo31", "")), "status": str(o.get("Campo35", "")), "valor_fmt": _brl(_num(o.get("Campo41")))} for o in ocs[:6]]})
    res = {"tipo": "status_rfq", "resposta": "Status atual da cotação de **%s**:" % arg.strip(), "itens": itens}
'''

# ----------------------------------------------------------------- /mia e /spend (antes do /lembrete)
MIA_BRANCH = r'''  elif cmd in ("mia", "spend"):
   _pt = arg.split(None, 1)
   sub = "spend" if cmd == "spend" else _norm(arg)
   resto_per = arg if cmd == "spend" else (_pt[1] if len(_pt) > 1 else "")
   if not sub:
    res = {"tipo": "ajuda", "resposta": "**/mia** — o que posso fazer:\n- **/mia spend** _período_ — resumo e gráficos de spend (ex.: **30d**, **3 meses**, **mes**, **ano**, **setembro**).\n- **/mia** _sua pergunta_ — pergunte qualquer coisa sobre RCs, cotações e OCs (posso montar gráficos e listas).\n- **/ajuda** — todos os comandos."}
   elif sub.split()[0] in ("spend", "gasto", "gastos", "spending") and _periodo(resto_per) is None:
    res = {"tipo": "info", "resposta": "Não entendi o período **%s**. Exemplos: **/mia spend 30d**, **90 dias**, **3 meses**, **mes**, **mes passado**, **ano**, **setembro**, **2026-09** ou **01/09/2026 a 30/09/2026**." % resto_per}
   elif sub.split()[0] in ("spend", "gasto", "gastos", "spending"):
    MES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]
    per = _periodo(resto_per)
    ini_s = per[0].strftime("%Y-%m-%d") if per[0] else ""
    fim_s = per[1].strftime("%Y-%m-%d") if per[1] else ""
    def _na(ds):
     d10 = str(ds or "")[:10]
     return (not ini_s) or (bool(d10) and ini_s <= d10 <= fim_s)
    todos = _pacotes(_escopo_rcs())
    pk = [p for p in todos if _na(p["data"])]
    val = [p for p in pk if not p["etapa"].startswith("Reprovada")]
    tot_sol = sum(p["valor"] for p in val)
    conv, rfq_rc, oc_rfq = _rel()
    rfq_cods = set()
    for p in todos:
     for x in p["_rows"]:
      for q in rfq_rc.get(str(x.get("Campo26")), []):
       rfq_cods.add(str(q.get("Campo27")))
    ocs = [o for o in _tab(11) if str(o.get("Campo27")) in rfq_cods and _na(o.get("Campo37"))]
    tot_oc = sum(_num(o.get("Campo41")) for o in ocs)
    por_cat = {}
    for p in val:
     k = p["categoria"] or "(sem categoria)"
     por_cat[k] = por_cat.get(k, 0) + p["valor"]
    cats = sorted(por_cat.items(), key=lambda z: -z[1])
    top_c = cats[:7]
    if len(cats) > 7:
     top_c.append(("Outras", sum(v for k, v in cats[7:])))
    por_mes = {}
    for p in val:
     m = p["data"][:7]
     if m:
      por_mes[m] = por_mes.get(m, 0) + p["valor"]
    oc_mes = {}
    for o in ocs:
     m = str(o.get("Campo37", ""))[:7]
     if m:
      oc_mes[m] = oc_mes.get(m, 0) + _num(o.get("Campo41"))
    meses = sorted(set(list(por_mes.keys()) + list(oc_mes.keys())))[-12:]
    def _mlbl(m):
     try:
      return MES[int(m[5:7]) - 1] + "/" + m[2:4]
     except Exception:
      return m
    por_et = {}
    for p in pk:
     k = p["etapa"].split(":")[0].split(" (")[0]
     por_et[k] = por_et.get(k, 0) + 1
    ets = sorted(por_et.items(), key=lambda z: -z[1])
    por_forn = {}
    for o in ocs:
     k = str(o.get("Campo31", "")).strip() or "(sem fornecedor)"
     por_forn[k] = por_forn.get(k, 0) + _num(o.get("Campo41"))
    forns = sorted(por_forn.items(), key=lambda z: -z[1])[:6]
    por_sol = {}
    for p in val:
     k = p["solicitante"] or "(sem nome)"
     por_sol[k] = por_sol.get(k, 0) + p["valor"]
    sols = sorted(por_sol.items(), key=lambda z: -z[1])[:6]
    graficos = []
    if top_c and tot_sol > 0:
     graficos.append({"id": "cat", "tipo": "donut", "titulo": "Solicitado por categoria", "formato": "brl", "labels": [k for k, v in top_c], "series": [{"nome": "Solicitado", "valores": [round(v, 2) for k, v in top_c]}]})
    if meses:
     graficos.append({"id": "mes", "tipo": "bar", "titulo": "Evolução mensal: solicitado x OCs emitidas", "formato": "brl", "labels": [_mlbl(m) for m in meses],
      "series": [{"nome": "Solicitado", "valores": [round(por_mes.get(m, 0), 2) for m in meses]}, {"nome": "OCs emitidas", "valores": [round(oc_mes.get(m, 0), 2) for m in meses]}]})
    if ets:
     graficos.append({"id": "etapa", "tipo": "bar", "orient": "h", "titulo": "Requisições por etapa", "formato": "num", "labels": [k for k, v in ets], "series": [{"nome": "Requisições", "valores": [v for k, v in ets]}]})
    if forns:
     graficos.append({"id": "forn", "tipo": "bar", "orient": "h", "titulo": "Top fornecedores (valor das OCs)", "formato": "brl", "labels": [k for k, v in forns], "series": [{"nome": "OCs", "valores": [round(v, 2) for k, v in forns]}]})
    if (eh_comp or eh_gestor) and len(sols) > 1:
     graficos.append({"id": "sol", "tipo": "bar", "orient": "h", "titulo": "Top solicitantes (valor solicitado)", "formato": "brl", "labels": [k for k, v in sols], "series": [{"nome": "Solicitado", "valores": [round(v, 2) for k, v in sols]}]})
    kpis = [{"l": "Total solicitado", "v": _brl(tot_sol)}, {"l": "Requisições", "v": len(pk)}, {"l": "Ticket médio", "v": _brl(tot_sol / len(val)) if val else _brl(0)},
     {"l": "OCs emitidas", "v": _brl(tot_oc)}, {"l": "Comprado / solicitado", "v": ("%.0f%%" % (tot_oc / tot_sol * 100)) if tot_sol else "0%"}]
    linhas = ["**Spend no seu escopo** (RCs não reprovadas) · período: **%s**" % per[2], "- Total solicitado: **%s** em **%d** requisição(ões)" % (_brl(tot_sol), len(val))]
    if tot_oc:
     linhas.append("- OCs emitidas: **%s** (%s do solicitado)" % (_brl(tot_oc), ("%.0f%%" % (tot_oc / tot_sol * 100)) if tot_sol else "0%"))
    if top_c and tot_sol:
     linhas.append("- Maior categoria: **%s** (%s, %.0f%%)" % (top_c[0][0], _brl(top_c[0][1]), top_c[0][1] / tot_sol * 100))
    if forns:
     linhas.append("- Maior fornecedor: **%s** (%s)" % (forns[0][0], _brl(forns[0][1])))
    em_aprov = len([p for p in pk if p["etapa"].startswith(("Em aprova", "Aguardando aprovador"))])
    if em_aprov:
     linhas.append("- **%d** requisição(ões) ainda em aprovação." % em_aprov)
    if not val:
     linhas = ["Não há requisições com valor no seu escopo no período **%s**." % per[2]]
    res = {"tipo": "spend", "periodo": per[2], "resposta": "\n".join(linhas), "kpis": kpis, "graficos": graficos}
   else:
    res = {"tipo": "perguntar", "texto_pergunta": arg, "resposta": ""}
'''


def build():
    src = c1.COMANDO
    # 1) helpers antes do AJUDA
    a0 = src.index('  AJUDA = ("**Comandos da MIA**')
    a1 = src.index('"- **/ajuda** — mostra esta lista.")') + len('"- **/ajuda** — mostra esta lista.")') + 1
    assert src.count('  AJUDA = (') == 1
    src = src[:a0] + HELP2.lstrip("\n") + AJUDA2 + src[a1:]
    # 2) /rc antigo -> /nova + novo /rc
    old_rc = '''  elif cmd == "rc":
   res = {"tipo": "abrir_rc", "texto_rc": arg, "resposta": ("Vou abrir a requisicao com: _%s_" % arg) if arg else "Vou abrir uma nova requisicao com a MIA."}
'''
    assert src.count(old_rc) == 1, "bloco /rc antigo nao encontrado"
    src = src.replace(old_rc, RC_BRANCH + RFQ_STATUS_BRANCH + MIA_BRANCH, 1)
    # 3) /rfq sem argumento: sempre lista (nao abre sozinho); cap 50
    o1 = '    if len(achados) >= 20:\n'
    assert src.count(o1) == 1
    src = src.replace(o1, '    if len(achados) >= 50:\n', 1)
    o2 = '   elif len(achados) == 1:\n'
    assert src.count(o2) == 1
    src = src.replace(o2, '   elif len(achados) == 1 and arg:\n', 1)
    o3 = '"resposta": "Encontrei **%d** cotacoes. Escolha uma:" % len(achados), "itens": achados}'
    assert src.count(o3) == 1
    src = src.replace(o3, '"resposta": "Encontrei **%d** cotação(ões). Toque em uma para abrir, ou use **/rfq** _codigo da RC_ para ver o status:" % len(achados), "itens": achados}', 1)
    # 4) texto da resposta de nao encontrado e erro: mantem
    return src


COMANDO2 = build()

if __name__ == "__main__":
    compile(COMANDO2.split("\n", 1)[1], "<MiaComando2>", "exec")
    COMANDO2.encode("cp1252")  # a plataforma grava em cp1252: nada fora disso
    print("compile OK + cp1252 OK:", len(COMANDO2), "bytes")
