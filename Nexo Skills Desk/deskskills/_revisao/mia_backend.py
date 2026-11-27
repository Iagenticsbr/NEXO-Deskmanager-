"""MIA da Home (8784, acao MiaHome): insights + rastreio de RCs + perguntas, escopo por perfil. Guard nivel 'qualquer' (ctx valido)."""

MIA = r"""#python,resultado!
def logica(memoria):
 import requests, json as _j, re, datetime
 b = memoria.get("BEGIN_init", {})
 token = memoria.get("PARSE_Authorization", {}).get("Authorization", "")
 H = {"Authorization": token, "Content-Type": "application/json"}
 out = {"ok": "N", "erro": "", "mia_json": "{}"}
 try:
  email = str(b.get("_email", "")).strip().lower()
  nome = str(b.get("_nome", "")).strip()
  alias = str(b.get("_alias", "")).strip()
  perfis = set(b.get("_perfis") or [])
  eh_master = "master" in perfis
  eh_comp = eh_master or "comprador" in perfis
  eh_gestor = eh_master or "gestor" in perfis
  pergunta = str(b.get("pergunta", "")).strip()[:400]
  hist = b.get("historico") or []
  agora = datetime.datetime.now()
  def linhas(n, q=""):
   try:
    r = requests.post("https://api.desk.ms/TablesMaestro%d/lista" % n, headers=H, json={"Pesquisa": q, "Ativo": "1"}, timeout=45)
    return (r.json() or {}).get("root") or []
   except Exception:
    return []
  try:
   from concurrent.futures import ThreadPoolExecutor
   with ThreadPoolExecutor(max_workers=5) as ex:
    fs = {n: ex.submit(linhas, n) for n in (1, 26, 6, 11)}
    T1, T26, T6, T11 = [fs[n].result() for n in (1, 26, 6, 11)]
  except Exception:
   T1, T26, T6, T11 = linhas(1), linhas(26), linhas(6), linhas(11)
  def dt(s):
   s = str(s or "").strip()
   for f in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d", "%d/%m/%Y %H:%M:%S", "%d/%m/%Y"):
    try:
     return datetime.datetime.strptime(s[:19] if "%H" in f else s[:10], f)
    except Exception:
     pass
   return None
  def dias(s):
   d = dt(s)
   return (agora - d).days if d else 0
  def num(v):
   try:
    return float(str(v or "0").replace("R$", "").replace(" ", "").replace(",", "."))
   except Exception:
    return 0.0
  def brl(v):
   return "R$ " + ("{:,.2f}".format(v).replace(",", "X").replace(".", ",").replace("X", "."))
  nl = nome.lower()
  def meu(r):
   return (email and str(r.get("Campo51", "")).strip().lower() == email) or (nl and str(r.get("Campo32", "")).strip().lower() == nl)
  restrito = not (eh_comp or eh_gestor)
  rcs = [r for r in T1 if str(r.get("Campo26", "")).startswith("RC-") and str(r.get("Campo33", "")).lower() != "sistema"]
  if not eh_comp:
   rcs = [r for r in rcs if meu(r)]
  codigos = set(str(r.get("Campo26")) for r in rcs)
  rfqs = [q for q in T26 if eh_comp or str(q.get("Campo26")) in codigos]
  if not eh_comp:
   rfqs = [q for q in T26 if str(q.get("Campo26")) in codigos]
  rfq_por_rc = {}
  for q in rfqs:
   rfq_por_rc.setdefault(str(q.get("Campo26")), []).append(q)
  conv = {}
  for c in T6:
   conv.setdefault(str(c.get("Campo26")), []).append(c)
  oc_por_rfq = {}
  for o in T11:
   oc_por_rfq.setdefault(str(o.get("Campo27")), []).append(o)
  def etapa(r):
   st = str(r.get("Campo33", "")).strip()
   sl = st.lower()
   cod = str(r.get("Campo26"))
   if "reprov" in sl:
    return ("Reprovada", "err")
   if sl.startswith("aprovado"):
    qs = rfq_por_rc.get(cod, [])
    if not qs:
     return ("Aprovada, aguardando abertura da cotação", "warn")
    q = qs[0]
    ocs = oc_por_rfq.get(str(q.get("Campo27")), [])
    if ocs:
     return ("OC emitida (" + str(ocs[0].get("Campo35", "")) + ")", "ok")
    if "cotacao aprovada" in str(q.get("Campo33", "")).lower() or "cotação aprovada" in str(q.get("Campo33", "")).lower():
     return ("Cotação aprovada, aguardando OC", "ok")
    cs = conv.get(str(q.get("Campo27")), [])
    rs = len([c for c in cs if str(c.get("Campo34", "")).lower() == "respondido"])
    return ("Em cotação: %d de %d fornecedores responderam" % (rs, len(cs)), "info")
   return ("Em aprovação (" + st + ")", "warn")
  por_pac = {}
  for r in rcs:
   por_pac.setdefault(str(r.get("Campo52") or r.get("Campo26")), []).append(r)
  pacotes = []
  for k, v in por_pac.items():
   v.sort(key=lambda x: str(x.get("Campo26")))
   e = etapa(v[0])
   pacotes.append({"pacote": k, "rc": str(v[0].get("Campo26")), "itens": len(v), "item": str(v[0].get("Campo27", ""))[:60] + ((" +%d" % (len(v) - 1)) if len(v) > 1 else ""),
    "valor": sum(num(x.get("Campo30")) for x in v), "etapa": e[0], "tom": e[1], "data": str(v[0].get("Campo34", ""))[:10], "dias": dias(v[0].get("Campo34")),
    "solicitante": str(v[0].get("Campo32", "")), "categoria": str(v[0].get("Campo37", "")), "status": str(v[0].get("Campo33", ""))})
  pacotes.sort(key=lambda x: x["data"], reverse=True)
  em_aprov = [p for p in pacotes if p["etapa"].startswith("Em aprova")]
  sem_rfq = [p for p in pacotes if p["etapa"].startswith("Aprovada, aguardando")]
  aprov_parados = [p for p in em_aprov if p["dias"] >= 3]
  rfq_and = []
  sem_resp = []
  for q in rfqs:
   if "cotacao aprovada" in str(q.get("Campo33", "")).lower():
    continue
   rfq_and.append(q)
   cs = conv.get(str(q.get("Campo27")), [])
   if cs and not [c for c in cs if str(c.get("Campo34", "")).lower() == "respondido"] and dias(cs[0].get("Campo36")) >= 3:
    sem_resp.append(q)
  ocs_erro = [o for o in T11 if str(o.get("Campo40", "")).strip()] if eh_comp else []
  pend_gestor = []
  if eh_gestor:
   meunome = (alias or nome).strip().lower()
   ap = {}
   for a in sorted(linhas(21), key=lambda z: str(z.get("Campo29", ""))):
    if a.get("Campo27") == "AprovadorIndicadoPendente":
     ap[str(a.get("Campo26"))] = str(a.get("Campo28", "")).strip().lower()
    elif a.get("Campo27") == "Delegacao":
     try:
      ap[str(a.get("Campo26"))] = str(_j.loads(a.get("Campo31") or "{}").get("delegado_para", ap.get(str(a.get("Campo26")), ""))).strip().lower()
     except Exception:
      pass
   for r in T1:
    if str(r.get("Campo33", "")).lower().startswith("aguardando aprovador") and (eh_master or ap.get(str(r.get("Campo52") or r.get("Campo26")), "") == meunome):
     pend_gestor.append(r)
  spend_cat = {}
  for p in pacotes:
   spend_cat[p["categoria"] or "(sem categoria)"] = spend_cat.get(p["categoria"] or "(sem categoria)", 0) + p["valor"]
  por_sol = {}
  for p in pacotes:
   por_sol[p["solicitante"]] = por_sol.get(p["solicitante"], 0) + 1
  ins = []
  if pend_gestor:
   ins.append({"tom": "warn", "titulo": "%d requisição(ões) aguardando sua aprovação" % len(set(str(r.get("Campo52") or r.get("Campo26")) for r in pend_gestor)), "texto": "Aprove, reprove ou delegue para a compra seguir.", "ir": "apr", "perg": "Quais aprovações estão aguardando por mim?"})
  if aprov_parados:
   ins.append({"tom": "err", "titulo": "%d RC(s) paradas em aprovação há 3+ dias" % len(aprov_parados), "texto": "A mais antiga: %s (%d dias)." % (aprov_parados[-1]["rc"], aprov_parados[-1]["dias"]), "perg": "Quais RCs estão paradas em aprovação?"})
  if eh_comp and sem_rfq:
   ins.append({"tom": "warn", "titulo": "%d RC(s) aprovada(s) sem cotação aberta" % len(sem_rfq), "texto": "Abra a cotação para não perder o prazo de compra.", "ir": "rfq", "perg": "Quais RCs aprovadas aguardam cotação?"})
  if eh_comp and sem_resp:
   ins.append({"tom": "err", "titulo": "%d cotação(ões) sem nenhuma resposta" % len(sem_resp), "texto": "Fornecedores convidados há 3+ dias não responderam.", "ir": "rfq", "perg": "Quais cotações estão sem resposta?"})
  if ocs_erro:
   ins.append({"tom": "err", "titulo": "%d OC(s) com erro no envio ao ERP" % len(ocs_erro), "texto": "Verifique o endpoint do ERP nas configurações.", "perg": "Quais OCs estão com erro no ERP?"})
  if restrito or not ins:
   minhas = [p for p in pacotes if meu(por_pac[p["pacote"]][0])] if pacotes else []
   if minhas:
    u = minhas[0]
    ins.append({"tom": u["tom"], "titulo": "Sua última requisição: " + u["rc"], "texto": u["etapa"] + ".", "perg": "Onde está minha última requisição?"})
  if not ins:
   ins.append({"tom": "ok", "titulo": "Tudo em dia", "texto": "Nenhuma pendência crítica na sua visão agora.", "perg": "Resuma a operação"})
  sug = ["Onde está minha última requisição?", "Quais das minhas RCs estão pendentes?", "Quero abrir uma requisição de compra"]
  if eh_gestor:
   sug = ["Quais aprovações estão aguardando por mim?"] + sug
  if eh_comp:
   sug = ["Resuma a minha fila de compras", "Quais cotações estão sem resposta?", "Quais RCs aprovadas aguardam cotação?", "Quais OCs estão com erro no ERP?"]
  if eh_master:
   sug = ["Resuma a operação de ponta a ponta", "Onde estão os gargalos?", "Quais categorias concentram mais gasto?", "Quem mais abre requisições?", "Quais aprovações estão aguardando?"]
  kp = [{"l": "Requisições", "v": len(pacotes)}, {"l": "Em aprovação", "v": len(em_aprov)}]
  if eh_comp:
   kp += [{"l": "Cotações abertas", "v": len(rfq_and)}, {"l": "Aprovadas sem cotação", "v": len(sem_rfq)}]
  if eh_gestor and not eh_comp:
   kp += [{"l": "Aguardando você", "v": len(set(str(r.get("Campo52") or r.get("Campo26")) for r in pend_gestor))}]
  def lista(ps, n=6):
   return "\n".join("- **%s** · %s · %s — %s" % (p["rc"], p["item"], brl(p["valor"]), p["etapa"]) for p in ps[:n])
  resposta = ""
  acao = ""
  texto_rc = ""
  if pergunta:
   pl = pergunta.lower()
   m = re.search(r"(rc|pac|rfq)-[a-z0-9\-]{6,}", pl)
   compra = re.search(r"\b(preciso de|preciso comprar|quero comprar|quero abrir|abrir (uma )?(rc|requisi)|nova (rc|requisi)|solicitar|comprar|contratar|renovar|cotar)\b", pl)
   if m:
    cod = m.group(0).upper()
    achados = [p for p in pacotes if cod in (p["rc"].upper(), p["pacote"].upper()) or cod.replace("RFQ-", "RC-") == p["rc"].upper()[:len(cod)]]
    if not achados:
     achados = [p for p in pacotes if cod[:-3] in p["rc"].upper()]
    if achados:
     p = achados[0]
     rr = por_pac[p["pacote"]]
     linhas_r = ["**%s** — %s" % (p["rc"], p["item"]), "- Aberta em %s por %s · %s" % (p["data"], p["solicitante"], brl(p["valor"])), "- Situação: **%s**" % p["etapa"]]
     for q in rfq_por_rc.get(p["rc"], [])[:3]:
      cs = conv.get(str(q.get("Campo27")), [])
      linhas_r.append("- Cotação %s: %s · %d convite(s), %d resposta(s)" % (q.get("Campo27"), q.get("Campo33"), len(cs), len([c for c in cs if str(c.get("Campo34", "")).lower() == "respondido"])))
      for o in oc_por_rfq.get(str(q.get("Campo27")), [])[:1]:
       linhas_r.append("- OC %s: %s · %s" % (o.get("Campo26"), o.get("Campo35"), brl(num(o.get("Campo41")))))
     resposta = "\n".join(linhas_r)
    else:
     resposta = "Não encontrei **%s** na sua visão. Confira o código ou peça acesso ao gestor." % cod
   elif compra and not re.search(r"(onde|status|rastre|situa)", pl):
    acao = "abrir_rc"
    texto_rc = pergunta
    resposta = "Posso abrir essa requisição com você. Vou levar seu pedido para o formulário e a MIA preenche o que entender."
   elif re.search(r"(aprova(ç|c)[õo]es|aguardando (por mim|minha)|minhas aprova)", pl) and eh_gestor:
    pg = {}
    for r in pend_gestor:
     pg.setdefault(str(r.get("Campo52") or r.get("Campo26")), []).append(r)
    resposta = ("Você tem **%d** requisição(ões) aguardando aprovação:\n" % len(pg) + "\n".join("- **%s** · %s · %s · solicitante %s" % (v[0].get("Campo26"), str(v[0].get("Campo27", ""))[:50], brl(sum(num(x.get("Campo30")) for x in v)), v[0].get("Campo32")) for v in list(pg.values())[:8])) if pg else "Nenhuma requisição aguardando sua aprovação agora."
    if pg:
     resposta += "\n\nAbra **Minhas aprovações** no menu para decidir."
   elif re.search(r"(resum|panorama|vis(ã|a)o geral|minha fila|opera(ç|c)(ã|a)o)", pl):
    resposta = "**Panorama da sua visão**\n- %d requisição(ões), %d em aprovação\n" % (len(pacotes), len(em_aprov))
    if eh_comp:
     resposta += "- %d cotação(ões) abertas, %d sem resposta\n- %d RC(s) aprovada(s) sem cotação\n- %d OC(s) no total, %d com erro de ERP\n" % (len(rfq_and), len(sem_resp), len(sem_rfq), len(T11), len(ocs_erro))
    resposta += "\n" + "\n".join("- **%s**: %s" % (i["titulo"], i["texto"]) for i in ins[:4])
   elif re.search(r"(gargalo|parad|atras|sla|sem resposta|pendente|pendentes)", pl):
    partes = []
    if aprov_parados:
     partes.append("**Paradas em aprovação (3+ dias):**\n" + lista(aprov_parados))
    if sem_rfq and eh_comp:
     partes.append("**Aprovadas aguardando cotação:**\n" + lista(sem_rfq))
    if sem_resp:
     partes.append("**Cotações sem resposta:**\n" + "\n".join("- %s · %s" % (q.get("Campo27"), str(q.get("Campo28", ""))[:50]) for q in sem_resp[:6]))
    if not partes and em_aprov:
     partes.append("**Em aprovação:**\n" + lista(em_aprov))
    resposta = "\n\n".join(partes) if partes else "Nenhum gargalo encontrado. Tudo andando dentro do prazo."
   elif re.search(r"(gasto|spend|categoria|concentr)", pl):
    tops = sorted(spend_cat.items(), key=lambda x: -x[1])[:5]
    tot = sum(spend_cat.values()) or 1
    resposta = ("**Gasto solicitado por categoria** (total %s)\n" % brl(tot) + "\n".join("- %s: %s (%.0f%%)" % (k, brl(v), v / tot * 100) for k, v in tops)) if tops else "Ainda não há requisições com valor para analisar."
   elif re.search(r"(quem|usu(á|a)rio|solicitante).*(mais|abre|abriu)|mais.*(abre|requisi)", pl) and eh_comp:
    tops = sorted(por_sol.items(), key=lambda x: -x[1])[:6]
    resposta = ("**Quem mais abre requisições**\n" + "\n".join("- %s: %d" % (k, v) for k, v in tops)) if tops else "Sem requisições no período."
   elif re.search(r"(erro|erp|oc\b|ordem)", pl) and eh_comp:
    resposta = ("**OCs com erro de envio ao ERP (%d)**\n" % len(ocs_erro) + "\n".join("- %s · %s" % (o.get("Campo26"), str(o.get("Campo40"))[:70]) for o in ocs_erro[:6])) if ocs_erro else "Nenhuma OC com erro de envio ao ERP."
   elif re.search(r"(onde|rastre|status|minha|minhas|pendente)", pl):
    base = [p for p in pacotes if (not restrito and not eh_comp) or True]
    minhas = [p for p in pacotes if meu(por_pac[p["pacote"]][0])] or (pacotes if eh_comp else [])
    if "pendente" in pl:
     minhas = [p for p in minhas if p["tom"] in ("warn", "info")]
    if "última" in pl or "ultima" in pl:
     minhas = minhas[:1]
    resposta = ("Encontrei **%d** requisição(ões):\n" % len(minhas) + lista(minhas)) if minhas else "Não encontrei requisições suas nessa situação."
   if not resposta:
    ctxai = {"perfil": sorted(perfis) or ["solicitante"], "requisicoes": len(pacotes), "em_aprovacao": len(em_aprov), "aprovadas_sem_cotacao": len(sem_rfq), "cotacoes_abertas": len(rfq_and), "cotacoes_sem_resposta": len(sem_resp),
     "ocs": len(T11), "ocs_com_erro": len(ocs_erro), "gasto_por_categoria": dict(sorted(spend_cat.items(), key=lambda x: -x[1])[:6]),
     "recentes": [{"rc": p["rc"], "item": p["item"], "valor": round(p["valor"], 2), "etapa": p["etapa"], "dias": p["dias"]} for p in pacotes[:8]]}
    sysp = ("Voce e a MIA, assistente de compras do Nexo. Responda em pt-BR, direto e curto (ate 6 linhas), usando SOMENTE os dados do contexto; se nao houver dado, diga que nao tem. "
     "Use **negrito** para codigos e numeros-chave e '- ' para listas. Se o usuario quiser comprar/solicitar algo, responda acao=abrir_rc. "
     'Responda apenas JSON: {"resposta":"...","acao":""}')
    try:
     r = requests.post("https://integrations.desk.ms/v1/deskmanager.ai.prompt", headers=H, json={"system": sysp, "user": _j.dumps({"pergunta": pergunta, "historico": hist[-6:] if isinstance(hist, list) else [], "contexto": ctxai}, ensure_ascii=False)}, timeout=45)
     t = (r.json() or {}).get("response", "") if r.status_code == 200 else ""
     i0, i1 = t.find("{"), t.rfind("}")
     pj = _j.loads(t[i0:i1 + 1]) if i0 > -1 and i1 > -1 else {}
     resposta = str(pj.get("resposta") or t or "").strip()[:1500]
     if str(pj.get("acao")) == "abrir_rc":
      acao = "abrir_rc"
      texto_rc = pergunta
    except Exception:
     resposta = ""
    if not resposta:
     resposta = "Ainda não sei responder isso com os dados que tenho. Tente: " + "; ".join(sug[:3]) + "."
  primeiro = (alias or nome).split(" ")[0] if (alias or nome) else ""
  res = {"saudacao": primeiro, "insights": ins[:5], "sugestoes": sug[:6], "kpis": kp, "resposta": resposta, "acao": acao, "texto_rc": texto_rc, "perfis": sorted(perfis)}
  out["mia_json"] = _j.dumps(res, ensure_ascii=False)
  out["ok"] = "S"
 except Exception as e:
  out["erro"] = str(e)[:200]
 return out
resultado = logica(memoria)"""

CASES = [("MiaHome", MIA, {"ok": "", "erro": "", "mia_json": ""})]


def add_cases(fluxo):
    import guard
    base = "BEGIN_init.PARSE_Config28.PARSE_Authorization.IF_Existe_Tipo_de_Acao.TRUE_Existe_Tipo_de_Acao"
    paths = fluxo["tree"].split(";")
    names = {b["name"]: b for b in fluxo["config"]}
    for acao, code, rm in CASES:
        code = guard.proteger(code, "qualquer")
        if "PARSE_" + acao in names:
            names["PARSE_" + acao]["jsonata"] = code
            continue
        fluxo["config"].append({"name": "CASE_" + acao, "statement": '{{BEGIN_init.acao}}="%s"' % acao})
        fluxo["config"].append({"name": "PARSE_" + acao, "response_model": rm, "jsonata": code})
        paths.append(base + ".CASE_" + acao)
        paths.append(base + ".CASE_" + acao + ".PARSE_" + acao)
    fluxo["tree"] = ";".join(paths)
    return fluxo
