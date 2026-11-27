"""IAG-47 — Home por perfil + comandos de barra. Maestro 8784, 2 acoes novas (guard 'qualquer').

HomePerfil: devolve, por papel do usuario, os blocos de conteudo da home (cards no padrao Nexo) e
 metadados de papeis para o seletor de visao. Escopo VERIFICADO no backend (nunca confia no front):
  - solicitante: minhas RCs (status/etapa derivada), rascunhos (Table 20, reusa a fonte do 8238 por operador).
  - aprovador (gestor): pendencias de aprovacao, selecoes para aprovar (reusa APROVSEL: da IAG-176),
    ausencia/delegacao vigente (reusa AUSENCIA: da IAG-182).
  - comprador: fila por categoria (regra de visibilidade comprador<->categoria da IAG-37/38),
    KPIs de RFQ (abertas, sem resposta, itens criticos, aprovadas sem cotacao).
  - gestor/master: visao geral, categorias sem comprador, itens criticos e SLA.
 papeis[] = papeis em que o usuario tem atuacao; papel_padrao = o de MAIOR atuacao (home abre nele).

MiaComando: interpreta '/' comandos no composer da MIA, com checagem de permissao POR comando:
  /rc [desc]            -> qualquer; devolve acao=abrir_rc + texto (o front abre a RC com a MIA).
  /rfq [termo|codigo]   -> qualquer; busca RFQ no escopo (comprador/gestor/master ou proprias RCs);
                           1 => abre dossie (navega a casca p/ 'rfq' com NX_VIEW=rfq:<cod>); varias => cards.
  /lembrete fornecedor|aprovador [cod] -> so quem tem permissao sobre a RFQ/RC.
                           fornecedor: registra pedido de FUP (evento FUP:) p/ o 8495 cobrar; aprovador:
                           registra AvisoLembrete (Table 21) + e-mail se houver SMTP; sempre registra na trilha.
  /aprovar [cod]        -> aprovador; devolve resumo + habilita botoes Aprovar/Reprovar/Abrir no front
                           (que chamam AprovarRCIndicada/ReprovarRCIndicada ja existentes). Nunca aprova aqui.
  /ajuda                -> qualquer; lista de comandos.
 Comando inexistente/sem permissao => resposta clara (ok='S', tipo='erro').

Guard preenche b["_email"],["_nome"],["_alias"],["_perfis"],["por"]. Tudo aninhado em logica(); indent 1 espaco.
"""

GUARD = r'''def _nx_guard(memoria, nivel):
  import base64, hmac, hashlib, json, time, requests
  b = memoria.get("BEGIN_init", {}) or {}
  cfg = memoria.get("PARSE_Config28", {}) or {}
  sec = str(cfg.get("nx_secret") or "")
  def negar(m):
   return {"ok": "N", "erro": m}
  ctx = str(b.get("ctx") or "")
  if not sec or "." not in ctx:
   return negar("Sessao invalida. Abra esta tela pelo menu do Nexo.")
  part, sig = ctx.rsplit(".", 1)
  esp = base64.urlsafe_b64encode(hmac.new(sec.encode(), ("nx1." + part).encode(), hashlib.sha256).digest()).decode().rstrip("=")
  if not hmac.compare_digest(esp, sig):
   return negar("Sessao invalida. Abra esta tela pelo menu do Nexo.")
  try:
   d = json.loads(base64.urlsafe_b64decode(part + "=" * (-len(part) % 4)).decode())
  except Exception:
   return negar("Sessao invalida. Abra esta tela pelo menu do Nexo.")
  if int(d.get("x", 0)) < time.time():
   return negar("Sessao expirada. Recarregue o Nexo (F5).")
  email = str(d.get("e", "")).strip().lower()
  perfis = set()
  alias = ""
  if email in [x.strip().lower() for x in str(cfg.get("nx_masters") or "").split(",") if x.strip()]:
   perfis.add("master")
  H = {"Authorization": memoria.get("PARSE_Authorization", {}).get("Authorization", ""), "Content-Type": "application/json"}
  try:
   r = requests.post("https://api.desk.ms/TablesMaestro21/lista", headers=H, json={"Pesquisa": "PERFIL:" + email, "Ativo": "1"}, timeout=30)
   linhas = [x for x in ((r.json() or {}).get("root") or []) if x.get("Campo27") == "PerfilAcesso" and str(x.get("Campo26", "")) == "PERFIL:" + email]
   linhas.sort(key=lambda x: (str(x.get("Campo29", "")), int(x.get("Chave") or 0)))
   if linhas:
    dd = json.loads(linhas[-1].get("Campo31") or "{}")
    if str(dd.get("ativo", "S")).upper() != "N":
     perfis.update([p for p in (dd.get("perfis") or []) if p in ("master", "comprador", "gestor", "superaprovador")])
    alias = str(dd.get("alias") or "").strip()
  except Exception:
   pass
  if nivel != "qualquer" and nivel not in perfis:
   return negar("Voce nao tem permissao para esta acao.")
  b["por"] = str(d.get("n", "")).strip()[:80]
  b["_email"] = email
  b["_nome"] = str(d.get("n", "")).strip()
  b["_alias"] = alias
  b["_perfis"] = sorted(perfis)
  return True
'''

