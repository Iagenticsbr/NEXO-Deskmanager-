#python,resultado!
def logica(memoria):
 # =====================================================================
 # Nexo - Agente de Gestao (instalado em CADA ambiente que tem o Nexo)
 # Responde SOMENTE a pedidos assinados pelo Nexo Manager (HMAC com o
 # segredo deste ambiente, janela de 5 min). Usa o token do proprio
 # ambiente (CRON_comprai_auth). Nesta versao: so LEITURA.
 # =====================================================================
 import requests, json, re, time, hmac, hashlib, base64, ast
 b = memoria.get("BEGIN_init", {}) or {}
 SEGREDO = "__AGENTE_SEGREDO__"
 VERSAO = "1.3"
 T0 = time.time()

 class Falha(Exception):
  pass

 def token():
  a = memoria.get("PARSE_Authorization") or {}
  t = str((a.get("Authorization") if isinstance(a, dict) else "") or "").strip()
  if not t:
   raise Falha("token do ambiente indisponivel (CRON_comprai_auth)")
  return t

 def autenticar():
  acao = str(b.get("acao") or ""); ts = str(b.get("ts") or ""); sig = str(b.get("sig") or "")
  par = b.get("params") or {}
  if not ts.isdigit() or abs(time.time() - int(ts)) > 300:
   raise Falha("pedido expirado ou sem horario")
  base = "%s|%s|%s" % (acao, ts, json.dumps(par, sort_keys=True, separators=(",", ":"), ensure_ascii=False))
  esp = hmac.new(SEGREDO.encode(), base.encode("utf-8"), hashlib.sha256).hexdigest()
  if SEGREDO.startswith("__") or not hmac.compare_digest(esp, sig):
   raise Falha("assinatura invalida")
  return acao, par

 TK = None
 def H():
  return {"Authorization": TK, "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8", "X-Requested-With": "XMLHttpRequest"}

 HOST = {"h": ""}
 def post(caminho, form, timeout=60):
  r = requests.post(HOST["h"] + caminho, data=form, headers=H(), timeout=timeout)
  try:
   return r.json()
  except Exception:
   return {"erro": "resposta inesperada (HTTP %d)" % r.status_code}

 def dados(d, **e):
  f = {"Dados": json.dumps(d, ensure_ascii=False)}; f.update(e); return f

 def lista_toda(caminho, campo):
  vistos = {}
  for o in ([], [{"Coluna": "Chave", "Direcao": "true"}], [{"Coluna": "Chave", "Direcao": "false"}], [{"Coluna": campo, "Direcao": "true"}], [{"Coluna": campo, "Direcao": "false"}]):
   r = post(caminho + "/lista", dados({"Pesquisa": "", "Ativo": "1", "Ordem": o}, App="Panel", Mobile="false"))
   for x in r.get("root") or []:
    vistos[str(x.get("Chave"))] = x
   try:
    if len(vistos) >= int(r.get("total") or 0):
     break
   except Exception:
    break
  return list(vistos.values())

 def pull(ch):
  r = post("/Maestro", dados({"Chave": str(ch)}, Origem="Construtor", App="Ticket"), timeout=90)
  tm = r.get("TMaestro") or {}
  try:
   fl = json.loads(tm.get("Fluxo") or "{}")
  except Exception:
   fl = {}
  return tm, fl

 def logs(ch):
  r = requests.post(HOST["h"] + "/Logs/lista", data="Chave=%s&Local=Maestro&Item=&Extra=&Aba=Aba4Maestro&App=Panel" % ch, headers=H(), timeout=45)
  try:
   return r.json()
  except Exception:
   return {}

 def lz_dec(enc):
  data = base64.b64decode(enc); out = bytearray(); i = 0
  while i < len(data):
   flags = data[i]; i += 1
   for bit in range(8):
    if i >= len(data):
     break
    if flags & (1 << bit):
     a, c = data[i], data[i + 1]; i += 2
     dist = ((a << 4) | (c >> 4)) + 1
     for _ in range((c & 15) + 3):
      out.append(out[-dist])
    else:
     out.append(data[i]); i += 1
  return out.decode("utf-8", "replace")

 def refs(fluxo, pref):
  t = json.dumps(fluxo, ensure_ascii=False)
  for c in fluxo.get("constants") or []:
   k = str(c.get("key", "")); v = str(c.get("value", ""))
   try:
    if k.endswith("_LZSS") and v:
     t += lz_dec(v)
    elif k.endswith("_B64") and v:
     t += base64.b64decode(v).decode("utf-8", "replace")
   except Exception:
    pass
  tabs = set(int(x) for x in re.findall(r"TablesMaestro(\d+)(?!\d)", t))
  tabs |= set(int(x) for x in re.findall(r"\b[A-Z_]*TID[A-Z_0-9]*\s*=\s*(\d+)\b", t))
  chama = sorted(set(re.findall(r"\b" + re.escape(pref) + r"\.(\d{3,6})\.[A-Za-z0-9]{12,}", t)))
  crons = sorted(set(re.findall(r"CRON_[A-Za-z0-9_]+", t)) | set(fluxo.get("cron") or []))
  return sorted(tabs), chama, crons

 def a_info():
  ms = lista_toda("/Maestro", "Nome"); tb = lista_toda("/TablesCMaestro", "Titulo")
  em = lista_toda("/EmbedMaestro", "Titulo"); cr = lista_toda("/CronMaestro", "Nome")
  return {"ok": "S", "versao_agente": VERSAO, "prefixo": HOST["p"], "maestros": len(ms), "tables": len(tb), "embeds": len(em), "crons": len(cr),
          "nexo": any(m.get("Nome") == "NEXO" for m in ms)}

 def a_grafo():
  pref = HOST["p"]
  ms = lista_toda("/Maestro", "Nome")
  nos = []; todos_tabs = set()
  for m in sorted(ms, key=lambda x: int(x.get("Chave") or 0)):
   ch = str(m.get("Chave"))
   if time.time() - T0 > 200:
    nos.append({"chave": ch, "nome": m.get("Nome"), "pendente": "S"}); continue
   tm, fl = pull(ch)
   tabs, chama, crons = refs(fl, pref)
   todos_tabs |= set(tabs)
   lg = logs(ch)
   h = hashlib.sha1(json.dumps(fl, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()[:10]
   nos.append({"chave": ch, "nome": m.get("Nome"), "blocos": len(fl.get("config") or []), "tables": tabs, "chama": [c for c in chama if c != ch],
               "crons": crons, "hash": h, "execucoes": int(lg.get("total") or 0), "ultima": ((lg.get("root") or [{}])[0].get("Data") or "") + " " + ((lg.get("root") or [{}])[0].get("Hora") or "")})
  tb = lista_toda("/TablesCMaestro", "Titulo")
  tabelas = []
  for t in sorted(tb, key=lambda x: int(str(x.get("Chave")))):
   n = int(str(t.get("Chave")))
   ok = "?"
   if n in todos_tabs and time.time() - T0 < 215:
    try:
     r = requests.post("https://api.desk.ms/TablesMaestro%d/lista" % n, headers={"Authorization": TK, "Content-Type": "application/json"},
                       json={"Pesquisa": "nx_mgr_ping_inexistente", "Ativo": "1"}, timeout=25)
     j = r.json()
     ok = "S" if (r.status_code == 200 and isinstance(j, dict) and not j.get("erro")) else "N"
    except Exception:
     ok = "N"
   tabelas.append({"numero": n, "titulo": t.get("Titulo"), "lista_ok": ok, "usada": n in todos_tabs})
  crs = []
  for c in lista_toda("/CronMaestro", "Nome"):
   d = post("/CronMaestro", {"Chave": str(c.get("Chave")), "OrigemID": "", "App": "Panel"})
   crs.append({"nome": (d.get("TCronMaestro") or {}).get("Nome") or c.get("Nome"), "ativo": (d.get("TCron") or {}).get("Ativar"), "tipo": str((d.get("TCronMaestro") or {}).get("Tipo"))})
  embs = []
  for e in lista_toda("/EmbedMaestro", "Titulo"):
   d = (post("/EmbedMaestro", {"Chave": str(e.get("Chave")), "OrigemID": "", "App": "Panel"}).get("TEmbedMaestro") or {})
   cods = re.findall(r'"(\d+)"\s*:', str(d.get("CodMaestro") or ""))
   embs.append({"titulo": d.get("Titulo"), "maestro": cods[0] if cods else "", "onde": "Space" if d.get("NomeAbaOper") else ("Portal" if d.get("NomeMenuPortal") else "Menu do operador")})
  return {"ok": "S", "prefixo": pref, "maestros": nos, "tables": tabelas, "crons": crs, "embeds": embs, "gerado_em": time.strftime("%Y-%m-%d %H:%M:%S")}

 def a_saude_maestro(par):
  ch = str(par.get("chave") or "")
  if not ch.isdigit():
   raise Falha("chave invalida")
  lg = logs(ch); rows = lg.get("root") or []
  tm, fl = pull(ch)
  nomes = sorted(set(str(x.get("name")) for x in fl.get("config") or [] if x.get("name")), key=lambda s: -len(s))
  def analisar(txt):
   """devolve (bloco, detalhe) da 1a falha ou ("","") - usa os nomes reais dos blocos (o log cola o nome na msg anterior)"""
   iniciados = []; resultados = {}
   for nm in nomes:
    for m in re.finditer(re.escape(nm) + r" Iniciando", txt):
     iniciados.append((m.start(), nm))
    for m in re.finditer(re.escape(nm) + r" ?(\d{3})-", txt):
     resto = txt[m.end():m.end() + 220]
     corte = min([resto.find(n2) for n2 in nomes if resto.find(n2) >= 0] or [len(resto)])
     resultados.setdefault(nm, []).append((m.start(), m.group(1), resto[:corte].strip()))
   for pos, nm in sorted(iniciados):
    rs = resultados.get(nm) or []
    if not rs:
     if nm.split("_")[0] in ("CASE", "IF", "TRUE", "FALSE"):
      continue  # o log dos CASE nao repete o nome ("CASE_X Iniciando... 500-FALSE!")
     ult = max(p for p, n in iniciados)
     if pos == ult:
      return nm, "bloco iniciou e nao terminou (erro ou tempo esgotado)"
     continue
    for p, cod, msg in rs:
     if not cod.startswith("2") and not msg.upper().startswith("FALSE"):
      return nm, ("%s-%s" % (cod, msg))[:240]
   return "", ""
  out = []; falhas = 0
  for x in rows[:int(par.get("n") or 15)]:
   desc = str(x.get("Descricao") or "").replace("\\/", "/")
   links = re.findall(r'href="([^"]+)"', desc)
   ex = {"quando": "%s %s" % (x.get("Data"), x.get("Hora")), "status": re.sub(r"<.*", "", desc).strip()[:60], "ok": "S", "bloco": "", "detalhe": ""}
   lm = [u for u in links if "log.info" in u]
   if lm and time.time() - T0 < 210:
    try:
     txt = re.sub(r"\s+", " ", requests.get(lm[0], timeout=20).text)
     bl, det = analisar(txt)
     if bl:
      ex.update({"ok": "N", "bloco": bl, "detalhe": det})
      rq = [u for u in links if "request.info" in u]
      if rq:
       try:
        rb = requests.get(rq[0], timeout=15).text
        mm = re.search(r'"acao"\s*:\s*"([^"]{1,60})"', rb)
        ex["acao"] = mm.group(1) if mm else "(abertura da tela)"
       except Exception:
        pass
    except Exception as e:
     ex["detalhe"] = "log indisponivel"
   if not ex["status"].lower().startswith("sucesso") and ex["ok"] == "S":
    ex["ok"] = "N"; ex["detalhe"] = ex["detalhe"] or ex["status"]
   if ex["ok"] == "N":
    falhas += 1
   out.append(ex)
  return {"ok": "S", "chave": ch, "execucoes": int(lg.get("total") or 0), "amostra": len(out), "falhas": falhas, "execucoes_recentes": out}

 # ------------------------------------------------------------ uso (dados reais das Tables do Nexo) e riscos
 def linhas(n):
  try:
   r = requests.post("https://api.desk.ms/TablesMaestro%d/lista" % n, headers={"Authorization": TK, "Content-Type": "application/json"},
                     json={"Pesquisa": "", "Ativo": "1"}, timeout=60)
   j = r.json()
   if r.status_code != 200 or not isinstance(j, dict) or j.get("erro"):
    return None
   return j.get("root") or []
  except Exception:
   return None

 def eh_teste(x):
  t = json.dumps(x, ensure_ascii=False)
  return "[TESTE REG]" in t or "Teste Regressao" in t or "teste-reg" in t.lower() or " E2E" in t

 def dia(v):
  v = str(v or "").strip()
  m = re.match(r"^(\d{4})-(\d{2})-(\d{2})", v)
  if m:
   return "%s-%s-%s" % m.groups()
  m = re.match(r"^(\d{2})/(\d{2})/(\d{4})", v)
  if m:
   return "%s-%s-%s" % (m.group(3), m.group(2), m.group(1))
  m = re.match(r"^(\d{2})/(\d{2})/(\d{2})\b", v)
  if m:
   return "20%s-%s-%s" % (m.group(3), m.group(2), m.group(1))
  return ""

 def num(v):
  try:
   return float(str(v or "0").replace("R$", "").replace(" ", "").replace(".", "").replace(",", ".")) if "," in str(v or "") else float(str(v or "0") or 0)
  except Exception:
   return 0.0

 CONFIG_T21 = ("ConfigNexo", "PerfilAcesso", "CompradorConfig")

 def a_uso(par):
  dias = max(1, min(366, int(par.get("dias") or 30)))
  hoje = time.strftime("%Y-%m-%d"); ini = time.strftime("%Y-%m-%d", time.localtime(time.time() - (dias - 1) * 86400))
  mods = {"Abertura de RC": {}, "Rascunhos": {}, "Aprovacoes e alcada": {}, "Convites a fornecedores": {}, "Negociacao e follow-up": {},
          "Propostas (portal do fornecedor)": {}, "Ordens de compra": {}, "Configuracao e acessos": {}}
  usuarios = {}; k = {"rcs": 0, "valor_rcs": 0.0, "convites": 0, "respondidos": 0, "propostas": 0, "ocs": 0, "valor_ocs": 0.0}
  indisponivel = []
  def soma(mod, d, quem=""):
   if d and ini <= d <= hoje:
    mods[mod][d] = mods[mod].get(d, 0) + 1
    if quem:
     usuarios[quem] = usuarios.get(quem, 0) + 1
    return True
   return False
  fontes = ((1, "T1 RCs"), (20, "T20 rascunhos"), (21, "T21 eventos"), (6, "T6 convites"), (10, "T10 timeline"), (7, "T7 propostas"), (11, "T11 OCs"))
  dados_t = {}
  for n, nome in fontes:
   rs = linhas(n)
   if rs is None:
    indisponivel.append(nome)
   dados_t[n] = [x for x in (rs or []) if not eh_teste(x)]
  for x in dados_t[1]:
   if soma("Abertura de RC", dia(x.get("Campo34")), str(x.get("Campo32") or "").strip()):
    k["rcs"] += 1; k["valor_rcs"] += num(x.get("Campo30"))
  for x in dados_t[20]:
   soma("Rascunhos", dia(x.get("Campo29")))
  for x in dados_t[21]:
   tipo = str(x.get("Campo27") or "")
   if tipo.startswith("PesquisaSatisfacao"):
    continue  # R28: respostas da pesquisa ficam na acao "satisfacao", nao contam como uso
   soma("Configuracao e acessos" if tipo in CONFIG_T21 or tipo.startswith("CFG") else "Aprovacoes e alcada", dia(x.get("Campo29")), str(x.get("Campo28") or "").strip())
  for x in dados_t[6]:
   if soma("Convites a fornecedores", dia(x.get("Campo36"))):
    k["convites"] += 1
    if str(x.get("Campo34") or "").lower().startswith("respond"):
     k["respondidos"] += 1
  for x in dados_t[10]:
   if str(x.get("Campo29") or "") != "convite":
    soma("Negociacao e follow-up", dia(x.get("Campo30")))
  for x in dados_t[7]:
   if soma("Propostas (portal do fornecedor)", dia(x.get("Campo32"))):
    k["propostas"] += 1
  for x in dados_t[11]:
   if soma("Ordens de compra", dia(x.get("Campo37"))):
    k["ocs"] += 1; k["valor_ocs"] += num(x.get("Campo41") or x.get("Campo1"))
  # execucoes por Maestro (total acumulado e ultima execucao)
  ex = []
  for m in lista_toda("/Maestro", "Nome"):
   if time.time() - T0 > 200:
    break
   lg = logs(str(m.get("Chave")))
   rows = lg.get("root") or []
   ult = dia((rows[0].get("Data") if rows else "") or "")
   ex.append({"chave": str(m.get("Chave")), "nome": m.get("Nome"), "execucoes": int(lg.get("total") or 0),
              "ultima": ((rows[0].get("Data") or "") + " " + (rows[0].get("Hora") or "")).strip() if rows else "",
              "no_periodo": sum(1 for r in rows if ini <= dia(r.get("Data")) <= hoje), "amostra": len(rows)})
  ex.sort(key=lambda z: -z["execucoes"])
  return {"ok": "S", "prefixo": HOST["p"], "inicio": ini, "fim": hoje, "dias": dias, "modulos": mods, "kpis": k,
          "usuarios_ativos": sorted(({"nome": a, "eventos": b} for a, b in usuarios.items() if a), key=lambda z: -z["eventos"]),
          "execucoes_por_maestro": ex, "fontes_indisponiveis": indisponivel}

 def a_riscos():
  R = []
  def add(nivel, modulo, titulo, detalhe, acao):
   R.append({"nivel": nivel, "modulo": modulo, "titulo": titulo, "detalhe": detalhe, "como_resolver": acao})
  hoje = time.time()
  def idade(v):
   d = dia(v)
   try:
    return (hoje - time.mktime(time.strptime(d, "%Y-%m-%d"))) / 86400.0
   except Exception:
    return 0
  t4 = linhas(4)
  if t4 is None:
   add("alto", "E-mail", "Table de SMTP sem leitura", "A Table 4 (SMTP) nao respondeu a listagem.", "Conferir a Table 4 no Painel.")
  elif not [x for x in t4 if str(x.get("Campo27") or "").strip() and str(x.get("Campo29") or "").strip()]:
   add("alto", "E-mail", "SMTP nao configurado", "Convites a fornecedores, avisos de aprovacao e lembretes nao sao enviados (rodam em modo simulado).", "Configurar o SMTP em Configuracoes > E-mail (SMTP).")
  if linhas(5) is None:
   add("alto", "Alcada", "Configuracao de alcada bloqueada (Table 5)", "A Table 5 nao responde a listagem: telas e robo de alcada que leem por /lista nao enxergam as regras.", "Aplicar a correcao da leitura pela Chave 70 (pendente) ou pedir ao suporte para destravar a Table 5.")
  t6 = linhas(6) or []
  sem_email = [x for x in t6 if not str(x.get("Campo32") or "").strip() and not eh_teste(x)]
  if sem_email:
   add("alto", "Cotacao", "Fornecedor convidado sem e-mail", "%d convite(s) sem e-mail do fornecedor: o envio falha no SMTP (erro 553)." % len(sem_email), "Completar o e-mail do fornecedor no cadastro e reenviar o convite.")
  parados = [x for x in t6 if str(x.get("Campo34") or "") == "Convidado" and idade(x.get("Campo36")) > 7 and not eh_teste(x)]
  if parados:
   add("medio", "Cotacao", "Convites sem resposta ha mais de 7 dias", "%d convite(s) sem proposta." % len(parados), "Usar /lembrete fornecedor ou conferir o e-mail do fornecedor.")
  t1 = [x for x in (linhas(1) or []) if not eh_teste(x)]
  t26 = linhas(26) or []
  rcs_cot = set(str(x.get("Campo26")) for x in t26)
  aprov = [x for x in t1 if str(x.get("Campo33") or "").lower() == "aprovado" and str(x.get("Campo26")) not in rcs_cot and idade(x.get("Campo34")) > 3]
  if aprov:
   add("medio", "Cotacao", "RCs aprovadas sem cotacao", "%d RC(s) aprovadas ha mais de 3 dias ainda sem RFQ." % len(aprov), "Gerar a RFQ na Central de Cotacoes ou conferir o comprador da categoria.")
  abertas = [x for x in t1 if str(x.get("Campo33") or "").lower() in ("aberto", "pendente") and idade(x.get("Campo34")) > 5]
  if abertas:
   add("medio", "Alcada", "RCs paradas aguardando aprovacao", "%d RC(s) abertas ha mais de 5 dias." % len(abertas), "Conferir aprovadores, ausencias e a regra de alcada.")
  t21 = linhas(21) or []
  perf = {}
  for x in t21:
   if str(x.get("Campo27")) == "PerfilAcesso" and not eh_teste(x):
    try:
     dd = json.loads(x.get("Campo31") or "{}")
     if str(dd.get("ativo", "S")).upper() != "N":
      for p in dd.get("perfis") or []:
       perf[p] = perf.get(p, 0) + 1
    except Exception:
     pass
  if not perf.get("comprador"):
   add("medio", "Acessos", "Nenhum comprador cadastrado", "Sem perfil comprador, ninguem alem do master ve a Central de Cotacoes.", "Cadastrar compradores em Equipe e acessos.")
  if not perf.get("gestor"):
   add("baixo", "Acessos", "Nenhum gestor cadastrado", "Sem gestor, a aprovacao pelo aprovador indicado nao tem quem aprove.", "Cadastrar gestores em Equipe e acessos.")
  if not [x for x in t21 if str(x.get("Campo27")) == "CompradorConfig" and not eh_teste(x)]:
   add("baixo", "Cotacao", "Compradores sem categoria", "Nenhum vinculo comprador x categoria: todos os compradores veem todas as RCs.", "Vincular categorias na Central de Compradores.")
  t17 = linhas(17)
  if t17 is not None and not t17:
   add("baixo", "Catalogo", "Catalogo de materiais vazio", "A busca de itens e a auto-categorizacao ficam sem base.", "Importar o Master Data (planilha do catalogo).")
  for c in lista_toda("/CronMaestro", "Nome"):
   d = post("/CronMaestro", {"Chave": str(c.get("Chave")), "OrigemID": "", "App": "Panel"})
   nm = (d.get("TCronMaestro") or {}).get("Nome") or c.get("Nome")
   if (d.get("TCron") or {}).get("Ativar") != "S":
    add("alto" if nm == "CRON_comprai_auth" else "baixo", "Integracao", "Cron desligado: %s" % nm,
        "Sem o token do ambiente, nenhum Maestro do Nexo consegue ler/gravar." if nm == "CRON_comprai_auth" else "Rotina automatica parada (follow-up/SLA).",
        "Ativar o cron no Painel > Maestro > Crons.")
  ordem = {"alto": 0, "medio": 1, "baixo": 2}
  R.sort(key=lambda r: ordem.get(r["nivel"], 3))
  return {"ok": "S", "prefixo": HOST["p"], "riscos": R, "perfis": perf, "gerado_em": time.strftime("%Y-%m-%d %H:%M:%S")}

 # ------------------------------------------------------------ R28 pesquisa de satisfacao (Table 21, gravada pelo 8784)
 SAT_MODS = {"rc": "Abertura de RC", "minhas": "Minhas requisicoes", "mia": "MIA (assistente)", "apr": "Aprovacoes e ausencia",
             "alc": "Fila de RCs e alcada", "rfq": "Cotacoes, propostas e OC", "spend": "Spend", "torre": "Sala de comando", "adm": "Administracao e configuracoes"}

 def a_satisfacao(par):
  dias = int(par.get("dias") or 0)
  ini = time.strftime("%Y-%m-%d", time.localtime(time.time() - (dias - 1) * 86400)) if dias > 0 else "0000-00-00"
  t21 = linhas(21)
  if t21 is None:
   raise Falha("Table 21 sem leitura")
  resp = {}; flags = {}
  for x in t21:
   tipo = str(x.get("Campo27") or "")
   if not tipo.startswith("PesquisaSatisfacao") or eh_teste(x):
    continue
   quem = str(x.get("Campo26") or "")[7:].strip().lower()
   quando = str(x.get("Campo29") or "")[:19]
   try:
    dd = json.loads(x.get("Campo31") or "{}")
   except Exception:
    dd = {}
   if tipo == "PesquisaSatisfacao":
    if quando[:10] < ini:
     continue
    k = (quem, str(x.get("Campo30") or ""))
    if k not in resp or quando >= resp[k]["quando"]:
     resp[k] = {"quando": quando, "email": quem, "nome": str(x.get("Campo28") or ""), "ciclo": k[1], "d": dd}
   else:
    flags.setdefault(quem, []).append((quando, str(dd.get("tipo") or "")))
  def media(vs):
   vs = [v for v in vs if isinstance(v, (int, float))]
   return round(sum(vs) / float(len(vs)), 2) if vs else None
  R = sorted(resp.values(), key=lambda z: z["quando"], reverse=True)
  def dist(campo, lo, hi):
   o = dict((str(i), 0) for i in range(lo, hi + 1))
   for r in R:
    v = r["d"].get(campo)
    if isinstance(v, int) and lo <= v <= hi:
     o[str(v)] += 1
   return o
  nps = [r["d"].get("nps") for r in R if isinstance(r["d"].get("nps"), int)]
  pro = len([v for v in nps if v >= 9]); det = len([v for v in nps if v <= 6])
  mods = {}
  for r in R:
   for mid, v in (r["d"].get("modulos") or {}).items():
    m = mods.setdefault(mid, {"nome": SAT_MODS.get(mid, mid), "notas": [], "nao_uso": 0})
    if v == 0:
     m["nao_uso"] += 1
    elif isinstance(v, int) and 1 <= v <= 5:
     m["notas"].append(v)
  modulos = dict((k, {"nome": m["nome"], "n": len(m["notas"]), "media": media(m["notas"]), "nao_uso": m["nao_uso"],
                      "dist": dict((str(i), m["notas"].count(i)) for i in range(1, 6))}) for k, m in mods.items())
  perf = {}
  for r in R:
   ps = r["d"].get("perfis") or ["solicitante"]
   top = "master" if "master" in ps else ("comprador" if "comprador" in ps else ("gestor" if "gestor" in ps else "solicitante"))
   perf.setdefault(top, []).append(r["d"].get("geral"))
  nunca = sum(1 for q, fs in flags.items() if fs and sorted(fs)[-1][1] == "nunca")
  adiadas = sum(1 for q, fs in flags.items() for f in fs if f[1] == "adiar" and f[0][:10] >= ini)
  respostas = [{"quando": r["quando"], "nome": r["nome"], "email": r["email"], "ciclo": r["ciclo"], "perfis": r["d"].get("perfis") or [],
                "geral": r["d"].get("geral"), "navegacao": r["d"].get("navegacao"), "velocidade": r["d"].get("velocidade"), "nps": r["d"].get("nps"),
                "modulos": r["d"].get("modulos") or {}, "comentario": str(r["d"].get("comentario") or "")[:1000]} for r in R[:500]]
  return {"ok": "S", "prefixo": HOST["p"], "dias": dias, "inicio": ini if dias > 0 else "", "fim": time.strftime("%Y-%m-%d"),
          "respondentes": len(set(r["email"] for r in R)), "respostas_total": len(R),
          "media_geral": media([r["d"].get("geral") for r in R]), "media_navegacao": media([r["d"].get("navegacao") for r in R]),
          "media_velocidade": media([r["d"].get("velocidade") for r in R]),
          "nps": (round(100.0 * (pro - det) / len(nps)) if nps else None), "nps_respostas": len(nps), "promotores": pro, "detratores": det, "neutros": len(nps) - pro - det,
          "dist_geral": dist("geral", 1, 5), "dist_navegacao": dist("navegacao", 1, 5), "dist_nps": dist("nps", 0, 10),
          "modulos": modulos, "por_perfil": dict((k, {"n": len(v), "media": media(v)}) for k, v in perf.items()),
          "nao_mostrar_novamente": nunca, "adiamentos": adiadas, "ciclos": sorted(set(r["ciclo"] for r in R)), "respostas": respostas,
          "gerado_em": time.strftime("%Y-%m-%d %H:%M:%S")}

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

 try:
  p = "__PREFIXO__"
  HOST["p"] = p; HOST["h"] = "https://%s.desk.ms" % p
  if b.get("sup"):
   TK = token()
   return sup_usuario()
  acao, par = autenticar()
  TK = token()
  if acao == "info":
   return a_info()
  if acao == "grafo":
   return a_grafo()
  if acao == "saude_maestro":
   return a_saude_maestro(par)
  if acao == "uso":
   return a_uso(par)
  if acao == "riscos":
   return a_riscos()
  if acao == "satisfacao":
   return a_satisfacao(par)
  if acao == "diagnostico":
   return a_diagnostico(par)
  if acao == "codigo_bloco":
   return a_codigo_bloco(par)
  return {"ok": "N", "erro": "acao desconhecida"}
 except Falha as e:
  return {"ok": "N", "erro": str(e)}
 except Exception as e:
  return {"ok": "N", "erro": "erro interno: " + str(e)[:200]}
resultado = logica(memoria)
