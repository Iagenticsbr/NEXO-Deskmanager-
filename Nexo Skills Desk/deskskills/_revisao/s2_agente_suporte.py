 # ------------------------------------------------------------ v1.3 SUPORTE: diagnostico (so leitura), codigo do bloco (mascarado) e ponte do usuario
# __COMUM_FIX__

 SUP_URL = "__SUP_URL__"
 NEXO_CHAVE = "__NEXO_CHAVE__"

 def data_log(s):
  s = str(s or "").strip()
  m = re.match(r"(\d{2})/(\d{2})/(\d{2,4}) (\d{2}):(\d{2})(?::(\d{2}))?", s)
  if m:
   a = m.group(3); a = ("20" + a) if len(a) == 2 else a
   return "%s-%s-%s %s:%s:%s" % (a, m.group(2), m.group(1), m.group(4), m.group(5), m.group(6) or "00")
  return s[:19]

 def minutos(a, z):
  try:
   ta = time.mktime(time.strptime(a[:19], "%Y-%m-%d %H:%M:%S")); tz = time.mktime(time.strptime(z[:19], "%Y-%m-%d %H:%M:%S"))
   return int(round((tz - ta) / 60.0))
  except Exception:
   return None

 def nexo_consts():
  tm, fl = pull(NEXO_CHAVE)
  if tm.get("Nome") != "NEXO":
   raise Falha("Maestro NEXO nao encontrado (%s)" % NEXO_CHAVE)
  return dict((str(c.get("key")), str(c.get("value") or "")) for c in fl.get("constants") or []), fl

 MOD_TELA = {"rc": ("Cotacao", "Catalogo", "Acessos"), "minhas": ("Cotacao",), "apr": ("Aprovacao", "Acessos"), "alc": ("Aprovacao", "Cotacao"),
             "rfq": ("Cotacao", "Fornecedores", "E-mail"), "spend": (), "cfg": ("Configuracao", "Integracao"), "adm": ("Acessos",), "torre": ()}

 def a_diagnostico(par):
  ch = re.sub(r"\D", "", str(par.get("maestro") or ""))[:8]; tela = str(par.get("tela") or "")[:30]
  quando = str(par.get("quando") or "")[:19] or time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(time.time() - 3 * 3600))
  ms = lista_toda("/Maestro", "Nome"); nomes = dict((str(m.get("Chave")), str(m.get("Nome"))) for m in ms)
  cands = []; tabs = []
  if ch in nomes:
   cands.append(ch)
   try:
    tm, fl = pull(ch); tabs, chama, crs = refs(fl, HOST["p"])
    cands += [c for c in chama if c in nomes and nomes[c] not in PROTEGIDOS]
   except Exception:
    pass
  if NEXO_CHAVE in nomes and (tela in ("", "home", "rc") or not ch):
   cands.append(NEXO_CHAVE)
  vistos = []
  for c in cands:
   if c not in vistos and nomes.get(c) not in PROTEGIDOS:
    vistos.append(c)
  cands = vistos[:6]
  achados = []; analisados = []
  for c in cands:
   if time.time() - T0 > 140:
    break
   try:
    s = a_saude_maestro({"chave": c, "n": 12})
   except Exception as e:
    continue
   analisados.append({"maestro": c, "nome": nomes.get(c), "execucoes": s.get("execucoes"), "amostra": s.get("amostra"), "falhas": s.get("falhas")})
   for x in s.get("execucoes_recentes") or []:
    if x.get("ok") != "N":
     continue
    q = data_log(x.get("quando")); dm = minutos(q, quando)
    if dm is None or dm < -30 or dm > 24 * 60:
     continue
    achados.append({"maestro": c, "nome": nomes.get(c), "bloco": x.get("bloco") or "", "detalhe": x.get("detalhe") or x.get("status"), "acao": x.get("acao") or "",
                    "quando": q, "minutos_antes": dm})
  achados.sort(key=lambda a: abs(a["minutos_antes"]))
  bloqueadas = []
  for n in tabs[:8]:
   if time.time() - T0 > 160:
    break
   if linhas(n) is None:
    bloqueadas.append(n)
  teste = None
  try:
   cs, _ = nexo_consts()
   fr = json.loads(base64.b64decode(cs.get("CST_NX_FRAMES_B64") or "e30=").decode())
   url = fr.get(tela)
   if url and time.time() - T0 < 170:
    t1 = time.time()
    r = requests.get(url + ("&" if "?" in url else "?") + "_v=%d" % int(t1), timeout=40)
    ms_ = int((time.time() - t1) * 1000); tx = (r.text or "").strip()
    ok = r.status_code == 200 and tx[:1] == "<" and len(tx) > 400
    teste = {"ok": "S" if ok else "N", "ms": ms_, "http": r.status_code, "detalhe": "tela abriu" if ok else ("resposta inesperada: " + re.sub(r"<[^>]+>", " ", tx[:160]).strip())}
  except Exception as e:
   teste = {"ok": "N", "ms": None, "detalhe": "nao consegui abrir a tela: " + str(e)[:100]}
  riscos = []
  if time.time() - T0 < 150:
   try:
    rr = a_riscos()
    rel = MOD_TELA.get(tela, ())
    riscos = [r for r in rr.get("riscos") or [] if r.get("nivel") == "alto" or any(k.lower() in str(r.get("modulo", "")).lower() for k in rel)][:8]
   except Exception:
    pass
  perto = [a for a in achados if abs(a["minutos_antes"]) <= 60]
  if perto:
   a = perto[0]; conf = "alta"
   causa = "Falha no Maestro %s (#%s), bloco %s%s, %s min antes da abertura do ticket: %s" % (a["nome"], a["maestro"], a["bloco"], (", acao " + a["acao"]) if a["acao"] else "", a["minutos_antes"], a["detalhe"])
   cli = "Identificamos uma falha técnica no momento em que você usou o Nexo. A equipe já recebeu os detalhes e vai tratar a correção."
  elif bloqueadas:
   conf = "media"; causa = "Tables sem leitura usadas pela tela: %s (bloqueio da plataforma ou permissao)." % ", ".join(str(x) for x in bloqueadas)
   cli = "Encontramos um problema de acesso a dados usado por esta tela. A equipe de suporte vai tratar."
  elif teste and teste.get("ok") == "N":
   conf = "media"; causa = "A tela '%s' nao abriu no teste do agente: %s" % (tela, teste.get("detalhe"))
   cli = "Conseguimos reproduzir o problema ao abrir a tela. A equipe de suporte vai tratar."
  elif achados:
   a = achados[0]; conf = "media"
   causa = "Falha recente (%s) no Maestro %s, bloco %s: %s" % (a["quando"], a["nome"], a["bloco"], a["detalhe"])
   cli = "Encontramos falhas técnicas recentes relacionadas a esta tela. A equipe de suporte vai analisar."
  elif riscos:
   conf = "baixa"; causa = "Nenhuma falha registrada perto do horario. Riscos de configuracao: " + "; ".join(r.get("titulo", "") for r in riscos[:3])
   cli = "Não encontramos erro técnico registrado no horário; verificamos a configuração do ambiente e a equipe vai analisar com você."
  else:
   conf = "baixa"; causa = "Nenhuma falha registrada nas execucoes recentes e a tela abriu normalmente: provavel duvida de uso, dado ou permissao."
   cli = "Não encontramos erro técnico no ambiente. A equipe de suporte vai analisar e falar com você."
  return {"ok": "S", "prefixo": HOST["p"], "confianca": conf, "causa_provavel": causa, "resumo_cliente": cli, "achados": achados[:12], "analisados": analisados,
          "tabelas_bloqueadas": bloqueadas, "teste_tela": teste, "riscos": riscos, "tela": tela, "referencia": quando,
          "duracao_s": int(time.time() - T0)}

 def a_codigo_bloco(par):
  ch = re.sub(r"\D", "", str(par.get("chave") or ""))
  if not ch:
   nome = str(par.get("nome") or "").strip()
   achou = [str(m.get("Chave")) for m in lista_toda("/Maestro", "Nome") if str(m.get("Nome")) == nome]
   if len(achou) != 1:
    raise Falha("Maestro '%s' %s neste ambiente" % (nome, "nao existe" if not achou else "existe mais de uma vez"))
   ch = achou[0]
  tm, fl = pull(ch)
  if not tm.get("Nome"):
   raise Falha("Maestro %s nao encontrado" % ch)
  if tm.get("Nome") in PROTEGIDOS:
   raise Falha("Maestro protegido")
  bl = ler_bloco(fl, str(par.get("bloco") or ""))
  mas, mapa = mascarar(bl["jsonata"])
  # base64: a plataforma substitui chaves duplas na RESPOSTA do Maestro (o codigo chegaria alterado)
  return {"ok": "S", "chave": ch, "nome": tm.get("Nome"), "bloco": bl["name"], "tipo": tipo_bloco(bl["jsonata"]),
          "codigo_b64": base64.b64encode(mas.encode("utf-8")).decode("ascii"), "sha": sha(mas), "tamanho": len(mas), "segredos_ocultos": len(mapa)}

 def b64u(raw):
  return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")

 def sup_usuario():
  """Pedido do botao Suporte da casca: valida a sessao do Nexo (ctx assinado pelo NEXO deste ambiente) e repassa ao Manager, assinado."""
  if not SUP_URL.startswith("https://"):
   raise Falha("Suporte nao configurado neste ambiente.")
  ac = str(b.get("sup") or "")
  campos = {"abrir": ("tipo", "urgencia", "titulo", "descricao", "tela", "tela_nome", "maestro", "navegador", "tamanho"), "meus": (), "ver": ("cod",), "responder": ("cod", "texto")}
  if ac not in campos:
   raise Falha("Acao de suporte desconhecida.")
  ctx = str(b.get("ctx") or "")
  if "." not in ctx or len(ctx) > 2000:
   raise Falha("Sessao do Nexo invalida. Recarregue a pagina.")
  cs, _ = nexo_consts(); sec = cs.get("CST_NX_SECRET") or ""
  part, sig = ctx.split(".", 1)
  if len(sec) < 16 or not hmac.compare_digest(b64u(hmac.new(sec.encode(), ("nx1." + part).encode(), hashlib.sha256).digest()), sig):
   raise Falha("Sessao do Nexo invalida. Recarregue a pagina.")
  pl = json.loads(base64.urlsafe_b64decode((part + "=" * (-len(part) % 4)).encode()).decode("utf-8"))
  if int(pl.get("x") or 0) < time.time():
   raise Falha("Sessao do Nexo expirada. Recarregue a pagina.")
  params = dict((k, str(b.get(k) or "")[:4000]) for k in campos[ac])
  params["email"] = str(pl.get("e") or "").strip().lower()[:120]; params["nome"] = str(pl.get("n") or "")[:120]
  ts = str(int(time.time()))
  base = "sup|%s|%s|%s|%s" % (HOST["p"], ac, ts, json.dumps(params, sort_keys=True, separators=(",", ":"), ensure_ascii=False))
  try:
   r = requests.post(SUP_URL, json={"cli": ac, "origem": HOST["p"], "ts": ts, "params": params,
                                   "sig": hmac.new(SEGREDO.encode(), base.encode("utf-8"), hashlib.sha256).hexdigest()}, timeout=150)
   j = r.json()
  except Exception:
   raise Falha("O suporte nao respondeu agora. Tente de novo em instantes.")
  if isinstance(j, dict) and isinstance(j.get("resultado"), dict):
   j = j["resultado"]
  return j if isinstance(j, dict) else {"ok": "N", "erro": "Resposta inesperada do suporte."}