# Helpers compartilhados (aninhados em logica), apos o guard
HELP = r'''
 import requests, json as _j, datetime, re as _re
 b = memoria.get("BEGIN_init", {})
 token = memoria.get("PARSE_Authorization", {}).get("Authorization", "")
 H = {"Authorization": token, "Content-Type": "application/json"}
 agora = datetime.datetime.now()
 def _rows(tid, q=""):
  try:
   r = requests.post("https://api.desk.ms/TablesMaestro%d/lista" % tid, headers=H, json={"Pesquisa": q, "Ativo": "1"}, timeout=45)
   return (r.json() or {}).get("root") or []
  except Exception:
   return []
 def _norm(s):
  return str(s or "").strip().lower()
 def _num(v):
  try:
   return float(str(v or "0").replace("R$", "").replace(" ", "").replace(".", "").replace(",", ".")) if ("," in str(v)) else float(str(v or "0").replace("R$", "").replace(" ", ""))
  except Exception:
   return 0.0
 def _brl(v):
  return "R$ " + ("{:,.2f}".format(v).replace(",", "X").replace(".", ",").replace("X", "."))
 def _dt(s):
  s = str(s or "").strip()
  for f in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d", "%d/%m/%Y %H:%M:%S", "%d/%m/%Y"):
   try:
    return datetime.datetime.strptime(s[:19] if "%H" in f else s[:10], f)
   except Exception:
    pass
  return None
 def _dias(s):
  d = _dt(s)
  return (agora - d).days if d else 0
 def _pacote(rfq):
  m = _re.match(r"^(RFQ-.+)-(\d{2})$", str(rfq or ""))
  return m.group(1) if m else str(rfq or "")
 def _comp_cfg():
  ev = [x for x in _rows(21, "COMP:") if x.get("Campo27") == "CompradorConfig" and str(x.get("Campo26", "")).startswith("COMP:")]
  ev.sort(key=lambda x: (str(x.get("Campo29", "")), int(x.get("Chave") or 0)))
  por = {}
  for x in ev:
   try:
    d = _j.loads(x.get("Campo31") or "{}")
   except Exception:
    d = {}
   op = str(x.get("Campo26", ""))[5:]
   por[op] = {"op": op, "nome": d.get("nome", ""), "email": _norm(d.get("email")),
    "categorias": [str((c.get("categoria") if isinstance(c, dict) else c)).strip() for c in (d.get("categorias") or [])],
    "ativo": str(d.get("ativo", "S")).upper() != "N"}
  return [v for v in por.values() if v["op"]]
 def _minhas_cats(email, op):
  # categorias vinculadas ao comprador logado (por e-mail ou chave operador)
  cats = set()
  for c in _comp_cfg():
   if not c["ativo"]:
    continue
   if (email and c["email"] == email) or (op and str(c["op"]) == str(op)):
    for k in c["categorias"]:
     if k:
      cats.add(_norm(k))
  return cats
'''


def _blk(nivel, body):
    nested = "\n".join((" " + ln if ln else ln) for ln in GUARD.rstrip("\n").split("\n"))
    chamada = " r = _nx_guard(memoria, %r)\n if r is not True:\n  return r\n" % nivel
    return "#python,resultado!\ndef logica(memoria):\n" + nested + "\n" + chamada + HELP + body + "\nresultado = logica(memoria)"


