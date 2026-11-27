#python,resultado!
def logica(memoria):
 # =====================================================================
 # Nexo - Migrador de Ambiente (backend do Embed de Painel)
 # Copia a ESTRUTURA do Nexo (Tables sem registros, Maestros, Crons e
 # Embeds) de um ambiente Desk Manager (origem) para outro (destino).
 # Regras de seguranca aplicadas no codigo:
 #  - Origem: SOMENTE leitura (lista branca de endpoints POST de consulta).
 #  - Destino: nunca exclui nada; so cria/atualiza o que o proprio migrador criou.
 #  - Origem e destino precisam ser ambientes diferentes (verificado pelo token).
 #  - Nenhuma credencial e gravada; o navegador guarda o token so na sessao.
 # =====================================================================
 import requests, json, re, base64, urllib.parse, time, hmac, hashlib
 b = memoria.get("BEGIN_init", {}) or {}
 SELF_CHAVE = "__SELF_CHAVE__"
 SELF_NOMES = {"Nexo Manager", "Migrador de Ambiente", "Nexo - Migrador de Ambiente"}
 SELF_NOME = "Nexo Manager"
 NAO_MIGRAR_MAESTROS = {"Nexo - Agente de Gestao", "Nexo - Agente de Correcao", "Nexo Manager - Suporte"}  # o agente e instalado pelo Manager, com segredo proprio
 NAO_MIGRAR_TABLE = "Nexo_Manager_"  # cadastro do Manager fica so na origem
 PREFIXO_ATUAL = "__PREFIXO_ORIGEM__"
 SEGREDO = "__SEGREDO__"
 PERMITIDOS = set(x.strip() for x in "__OPERADORES__".split(",") if x.strip())
 LEITURA_OK = {"/Maestro/lista", "/Maestro", "/TablesCMaestro/lista", "/TablesCMaestro", "/EmbedMaestro/lista",
               "/EmbedMaestro", "/CronMaestro/lista", "/CronMaestro", "/PerfilOperador/lista", "/Maestro/listapastas"}
 # Escopo da migracao = SO o Nexo Compras (R36): Maestros da pasta PASTA_NEXO, Tables "Nexo_*", embeds desses
 # Maestros, o cron de autenticacao do Nexo e os crons que chamam Maestros do Nexo.
 PASTA_NEXO = "Nexo Compras"
 PREFIXO_TABLE_NEXO = "Nexo_"
 CRONS_AUTH_NEXO = {"CRON_comprai_auth"}
 T0 = time.time()

 class Falha(Exception):
  pass

 # ------------------------------------------------------------ sessao
 def pref_ok(p):
  p = str(p or "").strip().lower()
  if not re.match(r"^[a-z0-9][a-z0-9\-]{1,60}$", p):
   raise Falha("Prefixo de ambiente invalido.")
  return p

 def token_atual():
  """Token do ambiente ATUAL (origem), vindo do cron de autenticacao do proprio ambiente. Nunca vai para o navegador."""
  a = memoria.get("PARSE_Authorization") or {}
  t = a.get("Authorization") if isinstance(a, dict) else ""
  if not t:
   c = memoria.get("CRON_comprai_auth") or {}
   if isinstance(c, str):
    try:
     c = json.loads(c)
    except Exception:
     c = {}
   t = c.get("access_token") if isinstance(c, dict) else ""
  t = str(t or "").strip()
  if not t:
   diag = "; ".join("%s=%s(%d)" % (k, type(v).__name__, len(json.dumps(v, default=str))) for k, v in memoria.items() if k != "BEGIN_init")
   raise Falha("Token do ambiente atual indisponivel: confira se o cron de autenticacao (CRON_comprai_auth) esta ativo. [memoria: %s]" % diag[:300])
  return t

 def sessao(nome):
  if nome == "origem":
   return {"prefixo": pref_ok(PREFIXO_ATUAL), "token": token_atual(), "lado": "origem"}
  s = b.get(nome) or {}
  if not isinstance(s, dict) or not s.get("token") or not s.get("prefixo"):
   raise Falha("Conecte o ambiente de %s primeiro." % nome)
  return {"prefixo": pref_ok(s.get("prefixo")), "token": str(s.get("token")), "lado": nome}

 def checar_ticket():
  """Ticket assinado entregue pelo Painel ao abrir o embed (so para operadores autorizados), valido por 12 h."""
  t = str(b.get("ticket") or "")
  partes = t.split("|")
  if len(partes) != 3 or not SEGREDO or SEGREDO.startswith("__"):
   raise Falha("Acesso negado: abra o Migrador pelo menu do Painel.")
  op, exp, sig = partes
  esp = hmac.new(SEGREDO.encode(), ("%s|%s" % (op, exp)).encode(), hashlib.sha256).hexdigest()
  if not hmac.compare_digest(esp, sig):
   raise Falha("Acesso negado: ticket invalido. Abra o Migrador de novo pelo menu do Painel.")
  if not exp.isdigit() or int(exp) < time.time():
   raise Falha("Sessao do Migrador expirada. Feche e abra de novo pelo menu do Painel.")
  if op not in PERMITIDOS:
   raise Falha("Seu operador nao tem permissao para usar o Migrador.")

 def par():
  o = sessao("origem"); d = sessao("destino")
  if o["prefixo"] == d["prefixo"] or o["token"] == d["token"]:
   raise Falha("Origem e destino sao o mesmo ambiente. Operacao bloqueada.")
  r = js(http(d, "POST", "/Maestro/lista", dados({"Pesquisa": "", "Ativo": "1", "Ordem": []}, App="Panel", Mobile="false"), tent=3))
  ms = r.get("root") or []
  if ms:
   tm = (js(http(d, "POST", "/Maestro", dados({"Chave": str(ms[0].get("Chave"))}, Origem="Construtor", App="Ticket"), tent=3)).get("TMaestro") or {})
   real = tok_de(tm.get("Token")).split(".")[0]
   if real and real == o["prefixo"]:
    raise Falha("O token do destino pertence ao ambiente de origem '%s'. Operacao bloqueada." % real)
   tok = d.get("token") or ""
   real_tok = ""
   if "#" in tok:
    try:
     real_tok = base64.b64decode(tok.split("#")[0] + "==").decode("utf-8").strip().lower()
    except Exception:
     pass
   if real and real != d["prefixo"] and real_tok != d["prefixo"]:
    raise Falha("O token do destino pertence ao ambiente '%s'. Operacao bloqueada." % real)
  return o, d

 def http(s, metodo, caminho, form, tent=1, timeout=90):
  if s["lado"] == "origem" and (metodo != "POST" or caminho not in LEITURA_OK):
   raise Falha("Bloqueado: o migrador nunca grava na origem (%s %s)." % (metodo, caminho))
  url = "https://%s.desk.ms%s" % (s["prefixo"], caminho)
  hd = {"Authorization": s["token"], "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8", "X-Requested-With": "XMLHttpRequest"}
  corpo = form if isinstance(form, str) else urllib.parse.urlencode(form)
  ult = ""
  for i in range(tent):
   try:
    r = requests.request(metodo, url, data=corpo.encode("utf-8"), headers=hd, timeout=timeout)
    if r.status_code == 200:
     return r.text
    ult = "HTTP %d" % r.status_code
   except Exception as e:
    ult = str(e)[:120]
   if time.time() - T0 > 230:
    break
   time.sleep(min(1.5 + i, 6))
  raise Falha("%s %s falhou: %s" % (metodo, caminho, ult))

 def js(txt):
  try:
   return json.loads(txt)
  except Exception:
   raise Falha("Resposta inesperada da plataforma: " + str(txt)[:160])

 def dados(d, **extra):
  f = {"Dados": json.dumps(d, ensure_ascii=False)}
  f.update(extra)
  return f

 def lista_toda(s, caminho, campo_nome):
  vistos = {}
  total = 0
  ordens = [[], [{"Coluna": "Chave", "Direcao": "true"}], [{"Coluna": "Chave", "Direcao": "false"}],
            [{"Coluna": campo_nome, "Direcao": "true"}], [{"Coluna": campo_nome, "Direcao": "false"}]]
  for o in ordens:
   r = js(http(s, "POST", caminho + "/lista", dados({"Pesquisa": "", "Ativo": "1", "Ordem": o}, App="Panel", Mobile="false"), tent=3))
   if isinstance(r, dict) and r.get("erro"):
    # R38: erro de login vinha como lista vazia (destino "vazio") e so estourava ao criar a 1a Table
    dica = (" Confira se as chaves sao do ambiente '%s' (prefixo digitado)." % s["prefixo"]) if "login" in str(r.get("erro")).lower() or "token" in str(r.get("erro")).lower() else ""
    raise Falha("O ambiente %s recusou a leitura (%s): %s.%s" % (s["prefixo"], caminho, str(r.get("erro"))[:120], dica))
   for x in r.get("root") or []:
    vistos[str(x.get("Chave"))] = x
   try:
    total = int(r.get("total") or 0)
   except Exception:
    total = len(vistos)
   if len(vistos) >= total:
    break
  if len(vistos) < total:
   for ch in "aeiou0123456789bcdfglmnprstvxz_-":
    r = js(http(s, "POST", caminho + "/lista", dados({"Pesquisa": ch, "Ativo": "1", "Ordem": []}, App="Panel", Mobile="false"), tent=2))
    for x in r.get("root") or []:
     vistos[str(x.get("Chave"))] = x
    if len(vistos) >= total:
     break
  return list(vistos.values()), total

 def pull_maestro(s, chave):
  r = js(http(s, "POST", "/Maestro", dados({"Chave": str(chave)}, Origem="Construtor", App="Ticket"), tent=4))
  tm = r.get("TMaestro") or {}
  if not tm:
   raise Falha("Maestro %s nao encontrado." % chave)
  try:
   fluxo = json.loads(tm.get("Fluxo") or "{}")
  except Exception:
   fluxo = {}
  return tm, fluxo

 def um(s, caminho, chave):
  return js(http(s, "POST", caminho, {"Chave": str(chave), "OrigemID": "", "App": "Panel"}, tent=3))

 def tok_de(url):
  try:
   return (urllib.parse.parse_qs(urllib.parse.urlparse(str(url)).query).get("token") or [""])[0]
  except Exception:
   return ""

 def identidade(s):
  """Prefixo real do ambiente do token (lido do token da API ou de webhook de um Maestro)."""
  tok = s.get("token") or ""
  real_tok = ""
  if "#" in tok:
   try:
    real_tok = base64.b64decode(tok.split("#")[0] + "==").decode("utf-8").strip().lower()
   except Exception:
    pass
  ms, total = lista_toda(s, "/Maestro", "Nome")
  real = ""
  for m in ms[:3]:
   try:
    tm, _f = pull_maestro(s, m.get("Chave"))
    t = tok_de(tm.get("Token"))
    if t:
     real = t.split(".")[0]
     break
   except Exception:
    pass
  if real_tok and real_tok == s.get("prefixo"):
   real = real_tok
  return real, ms, total

 # ------------------------------------------------------------ LZSS (mesmo formato do decode_template do NEXO)
 def lz_dec(enc):
  data = base64.b64decode(enc); out = bytearray(); i = 0
  while i < len(data):
   flags = data[i]; i += 1
   for bit in range(8):
    if i >= len(data):
     break
    if flags & (1 << bit):
     a, c = data[i], data[i + 1]; i += 2
     dist = ((a << 4) | (c >> 4)) + 1; ln = (c & 15) + 3
     for _ in range(ln):
      out.append(out[-dist])
    else:
     out.append(data[i]); i += 1
  return out.decode("utf-8")

 def lz_enc(texto):
  raw = texto.encode("utf-8"); n = len(raw); out = bytearray(); i = 0; head = {}
  while i < n:
   fp = len(out); out.append(0); flags = 0
   for bit in range(8):
    if i >= n:
     break
    bl = 0; bd = 0
    if i + 3 <= n:
     for p in reversed(head.get(raw[i:i + 3], [])):
      d = i - p
      if d > 4096:
       break
      l = 3
      while l < 18 and i + l < n and raw[p + l] == raw[i + l]:
       l += 1
      if l > bl:
       bl, bd = l, d
       if l == 18:
        break
    if bl >= 3:
     dd = bd - 1
     out.append((dd >> 4) & 0xFF); out.append(((dd & 15) << 4) | (bl - 3)); flags |= (1 << bit); adv = bl
    else:
     out.append(raw[i]); adv = 1
    for j in range(i, min(i + adv, n - 2)):
     lst = head.setdefault(raw[j:j + 3], [])
     lst.append(j)
     if len(lst) > 48:
      del lst[0]
    i += adv
   out[fp] = flags
  return base64.b64encode(bytes(out)).decode("ascii")

 # ------------------------------------------------------------ transformacao de referencias
 def montar_ctx(mapa, po, pd):
  """mapa = {tables:{origem:destino}, maestros:{chave_origem:{origem:{token,token_get,token_email,token_email_furl}, destino:{...}}}}"""
  pares = []
  for k, m in (mapa.get("maestros") or {}).items():
   so = m.get("origem") or {}; sd = m.get("destino") or {}
   for campo in ("token", "token_email", "token_email_furl"):
    a = str(so.get(campo) or ""); z = str(sd.get(campo) or "")
    if a and z:
     pares.append((a, z))
   a = tok_de(so.get("token")); z = tok_de(sd.get("token"))
   if a and z:
    pares.append((a, z))
   te_a = str(so.get("token_email") or "").split("@")[0]; te_z = str(sd.get("token_email") or "").split("@")[0]
   if te_a and te_z:
    pares.append((te_a, te_z))
  pares.sort(key=lambda x: -len(x[0]))
  tabs = dict((str(int(k)), str(int(v))) for k, v in (mapa.get("tables") or {}).items() if str(k).isdigit() and str(v).isdigit())
  ident = all(k == v for k, v in tabs.items())
  return {"pares": pares, "tabs": tabs, "ident": ident, "po": po, "pd": pd}

 def split_args(s):
  out = []; cur = ""; dep = 0; q = ""
  for ch in s:
   if q:
    cur += ch
    if ch == q:
     q = ""
    continue
   if ch in "\"'":
    q = ch; cur += ch; continue
   if ch in "([{":
    dep += 1
   elif ch in ")]}":
    if dep == 0:
     out.append(cur); return out, True
    dep -= 1
   if ch == "," and dep == 0:
    out.append(cur); cur = ""; continue
   cur += ch
  return out, False

 def remap_tid_calls(t, tabs, est):
  defs = {}
  for m in re.finditer(r"def\s+(\w+)\s*\(([^)]*)\)", t):
   ps = [p.strip().split("=")[0].strip() for p in m.group(2).split(",")]
   for i, p in enumerate(ps):
    if p.lower() == "tid":
     defs[m.group(1)] = i
  if not defs:
   return t
  saida = []; pos = 0
  rx = re.compile(r"\b(" + "|".join(re.escape(x) for x in defs) + r")\(")
  for m in rx.finditer(t):
   if t[max(0, m.start() - 4):m.start()].strip().endswith("def"):
    continue
   ini = m.end(); args, fechou = split_args(t[ini:ini + 400])
   idx = defs[m.group(1)]
   if not fechou or idx >= len(args):
    continue
   a = args[idx]
   if a.strip().isdigit() and a.strip() in tabs and tabs[a.strip()] != a.strip():
    off = ini + sum(len(x) + 1 for x in args[:idx])
    saida.append(t[pos:off]); saida.append(a.replace(a.strip(), tabs[a.strip()])); pos = off + len(a)
    est["tables"] += 1
  saida.append(t[pos:])
  return "".join(saida)

 def tr_texto(t, ctx, est):
  if not isinstance(t, str) or not t:
   return t
  for a, z in ctx["pares"]:
   if a in t:
    est["webhooks"] += t.count(a); t = t.replace(a, z)
  po, pd = ctx["po"], ctx["pd"]
  for a, z in (("https://%s.desk.ms" % po, "https://%s.desk.ms" % pd), ("//%s.desk.ms" % po, "//%s.desk.ms" % pd)):
   if a in t:
    est["prefixo"] += t.count(a); t = t.replace(a, z)
  if not ctx["ident"]:
   tabs = ctx["tabs"]
   def f1(m):
    n = str(int(m.group(1)))
    if n in tabs and tabs[n] != n:
     est["tables"] += 1
     return "TablesMaestro" + tabs[n]
    return m.group(0)
   t = re.sub(r"TablesMaestro(\d+)(?!\d)", f1, t)
   def f2(m):
    n = m.group(2)
    if n in tabs and tabs[n] != n:
     est["tables"] += 1
     return m.group(1) + tabs[n]
    return m.group(0)
   t = re.sub(r"(\b[A-Z_]*TID[A-Z_0-9]*\s*=\s*)(\d+)\b", f2, t)
   t = remap_tid_calls(t, tabs, est)
  return t

 def tr_obj(o, ctx, est):
  if isinstance(o, str):
   return tr_texto(o, ctx, est)
  if isinstance(o, list):
   return [tr_obj(x, ctx, est) for x in o]
  if isinstance(o, dict):
   return dict((k, tr_obj(v, ctx, est)) for k, v in o.items())
  return o

 def residuos(fluxo, po, src_tokens):
  t = json.dumps(fluxo, ensure_ascii=False)
  for c in fluxo.get("constants") or []:
   k = str(c.get("key", "")); v = str(c.get("value", ""))
   try:
    if k.endswith("_LZSS"):
     t += lz_dec(v)
    elif k.endswith("_B64"):
     t += base64.b64decode(v).decode("utf-8", "replace")
   except Exception:
    pass
  achados = []
  for tk in src_tokens:
   if tk and tk in t:
    achados.append("webhook da origem ainda presente (" + tk.split(".")[0] + "." + tk.split(".")[1] + ".***)")
  if ("%s.desk.ms" % po) in t:
   achados.append("host %s.desk.ms ainda presente" % po)
  for m in set(re.findall(r"\b" + re.escape(po) + r"\.(\d{3,6})\.[A-Za-z0-9]{12,}", t)):
   achados.append("token de webhook da origem (Maestro %s)" % m)
  return sorted(set(achados))

 CONST_REVISAR = re.compile(r"(?i)(SOLICITACAO|URGENCIA|IMPACTO|AUTOCAT|CLIENTE|INDICE_CHAVES|MASTERS|EMAIL|SMTP)")
 CONST_SEGREDO = re.compile(r"(?i)SECRET")

 def transformar_fluxo(fluxo, ctx, segredos, overrides, prefixo_const):
  est = {"webhooks": 0, "tables": 0, "prefixo": 0, "constantes": 0, "lzss": 0, "b64": 0}
  novo = dict(fluxo)
  novo["config"] = tr_obj(fluxo.get("config") or [], ctx, est)
  consts = []
  for c in fluxo.get("constants") or []:
   c2 = dict(c); k = str(c.get("key", "")); v = c.get("value", "")
   if k in overrides and str(overrides[k]) != "":
    c2["value"] = str(overrides[k]); est["constantes"] += 1
   elif CONST_SEGREDO.search(k) and k in segredos:
    c2["value"] = segredos[k]; est["constantes"] += 1
   elif str(v).strip().lower() == ctx["po"] and prefixo_const:
    c2["value"] = ctx["pd"]; est["prefixo"] += 1
   elif k.endswith("_LZSS") and v:
    dec = lz_dec(v); dec2 = tr_texto(dec, ctx, est)
    if dec2 != dec:
     enc = lz_enc(dec2)
     if lz_dec(enc) != dec2:
      raise Falha("Falha ao recomprimir a constante %s." % k)
     c2["value"] = enc; est["lzss"] += 1
   elif k.endswith("_B64") and v:
    try:
     dec = base64.b64decode(v).decode("utf-8")
    except Exception:
     dec = None
    if dec is not None:
     dec2 = tr_texto(dec, ctx, est)
     if dec2 != dec:
      c2["value"] = base64.b64encode(dec2.encode("utf-8")).decode("ascii"); est["b64"] += 1
   else:
    c2["value"] = tr_texto(v, ctx, est) if isinstance(v, str) else v
   consts.append(c2)
  novo["constants"] = consts
  return novo, est

 def limpar_excluidos(novo, o, mapa, est):
  """Webhooks da origem que apontam para Maestros que NUNCA migram (agente, Manager, Suporte) viram '' no destino.
  Ex.: o botao Suporte da casca (SUP.url) chama o Agente de Gestao do ambiente; sem URL o botao fica oculto ate o
  agente ser instalado no destino. Outros webhooks nao mapeados continuam aparecendo como residuo."""
  mapeados = set(str(k) for k in (mapa.get("maestros") or {}).keys())
  rx = re.compile(r"https://[^\s'\"\\<>]*?\?token=" + re.escape(o["prefixo"]) + r"\.(\d{3,6})\.[A-Za-z0-9]{8,}(?:&get=true)?", re.I)
  nomes = {}
  def excluido(ch):
   if ch in mapeados:
    return False
   if ch not in nomes:
    try:
     nomes[ch] = str((pull_maestro(o, ch)[0] or {}).get("Nome") or "")
    except Exception:
     nomes[ch] = ""
   return ch == SELF_CHAVE or nomes[ch] in NAO_MIGRAR_MAESTROS or nomes[ch] in SELF_NOMES
  def sub(m):
   if excluido(m.group(1)):
    est["agente_removido"] = est.get("agente_removido", 0) + 1
    return ""
   return m.group(0)
  novo["config"] = json.loads(rx.sub(sub, json.dumps(novo.get("config") or [], ensure_ascii=False)))
  for c in novo.get("constants") or []:
   k = str(c.get("key", ""))
   if isinstance(c.get("value"), str) and not k.endswith("_LZSS") and not k.endswith("_B64"):
    c["value"] = rx.sub(sub, c["value"])
  return novo

 def info_constantes(fluxo):
  out = []
  for c in fluxo.get("constants") or []:
   k = str(c.get("key", "")); v = str(c.get("value", ""))
   tipo = "segredo" if CONST_SEGREDO.search(k) else ("comprimida" if k.endswith("_LZSS") else ("base64" if k.endswith("_B64") else ("revisar" if CONST_REVISAR.search(k) else "normal")))
   vis = "" if tipo in ("segredo",) else (v[:120] if tipo not in ("comprimida", "base64") else "(%d caracteres codificados)" % len(v))
   out.append({"key": k, "tipo": tipo, "valor": vis})
  return out

 def refs_fluxo(fluxo, mapa_tokens_origem):
  t = json.dumps(fluxo, ensure_ascii=False)
  for c in fluxo.get("constants") or []:
   k = str(c.get("key", "")); v = str(c.get("value", ""))
   try:
    if k.endswith("_LZSS"):
     t += lz_dec(v)
    elif k.endswith("_B64"):
     t += base64.b64decode(v).decode("utf-8", "replace")
   except Exception:
    pass
  tabs = set(int(x) for x in re.findall(r"TablesMaestro(\d+)(?!\d)", t))
  tabs |= set(int(x) for x in re.findall(r"\b[A-Z_]*TID[A-Z_0-9]*\s*=\s*(\d+)\b", t))
  for m in re.finditer(r"def\s+(\w+)\s*\(([^)]*\btid\b[^)]*)\)", t):
   ps = [p.strip().split("=")[0].strip() for p in m.group(2).split(",")]
   if "tid" not in ps:
    continue
   idx = ps.index("tid")
   for c in re.finditer(r"\b" + re.escape(m.group(1)) + r"\(", t):
    args, ok = split_args(t[c.end():c.end() + 400])
    if ok and idx < len(args) and args[idx].strip().isdigit():
     tabs.add(int(args[idx].strip()))
  maes = sorted(set(k for k, tk in mapa_tokens_origem.items() if tk and tk in t))
  crons = sorted(set(re.findall(r"CRON_[A-Za-z0-9_]+", t)))
  return sorted(tabs), maes, crons

 # ------------------------------------------------------------ acoes
 def a_origem():
  s = sessao("origem")
  try:
   real, ms, total_m = identidade(s)
  except Falha as e:
   raise Falha("Nao consegui ler o ambiente atual com o token do cron de autenticacao: " + str(e)[:120])
  if real and real != s["prefixo"]:
   raise Falha("O token do ambiente atual pertence a '%s', nao a '%s'." % (real, s["prefixo"]))
  tbs, total_t = lista_toda(s, "/TablesCMaestro", "Titulo")
  return {"ok": "S", "prefixo": s["prefixo"], "prefixo_confirmado": real or "", "maestros": total_m, "tables": total_t}

 def a_conectar():
  lado = str(b.get("lado") or "")
  if lado != "destino":
   raise Falha("A origem e sempre o ambiente atual; so o destino e conectado por chaves.")
  pre = pref_ok(b.get("prefixo"))
  if pre == pref_ok(PREFIXO_ATUAL):
   raise Falha("O destino precisa ser OUTRO ambiente (este e o ambiente atual, de origem).")
  op = str(b.get("chave_operador") or "").strip(); amb = str(b.get("chave_ambiente") or "").strip()
  if not op or not amb:
   raise Falha("Informe a chave de API do Operador e a chave de API do Ambiente do destino.")
  r = requests.post("https://api.desk.ms/Login/autenticar", headers={"Authorization": op, "Content-Type": "application/json"}, json={"PublicKey": amb}, timeout=40)
  tok = ""
  try:
   j = r.json()
   if isinstance(j, str):
    tok = j
   elif isinstance(j, dict):
    if j.get("erro"):
     raise Falha("Login recusado: " + str(j.get("erro"))[:120])
    tok = j.get("access_token") or j.get("token") or j.get("Token") or ""
  except Falha:
   raise
  except Exception:
   tok = r.text.strip().strip('"')
  tok = str(tok or "").strip()
  # a Desk responde 200 com uma FRASE quando falta/erra chave ("Esta faltando a chave do Ambiente"): isso nao e token
  if r.status_code != 200 or not re.match(r"^[A-Za-z0-9._\-+/=#:]{16,}$", tok):
   raise Falha("Login recusado pela Desk Manager%s. Confira as duas chaves do destino." % ((": " + tok[:80]) if tok and " " in tok else ""))
  s = {"prefixo": pre, "token": tok, "lado": lado}
  try:
   real, ms, total_m = identidade(s)
  except Falha:
   raise Falha("Login ok, mas nao consegui ler %s.desk.ms com essas chaves. Confira se o prefixo e do mesmo ambiente das chaves." % pre)
  if real and real != pre:
   raise Falha("As chaves informadas sao do ambiente '%s', nao de '%s'." % (real, pre))
  tbs, total_t = lista_toda(s, "/TablesCMaestro", "Titulo")
  out = {"ok": "S", "token": tok, "prefixo": pre, "prefixo_confirmado": real or "", "maestros": total_m, "tables": total_t}
  if lado == "destino":
   o = sessao("origem")
   if o["prefixo"] == pre or o["token"] == tok:
    raise Falha("Destino igual a origem. Escolha outro ambiente.")
   out["existentes"] = {"maestros": [{"chave": str(m.get("Chave")), "nome": m.get("Nome")} for m in ms],
                        "tables": [{"chave": str(t.get("Chave")), "titulo": t.get("Titulo")} for t in tbs]}
   em, _ = lista_toda(s, "/EmbedMaestro", "Titulo"); cr, _ = lista_toda(s, "/CronMaestro", "Nome")
   out["existentes"]["embeds"] = [{"chave": str(x.get("Chave")), "titulo": x.get("Titulo")} for x in em]
   out["existentes"]["crons"] = [{"chave": str(x.get("Chave")), "nome": x.get("Nome")} for x in cr]
  return out

 def maestros_da_pasta(o):
  """Maestros da pasta PASTA_NEXO. A /Maestro/lista devolve no maximo 15 por chamada: junta ordenacoes e confere com o total."""
  r = js(http(o, "POST", "/Maestro/listapastas", dados({"Arvore": "true"}, App="Panel"), tent=3))
  if isinstance(r, dict) and r.get("erro"):
   raise Falha("Nao consegui ler as pastas de Maestros: " + str(r.get("erro"))[:120])
  ps = [p for p in (r.get("root") or []) if str(p.get("Nome") or "").strip().lower() == PASTA_NEXO.lower() and not p.get("PastaPai")]
  if not ps:
   raise Falha('Crie a pasta "%s" na tela de Maestros e coloque nela os Maestros do Nexo. So essa pasta e migrada.' % PASTA_NEXO)
  cod = int(ps[0].get("Chave"))
  vistos, total = {}, 0
  for o2 in ([], [{"Coluna": "Chave", "Direcao": "true"}], [{"Coluna": "Chave", "Direcao": "false"}],
             [{"Coluna": "Nome", "Direcao": "true"}], [{"Coluna": "Nome", "Direcao": "false"}]):
   r = js(http(o, "POST", "/Maestro/lista", dados({"Pesquisa": "", "Ativo": "1", "Ordem": o2, "CodDir": cod}, App="Panel", Mobile="false"), tent=3))
   total = max(total, int(r.get("total") or 0))
   for x in r.get("root") or []:
    if str(x.get("CodDir")) == str(cod):
     vistos[str(x.get("Chave"))] = x
  if len(vistos) < total:
   raise Falha("A pasta %s tem %d Maestros e so consegui listar %d. Divida em subpastas ou fale com o suporte." % (PASTA_NEXO, total, len(vistos)))
  return list(vistos.values())

 def a_inventario():
  o = sessao("origem")
  ms = maestros_da_pasta(o)
  tbs, _ = lista_toda(o, "/TablesCMaestro", "Titulo")
  em, _ = lista_toda(o, "/EmbedMaestro", "Titulo")
  cr, _ = lista_toda(o, "/CronMaestro", "Nome")
  maes = [{"chave": str(m.get("Chave")), "nome": m.get("Nome"), "descricao": m.get("Descricao") or ""} for m in ms
          if str(m.get("Chave")) != SELF_CHAVE and m.get("Nome") not in SELF_NOMES and m.get("Nome") not in NAO_MIGRAR_MAESTROS]
  maes.sort(key=lambda x: int(x["chave"]))
  nexo = set(m["chave"] for m in maes)
  tabs = [{"chave": str(t.get("Chave")), "numero": int(str(t.get("Chave"))), "titulo": t.get("Titulo")} for t in tbs
          if str(t.get("Titulo") or "").startswith(PREFIXO_TABLE_NEXO) and not str(t.get("Titulo") or "").startswith(NAO_MIGRAR_TABLE)]
  tabs.sort(key=lambda x: x["numero"])
  embs = []
  for e in em:
   d = (um(o, "/EmbedMaestro", e.get("Chave")).get("TEmbedMaestro") or {})
   cods = re.findall(r'"(\d+)"\s*:', str(d.get("CodMaestro") or ""))
   embs.append({"chave": str(e.get("Chave")), "titulo": d.get("Titulo") or e.get("Titulo"), "maestro": cods[0] if cods else "",
                "menu": d.get("NomeMenuOper") or d.get("NomeMenuPortal") or d.get("NomeAbaOper") or ""})
  embs = [e for e in embs if e["maestro"] != SELF_CHAVE and e["maestro"] in nexo]
  crons = []
  for c in cr:
   d = um(o, "/CronMaestro", c.get("Chave"))
   t = d.get("TCronMaestro") or {}
   try:
    req = json.loads(t.get("Request") or "{}")
   except Exception:
    req = {}
   url = str(req.get("url") or "")
   tipo_req = "autenticacao" if "/Login/autenticar" in url else ("webhook" if "token=" in url else "http")
   crons.append({"chave": str(c.get("Chave")), "nome": t.get("Nome") or c.get("Nome"), "tipo": str(t.get("Tipo")), "requisicao": tipo_req,
                 "maestro_alvo": (tok_de(url).split(".") + ["", ""])[1] if tipo_req == "webhook" else "",
                 "timer": (d.get("TCron") or {}).get("Timer"), "ativo": (d.get("TCron") or {}).get("Ativar")})
  crons = [c for c in crons if (c["requisicao"] == "autenticacao" and c["nome"] in CRONS_AUTH_NEXO) or
           (c["requisicao"] == "webhook" and c["maestro_alvo"] in nexo)]
  return {"ok": "S", "maestros": maes, "tables": tabs, "embeds": embs, "crons": crons, "escopo": "Pasta %s" % PASTA_NEXO}

 def a_analisar():
  o = sessao("origem")
  chave = str(b.get("chave") or "")
  tm, fl = pull_maestro(o, chave)
  tokens = b.get("tokens_origem") or {}
  tabs, maes, crons = refs_fluxo(fl, tokens)
  return {"ok": "S", "chave": chave, "nome": tm.get("Nome"),
          "tokens": {"token": tm.get("Token") or "", "token_get": tm.get("TokenGet") or "", "token_email": tm.get("TokenEmail") or "", "token_email_furl": tm.get("TokenEmailFUrl") or ""},
          "tables": tabs, "maestros_ref": [m for m in maes if m != chave], "crons": crons, "blocos": len(fl.get("config") or []),
          "constantes": info_constantes(fl), "tamanho": len(tm.get("Fluxo") or "")}

 def a_simular():
  o = sessao("origem")
  chave = str(b.get("chave") or "")
  tm, fl = pull_maestro(o, chave)
  pd = pref_ok(b.get("prefixo_destino") or "destino-simulado")
  mapa = b.get("mapa") or {}
  ctx = montar_ctx(mapa, o["prefixo"], pd)
  novo, est = transformar_fluxo(fl, ctx, b.get("segredos") or {}, b.get("overrides") or {}, True)
  novo = limpar_excluidos(novo, o, mapa, est)
  src_tokens = [tok_de((m.get("origem") or {}).get("token")) for m in (mapa.get("maestros") or {}).values()]
  res = residuos(novo, o["prefixo"], src_tokens)
  if not ctx["ident"]:
   apos = refs_fluxo(novo, {})[0]
   validos = set(int(v) for v in ctx["tabs"].values())
   fora = [n for n in apos if n not in validos]
   if fora:
    res.append("referencias a tables nao remapeadas: %s" % fora)
  return {"ok": "S", "chave": chave, "estatisticas": est, "residuos": res, "tables_apos": refs_fluxo(novo, {})[0],
          "tamanho_original": len(json.dumps(fl, ensure_ascii=False)), "tamanho_novo": len(json.dumps(novo, ensure_ascii=False))}

 def achar(d, caminho, campo, nome, excluir):
  """Procura no destino um objeto com esse nome que NAO estava la antes (excluir = chaves pre-existentes)."""
  r = js(http(d, "POST", caminho + "/lista", dados({"Pesquisa": nome, "Ativo": "1", "Ordem": [{"Coluna": "Chave", "Direcao": "false"}]}, App="Panel", Mobile="false"), tent=3))
  ex = set(str(x) for x in (excluir or []))
  ach = [str(x.get("Chave")) for x in r.get("root") or [] if str(x.get(campo) or "") == str(nome) and str(x.get("Chave")) not in ex]
  return max(ach, key=lambda c: int(c) if c.isdigit() else 0) if ach else ""

 def criar_seguro(d, caminho, campo, nome, excluir, put):
  """Cria SEM duplicar: se a resposta falhar, confere no destino se o objeto foi criado antes de tentar de novo."""
  ult = ""
  for i in range(3):
   try:
    return put(), ""
   except Falha as e:
    ult = str(e)
   time.sleep(2)
   ach = achar(d, caminho, campo, nome, excluir)
   if ach:
    return "", ach
   if time.time() - T0 > 200:
    break
  raise Falha(ult)

 def perfis_destino(d):
  r = js(http(d, "POST", "/PerfilOperador/lista", dados({"Pesquisa": "", "Ativo": "1", "Ordem": [], "Ajax": "true"}, Menu="Maestro", Modal="Maestro", App="Panel"), tent=3))
  return dict((str(x.get("text") or "").strip().lower(), str(x.get("id"))) for x in r.get("root") or [])

 def num_campo(nome):
  m = re.match(r"^Campo(\d+)$", str(nome or ""))
  return int(m.group(1)) if m else 999

 def a_criar_table():
  o, d = par()
  chave = str(b.get("chave") or "")
  reservada = str(b.get("reservada") or "N") == "S"
  existente = str(b.get("chave_destino_existente") or "")
  if reservada:
   T = {"Titulo": "_reservado_%s" % chave.zfill(6), "Anexo": "N", "AISearch": "0", "AIRetorno": "0", "DispBIs": "0", "Kanban": "", "CamposExtras": ""}
   cols = [{"name": "Campo26", "type": "text", "label": "reservado", "description": "Table reservada pelo migrador para manter a numeracao", "grid": "S", "import": "N", "export": "N", "required": "N"}]
   perms_src = []
  else:
   src = um(o, "/TablesCMaestro", chave)
   T = src.get("TTableCMaestro") or {}
   cols = src.get("TColunas") or []
   perms_src = src.get("TPerms") or []
   if not T:
    raise Falha("Table %s nao encontrada na origem." % chave)
  avisos = []
  ordenadas = sorted(cols, key=lambda c: num_campo(c.get("name")))
  plano = []
  for c in ordenadas:
   n = num_campo(c.get("name")); tp = str(c.get("type") or "text")
   tcria = "number" if n < 26 else ("text" if tp == "number" else tp)
   cc = dict((k, v) for k, v in c.items() if k not in ("name", "type"))
   cc.update({"name": "", "type": tcria, "Ex": "0"})
   plano.append((c, cc, tp, tcria))
  pf = perfis_destino(d)
  perms = []
  for p in perms_src:
   raw = str(p.get("CodPerfil") or "")
   try:
    pj = json.loads(raw); pid, pnome = list(pj[0].items())[0]
   except Exception:
    pid, pnome = raw, ""
   novo = pf.get(str(pnome).strip().lower()) or (pid if pid in pf.values() else "")
   if not novo:
    avisos.append("perfil '%s' nao existe no destino; permissao ignorada" % (pnome or pid)); continue
   q = dict((k, v) for k, v in p.items() if k not in ("CodPerfil",)); q["CodPerfil"] = novo; q["Ex"] = "0"
   perms.append(q)
  if not perms:
   adm = pf.get("administradores") or pf.get("administrador") or "4"
   perms = [{"CodPerfil": adm, "criar": "S", "editar": "S", "excluir": "S", "exportar": "S", "tipoview": "0", "operador": "", "Ex": "0"}]
  if str(T.get("CamposExtras") or "").strip():
   avisos.append("CamposExtras copiado sem ajuste: revise IDs de campos extras no destino")
  anexo_cfg = "N" if str(b.get("sem_anexo") or "") == "S" else (T.get("Anexo") or "N")

  cab = {"Chave": "", "Titulo": T.get("Titulo"), "App": "Panel", "Anexo": anexo_cfg, "AISearch": str(T.get("AISearch") or "0"),
         "AIRetorno": str(T.get("AIRetorno") or "0"), "DispBIs": str(T.get("DispBIs") or "0"), "Kanban": T.get("Kanban") or "", "CamposExtras": T.get("CamposExtras") or ""}
  if existente:
   nova = existente
  else:
   excluir = b.get("excluir") or []
   rec = achar(d, "/TablesCMaestro", "Titulo", cab["Titulo"], excluir) if str(b.get("recuperar") or "") == "S" else ""
   if rec:
    nova = rec; avisos.append("table recuperada de uma tentativa anterior (sem duplicar)")
   else:
    try:

     resp, rec = criar_seguro(d, "/TablesCMaestro", "Titulo", cab["Titulo"], excluir, lambda: http(d, "PUT", "/TablesCMaestro", dados({"TTableCMaestro": cab, "TPerms": perms, "TColunas": [x[1] for x in plano]}, Menu="TablesCMaestro", App="Panel"), tent=1))

    except Falha as e:

     if cab.get("Anexo") == "S" and "limite contratado" in str(e).lower():

      cab["Anexo"] = "N"

      avisos.append("limite de cota de anexo atingido: tabela criada com Anexo='N'")

      resp, rec = criar_seguro(d, "/TablesCMaestro", "Titulo", cab["Titulo"], excluir, lambda: http(d, "PUT", "/TablesCMaestro", dados({"TTableCMaestro": cab, "TPerms": perms, "TColunas": [x[1] for x in plano]}, Menu="TablesCMaestro", App="Panel"), tent=1))

     else:

      raise
    if rec:
     nova = rec; avisos.append("resposta da criacao falhou, mas a table foi encontrada no destino (sem duplicar)")
    else:
     m = re.search(r"(\d+)", resp)
     if not m or "erro" in resp.lower()[:30]:
      raise Falha("Falha ao criar a table %s: %s" % (T.get("Titulo"), resp[:160]))
     nova = m.group(1)
  lida = um(d, "/TablesCMaestro", nova)
  tcols = lida.get("TColunas") or []
  por_label = {}
  for c in tcols:
   por_label.setdefault(str(c.get("label")), []).append(c)
  corr = []; diverg = []
  for (c, cc, tp, tcria) in plano:
   lst = por_label.get(str(c.get("label"))) or []
   alvo = lst.pop(0) if lst else None
   if not alvo:
    diverg.append("coluna '%s' nao apareceu no destino" % c.get("label")); continue
   if str(alvo.get("name")) != str(c.get("name")):
    diverg.append("coluna '%s': origem %s, destino %s" % (c.get("label"), c.get("name"), alvo.get("name")))
   if str(alvo.get("type")) != tp:
    corr.append((alvo, tp))
  if corr and not existente:
   novas = []
   for c in tcols:
    c2 = dict(c); c2["Ex"] = "0"
    for (alvo, tp) in corr:
     if alvo.get("name") == c.get("name"):
      c2["type"] = tp
    novas.append(c2)
   cab2 = dict(cab); cab2["Chave"] = nova
   http(d, "PUT", "/TablesCMaestro", dados({"TTableCMaestro": cab2, "TPerms": perms, "TColunas": novas}, Menu="TablesCMaestro", App="Panel"), tent=3)
   lida = um(d, "/TablesCMaestro", nova)
   tipos = dict((str(c.get("name")), str(c.get("type"))) for c in lida.get("TColunas") or [])
   for (alvo, tp) in corr:
    if tipos.get(str(alvo.get("name"))) != tp:
     diverg.append("tipo da coluna %s ficou %s (esperado %s)" % (alvo.get("name"), tipos.get(str(alvo.get("name"))), tp))
  if reservada and not existente:
   try:
    http(d, "PUT", "/TablesCMaestro", {"Chave": nova, "Ativo": "N", "Json": "{}", "App": "Panel"}, tent=2)
   except Exception:
    avisos.append("nao consegui desativar a table reservada")
  return {"ok": "S", "chave_origem": chave, "chave_destino": nova, "numero_destino": int(nova), "titulo": cab["Titulo"],
          "colunas": len(plano), "divergencias": diverg, "tipos_corrigidos": len(corr), "avisos": avisos, "reservada": "S" if reservada else "N"}

 def tokens_de(tm):
  return {"token": tm.get("Token") or "", "token_get": tm.get("TokenGet") or "", "token_email": tm.get("TokenEmail") or "", "token_email_furl": tm.get("TokenEmailFUrl") or ""}

 def a_criar_maestro():
  o, d = par()
  chave = str(b.get("chave") or "")
  existente = str(b.get("chave_destino_existente") or "")
  tm, fl = pull_maestro(o, chave)
  if not existente:
   excluir = b.get("excluir") or []
   rec = achar(d, "/Maestro", "Nome", tm.get("Nome"), excluir) if str(b.get("recuperar") or "") == "S" else ""
   if rec:
    existente = rec
   else:
    cab = {"Chave": "", "UrlIcone": "", "Fluxo": "", "Modal": "S", "ChaveBackup": "", "Nome": tm.get("Nome"), "Descricao": tm.get("Descricao") or "", "PermPerf": [""]}
    resp, rec = criar_seguro(d, "/Maestro", "Nome", tm.get("Nome"), excluir, lambda: http(d, "PUT", "/Maestro", dados({"TMaestro": cab, "TMaestroConstante": []}, Menu="Maestro", App="Panel"), tent=1))
    if rec:
     existente = rec
    else:
     m = re.search(r"(\d+)\s*$", resp.strip())
     if not m:
      raise Falha("Falha ao criar o Maestro %s: %s" % (tm.get("Nome"), resp[:160]))
     existente = m.group(1)
  tmd, _f = pull_maestro(d, existente)
  return {"ok": "S", "chave_origem": chave, "chave_destino": existente, "nome": tm.get("Nome"), "origem": tokens_de(tm), "destino": tokens_de(tmd),
          "pasta": organizar_destino(d, existente)}

 def organizar_destino(d, chave_d):
  """Coloca o Maestro criado na pasta PASTA_NEXO do destino (cria a pasta se faltar). Nao bloqueia a migracao se falhar."""
  try:
   r = js(http(d, "POST", "/Maestro/listapastas", dados({"Arvore": "true"}, App="Panel"), tent=2))
   ps = [p for p in (r.get("root") or []) if str(p.get("Nome") or "").strip().lower() == PASTA_NEXO.lower() and not p.get("PastaPai")]
   if not ps:
    http(d, "PUT", "/Maestro/pasta", dados({"Nome": PASTA_NEXO, "PastaPai": 0}, App="Panel"), tent=1)
    r = js(http(d, "POST", "/Maestro/listapastas", dados({"Arvore": "true"}, App="Panel"), tent=2))
    ps = [p for p in (r.get("root") or []) if str(p.get("Nome") or "").strip().lower() == PASTA_NEXO.lower() and not p.get("PastaPai")]
   if not ps:
    return "sem pasta (o destino nao criou a pasta)"
   cod = int(ps[0].get("Chave"))
   m = js(http(d, "PUT", "/Maestro/mover", dados({"Chaves": [int(chave_d)], "TipoItem": "M", "Destino": cod}, App="Panel"), tent=2))
   if isinstance(m, dict) and m.get("erro"):
    return "sem pasta (" + str(m.get("erro"))[:80] + ")"
   return PASTA_NEXO
  except Exception as e:
   return "sem pasta (" + str(e)[:80] + ")"

 def put_fluxo(d, chave, fluxo):
  fjson = json.dumps(fluxo, ensure_ascii=False)
  fb64 = base64.b64encode(urllib.parse.quote(fjson, safe="").encode()).decode()
  dd = json.dumps({"TMaestro": {"Chave": str(chave), "Fluxo": fb64, "Panel": "FluxoMConstrutor"}}, ensure_ascii=False)
  corpo = "Dados=" + urllib.parse.quote(dd) + "&Menu=FluxoMConstrutor&App=Ticket"
  http(d, "PUT", "/Maestro", corpo, tent=12, timeout=120)
  return len(fb64)

 def a_publicar():
  o, d = par()
  chave = str(b.get("chave") or ""); cd = str(b.get("chave_destino") or "")
  if not cd:
   raise Falha("Crie a casca do Maestro antes de publicar o fluxo.")
  mapa = b.get("mapa") or {}
  tmo, fl = pull_maestro(o, chave)
  tmd, fld = pull_maestro(d, cd)
  if tmd.get("Nome") != tmo.get("Nome"):
   raise Falha("O Maestro %s do destino nao corresponde a '%s'." % (cd, tmo.get("Nome")))
  ctx = montar_ctx(mapa, o["prefixo"], d["prefixo"])
  novo, est = transformar_fluxo(fl, ctx, b.get("segredos") or {}, b.get("overrides") or {}, True)
  novo = limpar_excluidos(novo, o, mapa, est)
  tam = put_fluxo(d, cd, novo)
  time.sleep(1.5)
  tmd2, fl2 = pull_maestro(d, cd)
  def chave_bloco(x):
   return json.dumps([x.get("jsonata"), x.get("request"), x.get("statement"), x.get("return")], ensure_ascii=False, sort_keys=True)
  b_env = dict((x.get("name"), chave_bloco(x)) for x in novo.get("config") or [])
  b_lid = dict((x.get("name"), chave_bloco(x)) for x in fl2.get("config") or [])
  ok_cfg = b_env == b_lid and str(fl2.get("tree") or "") == str(novo.get("tree") or "")
  kv2 = dict((c.get("key"), c.get("value")) for c in fl2.get("constants") or [])
  kvn = dict((c.get("key"), c.get("value")) for c in novo.get("constants") or [])
  ok_cst = kv2 == kvn
  src_tokens = [tok_de((m.get("origem") or {}).get("token")) for m in (mapa.get("maestros") or {}).values()]
  return {"ok": "S" if (ok_cfg and ok_cst) else "N", "chave_origem": chave, "chave_destino": cd, "estatisticas": est, "bytes": tam,
          "conferencia": {"blocos": ok_cfg, "constantes": ok_cst}, "residuos": residuos(fl2, o["prefixo"], src_tokens),
          "erro": "" if (ok_cfg and ok_cst) else "O fluxo gravado no destino difere do enviado (blocos=%s, constantes=%s)." % (ok_cfg, ok_cst)}

 def a_criar_cron():
  o, d = par()
  chave = str(b.get("chave") or ""); existente = str(b.get("chave_destino_existente") or "")
  mapa = b.get("mapa") or {}
  src = um(o, "/CronMaestro", chave)
  t = src.get("TCronMaestro") or {}; tc = src.get("TCron") or {}
  try:
   req = json.loads(t.get("Request") or "{}")
  except Exception:
   req = {}
  ctx = montar_ctx(mapa, o["prefixo"], d["prefixo"])
  est = {"webhooks": 0, "tables": 0, "prefixo": 0}
  avisos = []
  if "/Login/autenticar" in str(req.get("url") or ""):
   op = str(b.get("chave_operador_destino") or "").strip(); amb = str(b.get("chave_ambiente_destino") or "").strip()
   if not op or not amb:
    raise Falha("O cron %s autentica na API: informe as chaves do destino." % t.get("Nome"))
   for h in req.get("header") or []:
    if str(h.get("key")).lower() == "authorization":
     h["value"] = op
   if isinstance(req.get("body"), dict):
    req["body"]["PublicKey"] = amb
   elif isinstance(req.get("body"), str):
    try:
     bj = json.loads(req["body"]); bj["PublicKey"] = amb; req["body"] = json.dumps(bj)
    except Exception:
     req["body"] = json.dumps({"PublicKey": amb})
   ativar = "S"
  else:
   req = tr_obj(req, ctx, est)
   ativar = "S" if str(b.get("ativar") or "N") == "S" else "N"
   if est["webhooks"] == 0 and "token=" in str(req.get("url") or ""):
    avisos.append("URL do cron aponta para um Maestro que nao foi migrado")
  cod = str(t.get("CodMaestro") or "[]")
  cods = re.findall(r'"(\d+)"\s*:', cod)
  novo_cod = ""
  if cods:
   alvo = (mapa.get("maestros") or {}).get(cods[0]) or {}
   novo_cod = str(alvo.get("chave_destino") or "")
   if not novo_cod:
    avisos.append("cron ligado ao Maestro %s, que nao foi migrado" % cods[0])
  excluir = b.get("excluir") or []
  if not existente and str(b.get("recuperar") or "") == "S":
   existente = achar(d, "/CronMaestro", "Nome", t.get("Nome"), excluir)
  cab = {"Chave": existente, "Nome": t.get("Nome"), "Tipo": str(t.get("Tipo") or "1"), "Request": json.dumps(req, ensure_ascii=False), "ResponseModel": t.get("ResponseModel") or "{}"}
  if novo_cod:
   cab["CodMaestro"] = novo_cod
  corpo = dados({"TCronMaestro": cab, "TCron": {"Timer": tc.get("Timer") or "? * ? ? ? ?", "Ativar": ativar, "TimeZone": tc.get("TimeZone") or "America/Sao_Paulo"}}, Menu="CronMaestro", App="Panel")
  if existente:
   resp, rec = http(d, "PUT", "/CronMaestro", corpo, tent=2), ""
  else:
   resp, rec = criar_seguro(d, "/CronMaestro", "Nome", t.get("Nome"), excluir, lambda: http(d, "PUT", "/CronMaestro", corpo, tent=1))
  if rec:
   return {"ok": "S", "chave_origem": chave, "chave_destino": rec, "nome": t.get("Nome"), "ativo": ativar, "avisos": avisos + ["resposta da criacao falhou, mas o cron foi encontrado no destino (sem duplicar)"]}
  m = re.search(r"(\d+)", resp)
  if "erro" in resp.lower()[:40]:
   raise Falha("Falha ao criar o cron %s: %s" % (t.get("Nome"), resp[:160]))
  return {"ok": "S", "chave_origem": chave, "chave_destino": existente or (m.group(1) if m else ""), "nome": t.get("Nome"), "ativo": ativar, "avisos": avisos}

 def a_criar_embed():
  o, d = par()
  chave = str(b.get("chave") or ""); existente = str(b.get("chave_destino_existente") or "")
  mapa = b.get("mapa") or {}
  src = um(o, "/EmbedMaestro", chave).get("TEmbedMaestro") or {}
  cods = re.findall(r'"(\d+)"\s*:', str(src.get("CodMaestro") or ""))
  alvo = (mapa.get("maestros") or {}).get(cods[0] if cods else "") or {}
  if not alvo.get("chave_destino"):
   raise Falha("O Maestro do embed '%s' ainda nao foi migrado." % src.get("Titulo"))
  avisos = []
  e = {}
  for k, v in src.items():
   if k in ("ID", "Chave", "CodMaestro", "TokenMaestro"):
    continue
   if k.startswith("Perm") and str(v or "").strip() not in ("", "[]"):
    avisos.append("permissao %s nao copiada (IDs do ambiente de origem)" % k); v = "" if k in ("PermCli", "PermPerf") else "[]"
   e[k] = v
  excluir = b.get("excluir") or []
  if not existente and str(b.get("recuperar") or "") == "S":
   existente = achar(d, "/EmbedMaestro", "Titulo", src.get("Titulo"), excluir)
  e["Chave"] = existente; e["CodMaestro"] = str(alvo["chave_destino"])
  corpo = dados({"TEmbedMaestro": e}, Menu="EmbedMaestro", App="Panel")
  if existente:
   resp, rec = http(d, "PUT", "/EmbedMaestro", corpo, tent=2), ""
  else:
   resp, rec = criar_seguro(d, "/EmbedMaestro", "Titulo", src.get("Titulo"), excluir, lambda: http(d, "PUT", "/EmbedMaestro", corpo, tent=1))
  if rec:
   return {"ok": "S", "chave_origem": chave, "chave_destino": rec, "titulo": src.get("Titulo"), "avisos": avisos + ["resposta da criacao falhou, mas o embed foi encontrado no destino (sem duplicar)"]}
  if "erro" in resp.lower()[:40]:
   raise Falha("Falha ao criar o embed %s: %s" % (src.get("Titulo"), resp[:160]))
  m = re.search(r"(\d+)", resp)
  return {"ok": "S", "chave_origem": chave, "chave_destino": existente or (m.group(1) if m else ""), "titulo": src.get("Titulo"), "avisos": avisos}

 def a_verificar():
  o, d = par()
  mapa = b.get("mapa") or {}
  src_tokens = [tok_de((m.get("origem") or {}).get("token")) for m in (mapa.get("maestros") or {}).values()]
  out = []
  for k, m in sorted((mapa.get("maestros") or {}).items()):
   cd = str(m.get("chave_destino") or "")
   if not cd:
    continue
   if time.time() - T0 > 200:
    out.append({"chave_origem": k, "pendente": "S"}); continue
   try:
    tm, fl = pull_maestro(d, cd)
    out.append({"chave_origem": k, "chave_destino": cd, "nome": tm.get("Nome"), "blocos": len(fl.get("config") or []), "residuos": residuos(fl, o["prefixo"], src_tokens)})
   except Exception as ex:
    out.append({"chave_origem": k, "chave_destino": cd, "erro": str(ex)[:160]})
  tbs, _ = lista_toda(d, "/TablesCMaestro", "Titulo")
  return {"ok": "S", "maestros": out, "tables_destino": len(tbs)}

 def a_autoteste():
  amostra = "<html>" + ("abc123-" * 400) + "https://x.desk.ms/?token=iagentics.8195.AbCdEf&get=true ç é ã</html>"
  e = lz_enc(amostra)
  ctx = montar_ctx({"tables": {"5": "7", "21": "30"}, "maestros": {}}, "iagentics", "novo")
  est = {"webhooks": 0, "tables": 0, "prefixo": 0}
  cod = 'def _rows(H, tid, q=""):\n x=1\nr=_rows(H, 21, "a")\nT="https://api.desk.ms/TablesMaestro5"\nCFG_TID = 21\nu="https://iagentics.desk.ms/x"'
  t2 = tr_texto(cod, ctx, est)
  return {"ok": "S", "lzss_ok": lz_dec(e) == amostra, "lzss_taxa": round(len(e) / float(len(base64.b64encode(amostra.encode()))), 3),
          "remap": t2, "est": est}

 # ------------------------------------------------------------ Nexo Manager: cadastro de ambientes + proxy assinado para os agentes
 MGR_TID = int("__MGR_TID__")
 AGENTE_ACOES = ("info", "grafo", "saude_maestro", "uso", "riscos", "satisfacao")

 def mgr_rows():
  r = requests.post("https://api.desk.ms/TablesMaestro%d/lista" % MGR_TID, headers={"Authorization": token_atual(), "Content-Type": "application/json"},
                    json={"Pesquisa": "", "Ativo": "1"}, timeout=40)
  j = r.json() if r.status_code == 200 else {}
  if isinstance(j, dict) and j.get("erro"):
   raise Falha("Nao consegui ler o cadastro de ambientes: " + str(j.get("erro"))[:100])
  return [x for x in (j.get("root") or []) if str(x.get("Campo26") or "").strip()]

 def a_mgr_ambientes():
  out = []
  for x in mgr_rows():
   out.append({"prefixo": str(x.get("Campo26")), "nome": str(x.get("Campo27") or x.get("Campo26")), "agente_url": str(x.get("Campo28") or ""),
               "tem_agente": "S" if (x.get("Campo28") and x.get("Campo29")) else "N", "observacao": str(x.get("Campo30") or "")})
  out.sort(key=lambda a: (a["prefixo"] != pref_ok(PREFIXO_ATUAL), a["nome"].lower()))
  return {"ok": "S", "ambientes": out}

 def a_mgr_salvar_ambiente():
  pre = pref_ok(b.get("prefixo")); nome = str(b.get("nome") or "").strip()[:120] or pre
  url = str(b.get("agente_url") or "").strip(); seg = str(b.get("agente_segredo") or "").strip()
  if url and (not url.startswith("https://") or ("token=%s." % pre) not in url):
   raise Falha("O endereco do agente precisa ser o webhook do Maestro do proprio ambiente (https://...?token=%s....)." % pre)
  if seg and len(seg) < 32:
   raise Falha("Segredo do agente muito curto.")
  ex = [x for x in mgr_rows() if str(x.get("Campo26")) == pre]
  reg = {"Chave": str(ex[0]["Chave"]) if ex else "", "Campo26": pre, "Campo27": nome,
         "Campo28": url or (str(ex[0].get("Campo28") or "") if ex else ""), "Campo29": seg or (str(ex[0].get("Campo29") or "") if ex else "")}
  r = requests.put("https://api.desk.ms/TablesMaestro%d" % MGR_TID, headers={"Authorization": token_atual(), "Content-Type": "application/json"}, json={"TTableMaestro": reg}, timeout=40)
  if r.status_code != 200 or "erro" in r.text[:40].lower():
   raise Falha("Falha ao salvar: " + r.text[:120])
  return {"ok": "S", "prefixo": pre}

 def a_mgr_agente():
  pre = pref_ok(b.get("prefixo")); acao_ag = str(b.get("acao_agente") or "")
  if acao_ag not in AGENTE_ACOES:
   raise Falha("Acao do agente nao permitida.")
  par_ag = b.get("params") or {}
  if not isinstance(par_ag, dict):
   raise Falha("parametros invalidos")
  ex = [x for x in mgr_rows() if str(x.get("Campo26")) == pre]
  if not ex or not ex[0].get("Campo28") or not ex[0].get("Campo29"):
   raise Falha("Ambiente sem agente cadastrado.")
  ts = str(int(time.time()))
  base = "%s|%s|%s" % (acao_ag, ts, json.dumps(par_ag, sort_keys=True, separators=(",", ":"), ensure_ascii=False))
  sig = hmac.new(str(ex[0]["Campo29"]).encode(), base.encode("utf-8"), hashlib.sha256).hexdigest()
  try:
   r = requests.post(str(ex[0]["Campo28"]), json={"acao": acao_ag, "ts": ts, "sig": sig, "params": par_ag}, timeout=225)
   j = r.json()
  except Exception as e:
   raise Falha("O agente de %s nao respondeu: %s" % (pre, str(e)[:100]))
  if isinstance(j, dict) and isinstance(j.get("resultado"), dict):
   j = j["resultado"]
  if not isinstance(j, dict):
   raise Falha("Resposta inesperada do agente de %s." % pre)
  return j

 acoes = {"origem": a_origem, "conectar": a_conectar, "inventario": a_inventario, "analisar": a_analisar, "simular": a_simular, "criar_table": a_criar_table,
          "criar_maestro": a_criar_maestro, "publicar": a_publicar, "criar_cron": a_criar_cron, "criar_embed": a_criar_embed,
          "verificar": a_verificar, "autoteste": a_autoteste,
          "mgr_ambientes": a_mgr_ambientes, "mgr_salvar_ambiente": a_mgr_salvar_ambiente, "mgr_agente": a_mgr_agente}
 acao = str(b.get("acao") or "")
 try:
  if acao not in acoes:
   return {"ok": "N", "erro": "Acao desconhecida."}
  checar_ticket()
  return acoes[acao]()
 except Falha as e:
  return {"ok": "N", "erro": str(e)}
 except Exception as e:
  return {"ok": "N", "erro": "Erro interno: " + str(e)[:200]}
resultado = logica(memoria)