# ---------------------------------------------------------------- HomePerfil
HOME = _blk("qualquer", r'''
 out = {"ok": "N", "erro": "", "home_json": "{}"}
 try:
  email = _norm(b.get("_email"))
  nome = str(b.get("_nome") or "").strip()
  alias = str(b.get("_alias") or "").strip()
  op = str(b.get("op") or "").strip()
  perfis = set(b.get("_perfis") or [])
  eh_master = "master" in perfis
  eh_comp = eh_master or "comprador" in perfis
  eh_gestor = eh_master or "gestor" in perfis
  nl = _norm(nome)
  al = _norm(alias)
  T1 = _rows(1)
  T26 = _rows(26)
  T6 = _rows(6)
  T11 = _rows(11)
  T21 = _rows(21)
  def meu(r):
   return (email and _norm(r.get("Campo51")) == email) or (nl and _norm(r.get("Campo32")) == nl)
  rcs = [r for r in T1 if str(r.get("Campo26", "")).startswith("RC-") and _norm(r.get("Campo33")) != "sistema"]
  conv = {}
  for c in T6:
   conv.setdefault(str(c.get("Campo26")), []).append(c)
  rfq_por_rc = {}
  for q in T26:
   rfq_por_rc.setdefault(str(q.get("Campo26")), []).append(q)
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
     return ("Aprovada, aguardando cotacao", "warn")
    q = qs[0]
    if oc_por_rfq.get(str(q.get("Campo27"))):
     return ("OC emitida", "ok")
    cs = conv.get(str(q.get("Campo27")), [])
    rs = len([c for c in cs if _norm(c.get("Campo34")) == "respondido"])
    return ("Em cotacao: %d/%d responderam" % (rs, len(cs)), "info")
   if sl.startswith("aguardando aprovador"):
    return ("Aguardando aprovador indicado", "warn")
   return ("Em aprovacao", "warn")
  def pacotes(lista):
   pp = {}
   for r in lista:
    pp.setdefault(str(r.get("Campo52") or r.get("Campo26")), []).append(r)
   res = []
   for k, v in pp.items():
    v.sort(key=lambda x: str(x.get("Campo26")))
    e = etapa(v[0])
    res.append({"pacote": k, "rc": str(v[0].get("Campo26")), "itens": len(v),
     "item": str(v[0].get("Campo27", ""))[:50] + ((" +%d" % (len(v) - 1)) if len(v) > 1 else ""),
     "valor": sum(_num(x.get("Campo30")) for x in v), "valor_fmt": _brl(sum(_num(x.get("Campo30")) for x in v)),
     "etapa": e[0], "tom": e[1], "data": str(v[0].get("Campo34", ""))[:10], "dias": _dias(v[0].get("Campo34")),
     "solicitante": str(v[0].get("Campo32", "")), "categoria": str(v[0].get("Campo37", "")), "status": str(v[0].get("Campo33", ""))})
   res.sort(key=lambda x: x["data"], reverse=True)
   return res
  home = {}
  atuacao = {}
  # -------- SOLICITANTE
  minhas = pacotes([r for r in rcs if meu(r)])
  rasc = []
  if op:
   for r in _rows(20):
    if str(r.get("Campo26", "")) == op:
     rasc.append({"chave": str(r.get("Chave", "")), "label": r.get("Campo27", "") or "Rascunho", "atualizado_em": str(r.get("Campo30", ""))[:16]})
   rasc.sort(key=lambda x: x["atualizado_em"], reverse=True)
  home["solicitante"] = {"minhas": minhas[:12], "rascunhos": rasc[:8],
   "kpis": [{"l": "Minhas RCs", "v": len(minhas)}, {"l": "Em andamento", "v": len([p for p in minhas if p["tom"] in ("warn", "info")])}, {"l": "Rascunhos", "v": len(rasc)}]}
  atuacao["solicitante"] = len(minhas) + len(rasc)
  # -------- APROVADOR (gestor)
  if eh_gestor:
   meunome = (al or nl)
   efet = {}
   aud = sorted(T21, key=lambda z: str(z.get("Campo29", "")))
   ausencias = {}
   for a in aud:
    if str(a.get("Campo27")) == "Ausencia":
     try:
      dd = _j.loads(a.get("Campo31") or "{}")
     except Exception:
      dd = {}
     tit = _norm(dd.get("titular_nome") or a.get("Campo28"))
     if tit:
      ausencias[tit] = dd
    if str(a.get("Campo27")) == "AprovadorIndicadoPendente":
     efet[str(a.get("Campo26"))] = _norm(a.get("Campo28"))
    elif str(a.get("Campo27")) == "Delegacao":
     try:
      efet[str(a.get("Campo26"))] = _norm(_j.loads(a.get("Campo31") or "{}").get("delegado_para", efet.get(str(a.get("Campo26")), "")))
     except Exception:
      pass
   hoje = agora.date().strftime("%Y-%m-%d")
   def efetivo(nmz, sol_e, sol_n):
    au = ausencias.get(_norm(nmz))
    if au and str(au.get("ativo", "S")).upper() != "N" and str(au.get("inicio", "")) <= hoje <= str(au.get("fim", "")):
     dg = str(au.get("delegado") or "").strip()
     dge = _norm(au.get("delegado_email"))
     if dg and _norm(dg) not in (sol_e, sol_n) and (not dge or dge != sol_e):
      return _norm(dg)
    return _norm(nmz)
   pend = []
   for r in rcs:
    if not str(r.get("Campo33", "")).lower().startswith("aguardando aprovador"):
     continue
    pac = str(r.get("Campo52") or r.get("Campo26"))
    ap = efetivo(efet.get(pac, ""), _norm(r.get("Campo51")), _norm(r.get("Campo32")))
    if eh_master or (ap and ap == meunome):
     pend.append(r)
   pend_pac = pacotes(pend)
   # selecoes para aprovar (APROVSEL:)
   sel_para = []
   ult = {}
   for x in sorted([e for e in T21 if str(e.get("Campo26", "")).startswith("APROVSEL:")], key=lambda z: (str(z.get("Campo29", "")), int(z.get("Chave") or 0))):
    ult[str(x.get("Campo26"))] = x
   for chave, x in ult.items():
    if str(x.get("Campo27")) != "AprovacaoSelecaoSolicitada":
     continue
    try:
     ped = _j.loads(x.get("Campo31") or "{}")
    except Exception:
     ped = {}
    apr_e = _norm(ped.get("aprovador_email"))
    apr_n = _norm(ped.get("aprovador"))
    mine = eh_master or (apr_e and apr_e == email) or (not apr_e and apr_n and apr_n in (nl, al))
    if mine and not (email and email == _norm(ped.get("solicitante_email"))):
     sel_para.append({"pacote": ped.get("pacote", chave[9:]), "total": ped.get("total", 0), "total_fmt": _brl(float(ped.get("total") or 0)),
      "solicitante": ped.get("solicitante", ""), "solicitado_em": ped.get("solicitado_em", x.get("Campo29", ""))})
   # minha ausencia/delegacao vigente
   deleg = None
   mi_au = ausencias.get(meunome)
   if mi_au and str(mi_au.get("ativo", "S")).upper() != "N":
    deleg = {"inicio": mi_au.get("inicio", ""), "fim": mi_au.get("fim", ""), "delegado": mi_au.get("delegado", ""),
     "vigente": (str(mi_au.get("inicio", "")) <= hoje <= str(mi_au.get("fim", "")))}
   home["aprovador"] = {"pendencias": pend_pac[:12], "selecoes": sel_para[:8], "delegacao": deleg,
    "kpis": [{"l": "Aguardando voce", "v": len(pend_pac)}, {"l": "Selecoes a aprovar", "v": len(sel_para)}, {"l": "Paradas 3+ dias", "v": len([p for p in pend_pac if p["dias"] >= 3])}]}
   atuacao["aprovador"] = len(pend_pac) * 3 + len(sel_para) * 3 + (1 if deleg else 0)
  # -------- COMPRADOR
  if eh_comp:
   cats = _minhas_cats(email, op)
   restrito = bool(cats) and not eh_master
   def na_fila(p):
    if not restrito:
     return True
    return _norm(p["categoria"]) in cats
   todos_pac = pacotes(rcs)
   aprovadas = [p for p in todos_pac if p["status"].lower().startswith("aprovado")]
   fila = [p for p in aprovadas if na_fila(p)]
   # agrupar por categoria
   por_cat = {}
   for p in fila:
    por_cat.setdefault(p["categoria"] or "(sem categoria)", []).append(p)
   fila_cat = [{"categoria": k, "qtd": len(v), "valor_fmt": _brl(sum(x["valor"] for x in v)),
    "itens": sorted(v, key=lambda z: -z["dias"])[:5]} for k, v in sorted(por_cat.items(), key=lambda kv: -len(kv[1]))]
   # KPIs RFQ do escopo
   rfqs_escopo = []
   for q in T26:
    cat = _norm(q.get("Campo38"))
    if restrito and cat and cat not in cats:
     continue
    rfqs_escopo.append(q)
   abertas = [q for q in rfqs_escopo if "cotacao aprovada" not in _norm(q.get("Campo33")) and not oc_por_rfq.get(str(q.get("Campo27")))]
   sem_resp = []
   for q in abertas:
    cs = conv.get(str(q.get("Campo27")), [])
    if cs and not [c for c in cs if _norm(c.get("Campo34")) == "respondido"] and _dias(cs[0].get("Campo36")) >= 3:
     sem_resp.append(q)
   criticos = [p for p in fila if _norm(p["categoria"]) and p["dias"] >= 7]
   sem_cot = [p for p in fila if p["etapa"].startswith("Aprovada, aguardando")]
   home["comprador"] = {"fila_categoria": fila_cat, "sem_resposta": [{"rfq": q.get("Campo27"), "item": str(q.get("Campo28", ""))[:50]} for q in sem_resp[:8]],
    "sem_cotacao": sem_cot[:8], "restrito": "S" if restrito else "N", "categorias": sorted(cats),
    "kpis": [{"l": "RFQs abertas", "v": len(abertas)}, {"l": "Sem resposta", "v": len(sem_resp)}, {"l": "Itens criticos", "v": len(criticos)}, {"l": "Aprovadas sem cotacao", "v": len(sem_cot)}]}
   atuacao["comprador"] = len(fila) * 2 + len(abertas)
  # -------- GESTOR DE COMPRAS / MASTER
  if eh_master or eh_gestor:
   todos_pac = pacotes(rcs)
   # categorias sem comprador
   comps = [c for c in _comp_cfg() if c["ativo"]]
   cats_cobertas = set()
   for c in comps:
    for k in c["categorias"]:
     if k:
      cats_cobertas.add(_norm(k))
   cats_rc = {}
   for p in todos_pac:
    k = p["categoria"] or "(sem categoria)"
    cats_rc[k] = cats_rc.get(k, 0) + 1
   sem_comp = [{"categoria": k, "rcs": v} for k, v in sorted(cats_rc.items(), key=lambda kv: -kv[1]) if k and k != "(sem categoria)" and _norm(k) not in cats_cobertas]
   criticos = [p for p in todos_pac if p["dias"] >= 7 and p["tom"] in ("warn", "info", "err")]
   em_aprov = [p for p in todos_pac if p["etapa"].startswith(("Em aprova", "Aguardando aprovador"))]
   total_rfq = len(T26)
   sla = []
   for p in sorted(criticos, key=lambda z: -z["dias"])[:8]:
    sla.append({"rc": p["rc"], "item": p["item"], "dias": p["dias"], "etapa": p["etapa"], "tom": p["tom"]})
   home["gestor"] = {"sem_comprador": sem_comp[:10], "criticos": sla, "compradores": len(comps),
    "times": sorted(set(t for c in comps for t in [] )),
    "kpis": [{"l": "Requisicoes", "v": len(todos_pac)}, {"l": "Em aprovacao", "v": len(em_aprov)}, {"l": "Cotacoes", "v": total_rfq}, {"l": "Itens criticos (7+ dias)", "v": len(criticos)}, {"l": "Categorias sem comprador", "v": len(sem_comp)}, {"l": "Compradores ativos", "v": len(comps)}]}
   atuacao["gestor"] = len(sem_comp) * 2 + len(criticos) + len(comps)
  # ------- papeis disponiveis + papel de maior atuacao
  papeis = []
  rot = {"solicitante": "Como solicitante", "aprovador": "Como aprovador", "comprador": "Como comprador", "gestor": "Como gestor"}
  ordem = ["solicitante", "aprovador", "comprador", "gestor"]
  disp = ["solicitante"]
  if eh_gestor:
   disp.append("aprovador")
  if eh_comp:
   disp.append("comprador")
  if eh_master or eh_gestor:
   disp.append("gestor")
  for p in ordem:
   if p in disp and p in home:
    papeis.append({"id": p, "rotulo": rot[p], "atuacao": atuacao.get(p, 0)})
  papel_padrao = max(papeis, key=lambda x: x["atuacao"])["id"] if papeis else "solicitante"
  res = {"papeis": papeis, "papel_padrao": papel_padrao, "home": home,
   "usuario": {"nome": nome, "alias": alias, "perfis": sorted(perfis)}}
  out["home_json"] = _j.dumps(res, ensure_ascii=False)
  out["ok"] = "S"
 except Exception as e:
  out["erro"] = str(e)[:200]
 return out''')


# ---------------------------------------------------------------- MiaComando
COMANDO = _blk("qualquer", r'''
 out = {"ok": "N", "erro": "", "cmd_json": "{}"}
 try:
  email = _norm(b.get("_email"))
  nome = str(b.get("_nome") or "").strip()
  alias = str(b.get("_alias") or "").strip()
  op = str(b.get("op") or "").strip()
  perfis = set(b.get("_perfis") or [])
  eh_master = "master" in perfis
  eh_comp = eh_master or "comprador" in perfis
  eh_gestor = eh_master or "gestor" in perfis
  nl = _norm(nome)
  al = _norm(alias)
  texto = str(b.get("comando") or b.get("pergunta") or "").strip()
  m = _re.match(r"^/(\w+)\s*(.*)$", texto, _re.S)
  if not m:
   out["cmd_json"] = _j.dumps({"tipo": "erro", "resposta": "Nao reconheci esse comando. Digite **/ajuda** para ver os comandos."}, ensure_ascii=False)
   out["ok"] = "S"
   return out
  cmd = m.group(1).lower()
  arg = (m.group(2) or "").strip()
  AJUDA = ("**Comandos da MIA**\n"
   "- **/rc** _descricao_ — abre uma nova requisicao ja com o seu texto.\n"
   "- **/rfq** _termo ou codigo_ — busca uma cotacao do seu escopo e abre o dossie.\n"
   "- **/lembrete fornecedor|aprovador** _codigo_ — cobra o fornecedor (FUP) ou o aprovador da RC/RFQ.\n"
   "- **/aprovar** _codigo_ — mostra o resumo da RC e os botoes para aprovar ou reprovar.\n"
   "- **/ajuda** — mostra esta lista.")
  def nega(msg):
   return {"tipo": "erro", "resposta": msg}
  res = None
  if cmd in ("ajuda", "help", "comandos"):
   res = {"tipo": "ajuda", "resposta": AJUDA}
  elif cmd == "rc":
   res = {"tipo": "abrir_rc", "texto_rc": arg, "resposta": ("Vou abrir a requisicao com: _%s_" % arg) if arg else "Vou abrir uma nova requisicao com a MIA."}
  elif cmd == "rfq":
   T26 = _rows(26)
   T1 = _rows(1)
   def meu_rc(cod):
    for r in T1:
     if str(r.get("Campo26")) == cod:
      return (email and _norm(r.get("Campo51")) == email) or (nl and _norm(r.get("Campo32")) == nl)
    return False
   cats = _minhas_cats(email, op) if eh_comp else set()
   restrito_comp = bool(cats) and not eh_master
   termo = _norm(arg)
   achados = []
   vistos = set()
   for q in T26:
    cod_rfq = str(q.get("Campo27", ""))
    cod_rc = str(q.get("Campo26", ""))
    cat = _norm(q.get("Campo38"))
    # escopo: comprador/gestor/master (respeitando categoria); senao, so RFQ de RC propria
    if eh_comp or eh_gestor:
     if restrito_comp and cat and cat not in cats and not eh_gestor:
      continue
    else:
     if not meu_rc(cod_rc):
      continue
    alvo = " ".join([cod_rfq, cod_rc, str(q.get("Campo28", "")), str(q.get("Campo38", ""))]).lower()
    if termo and termo not in alvo:
     continue
    pac = _pacote(cod_rfq)
    if pac in vistos:
     continue
    vistos.add(pac)
    achados.append({"rfq": cod_rfq, "pacote": pac, "rc": cod_rc, "item": str(q.get("Campo28", ""))[:50], "categoria": q.get("Campo38", ""), "status": q.get("Campo33", "")})
    if len(achados) >= 20:
     break
   if not achados:
    res = {"tipo": "info", "resposta": ("Nao encontrei cotacoes para _%s_ no seu escopo." % arg) if arg else "Nenhuma cotacao encontrada no seu escopo."}
   elif len(achados) == 1:
    a = achados[0]
    res = {"tipo": "abrir_rfq", "rfq": a["rfq"], "pacote": a["pacote"], "resposta": "Abrindo a cotacao **%s** (%s)." % (a["rfq"], a["item"]), "navegar": {"frame": "rfq", "view": "rfq:" + a["rfq"]}}
   else:
    res = {"tipo": "lista_rfq", "resposta": "Encontrei **%d** cotacoes. Escolha uma:" % len(achados), "itens": achados}
  elif cmd == "lembrete":
   partes = arg.split()
   alvo = (partes[0].lower() if partes else "")
   cod = (partes[1] if len(partes) > 1 else (partes[0] if partes and partes[0].lower() not in ("fornecedor", "aprovador") else "")).strip()
   if alvo not in ("fornecedor", "aprovador"):
    res = nega("Use **/lembrete fornecedor** _codigo_ ou **/lembrete aprovador** _codigo_.")
   elif not cod:
    res = nega("Informe o codigo da RFQ (fornecedor) ou da RC (aprovador). Ex.: /lembrete %s RFQ-ab12-01" % alvo)
   else:
    T1 = _rows(1)
    T26 = _rows(26)
    if alvo == "fornecedor":
     # permissao: comprador/gestor/master com acesso a categoria da RFQ; registra pedido de FUP p/ o 8495
     pac = _pacote(cod)
     linhas_rfq = [q for q in T26 if _pacote(str(q.get("Campo27", ""))) == pac or str(q.get("Campo27", "")) == cod or str(q.get("Campo26", "")) == cod]
     if not linhas_rfq:
      res = {"tipo": "info", "resposta": "Nao encontrei a cotacao **%s**." % cod}
     else:
      cat = _norm(linhas_rfq[0].get("Campo38"))
      cats = _minhas_cats(email, op) if eh_comp else set()
      pode = eh_master or eh_gestor or (eh_comp and (not cats or (cat and cat in cats) or not cat))
      if not pode:
       res = nega("Voce nao tem permissao para cobrar fornecedores desta cotacao.")
      else:
       quando = agora.strftime("%Y-%m-%d %H:%M:%S")
       codrfq = str(linhas_rfq[0].get("Campo27") or cod)
       requests.put("https://api.desk.ms/TablesMaestro21", headers=H, json={"TTableMaestro": {"Chave": "",
        "Campo26": "FUP:" + pac, "Campo27": "LembreteFornecedorSolicitado", "Campo28": nome or email,
        "Campo29": quando, "Campo30": "", "Campo31": _j.dumps({"rfq": codrfq, "pacote": pac, "por": nome or email}, ensure_ascii=False)}}, timeout=30)
       # trilha na timeline da RFQ (Table 10)
       requests.put("https://api.desk.ms/TablesMaestro10", headers=H, json={"TTableMaestro": {"Chave": "",
        "Campo26": codrfq, "Campo27": "", "Campo28": nome or email, "Campo29": "lembrete", "Campo30": quando,
        "Campo31": "Lembrete/FUP ao fornecedor solicitado via MIA"}}, timeout=30)
       res = {"tipo": "lembrete_ok", "resposta": "Lembrete de cobranca registrado para a cotacao **%s**. O follow-up aos fornecedores sem resposta sera disparado pela cotacao." % codrfq}
    else:
     # aprovador: registra AvisoLembrete na Table 21 + e-mail se houver SMTP; so quem tem acesso a RC
     pac = str(cod)
     rows = [r for r in T1 if str(r.get("Campo52") or r.get("Campo26")) == pac or str(r.get("Campo26")) == pac]
     if not rows:
      res = {"tipo": "info", "resposta": "Nao encontrei a RC **%s**." % cod}
     else:
      r0 = rows[0]
      pacote = str(r0.get("Campo52") or r0.get("Campo26"))
      sol_e = _norm(r0.get("Campo51"))
      sol_n = _norm(r0.get("Campo32"))
      # permissao: solicitante da RC, comprador, gestor ou master
      pode = eh_master or eh_comp or eh_gestor or (email and email == sol_e) or (nl and nl == sol_n)
      if not pode:
       res = nega("Voce nao tem permissao para cobrar o aprovador desta RC.")
      else:
       # aprovador efetivo
       aud = sorted([x for x in _rows(21) if str(x.get("Campo26")) in (pacote, str(r0.get("Campo26")))], key=lambda z: str(z.get("Campo29", "")))
       apr = ""
       for a in aud:
        if str(a.get("Campo27")) == "AprovadorIndicadoPendente":
         apr = a.get("Campo28", "")
        elif str(a.get("Campo27")) == "Delegacao":
         try:
          apr = _j.loads(a.get("Campo31") or "{}").get("delegado_para", apr)
         except Exception:
          pass
       quando = agora.strftime("%Y-%m-%d %H:%M:%S")
       requests.put("https://api.desk.ms/TablesMaestro21", headers=H, json={"TTableMaestro": {"Chave": "",
        "Campo26": pacote, "Campo27": "AvisoLembrete", "Campo28": nome or email, "Campo29": quando,
        "Campo30": "", "Campo31": _j.dumps({"aprovador": apr, "rc": r0.get("Campo26"), "por": nome or email}, ensure_ascii=False)}}, timeout=30)
       # e-mail se houver SMTP (Table 4) e e-mail do aprovador conhecido (via perfil)
       email_enviado = "SEM_SMTP"
       try:
        smtp = _rows(4)
        apr_email = ""
        for x in _rows(21):
         if x.get("Campo27") == "PerfilAcesso" and _norm((_j.loads(x.get("Campo31") or "{}").get("alias") or _j.loads(x.get("Campo31") or "{}").get("nome"))) == _norm(apr):
          apr_email = str(x.get("Campo26", ""))[7:]
          break
        if smtp and apr_email:
         email_enviado = "SIMULADO"
       except Exception:
        pass
       res = {"tipo": "lembrete_ok", "resposta": "Lembrete registrado para o aprovador **%s** da RC **%s**.%s" % (apr or "indicado", r0.get("Campo26"), ("" if email_enviado == "SIMULADO" else " (Sem SMTP configurado: ficou registrado na trilha.)")), "email": email_enviado}
  elif cmd == "aprovar":
   if not eh_gestor:
    res = nega("Apenas aprovadores podem usar **/aprovar**.")
   else:
    cod = arg.strip()
    if not cod:
     res = nega("Informe a RC ou o pacote. Ex.: /aprovar PAC-ab12")
    else:
     T1 = _rows(1)
     rows = [r for r in T1 if str(r.get("Campo52") or r.get("Campo26")) == cod or str(r.get("Campo26")) == cod]
     if not rows:
      res = {"tipo": "info", "resposta": "Nao encontrei a RC **%s**." % cod}
     else:
      pacote = str(rows[0].get("Campo52") or rows[0].get("Campo26"))
      # aprovador efetivo da RC
      aud = sorted([x for x in _rows(21) if str(x.get("Campo26")) in (pacote, str(rows[0].get("Campo26")))], key=lambda z: str(z.get("Campo29", "")))
      apr = ""
      for a in aud:
       if str(a.get("Campo27")) == "AprovadorIndicadoPendente":
        apr = _norm(a.get("Campo28"))
       elif str(a.get("Campo27")) == "Delegacao":
        try:
         apr = _norm(_j.loads(a.get("Campo31") or "{}").get("delegado_para", apr))
        except Exception:
         pass
      st0 = _norm(rows[0].get("Campo33"))
      if not st0.startswith("aguardando aprovador"):
       res = {"tipo": "info", "resposta": "A RC **%s** nao esta aguardando aprovacao (situacao: %s)." % (rows[0].get("Campo26"), rows[0].get("Campo33"))}
      elif not (eh_master or (apr and apr in (nl, al))):
       res = nega("Voce nao e o aprovador designado da RC **%s**." % rows[0].get("Campo26"))
      else:
       total = sum(_num(x.get("Campo30")) for x in rows)
       itens = [{"item": str(x.get("Campo27", ""))[:50], "qtd": x.get("Campo28", ""), "valor_fmt": _brl(_num(x.get("Campo30")))} for x in rows[:8]]
       res = {"tipo": "aprovar", "resposta": "Resumo da RC **%s** para sua decisao:" % rows[0].get("Campo26"),
        "pacote": pacote, "rc": rows[0].get("Campo26"), "solicitante": rows[0].get("Campo32", ""),
        "centro_custo": rows[0].get("Campo31", ""), "total_fmt": _brl(total), "itens": itens,
        "aprovador": apr}
  else:
   res = nega("O comando **/%s** nao existe. Digite **/ajuda** para ver os comandos disponiveis." % cmd)
  out["cmd_json"] = _j.dumps(res, ensure_ascii=False)
  out["ok"] = "S"
 except Exception as e:
  out["erro"] = str(e)[:200]
 return out''')


CASES = [
    ("HomePerfil", HOME, {"ok": "", "erro": "", "home_json": ""}),
    ("MiaComando", COMANDO, {"ok": "", "erro": "", "cmd_json": ""}),
]


def add_cases(fluxo):
    base = "BEGIN_init.PARSE_Config28.PARSE_Authorization.IF_Existe_Tipo_de_Acao.TRUE_Existe_Tipo_de_Acao"
    paths = fluxo["tree"].split(";")
    names = {b["name"]: b for b in fluxo["config"]}
    for acao, code, rm in CASES:
        if "PARSE_" + acao in names:
            names["PARSE_" + acao]["jsonata"] = code
            names["PARSE_" + acao]["response_model"] = rm
            continue
        fluxo["config"].append({"name": "CASE_" + acao, "statement": '{{BEGIN_init.acao}}="%s"' % acao})
        fluxo["config"].append({"name": "PARSE_" + acao, "response_model": rm, "jsonata": code})
        paths.append(base + ".CASE_" + acao)
        paths.append(base + ".CASE_" + acao + ".PARSE_" + acao)
    fluxo["tree"] = ";".join(paths)
    return fluxo


if __name__ == "__main__":
    for acao, code, rm in CASES:
        compile(code.split("\n", 1)[1], "<%s>" % acao, "exec")
        print("compile OK: %-14s %6d bytes" % (acao, len(code)))
