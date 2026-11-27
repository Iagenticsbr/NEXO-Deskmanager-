#python,resultado!
def logica(memoria):
 # =====================================================================
 # Calculadora Maestro e IA (backend do Embed de Painel)
 # Mede e simula o consumo de QUALQUER Maestro do ambiente atual:
 #  - execucoes (cada start de Maestro = 1 execucao) por Maestro e por acao
 #  - chamadas de IA (deskmanager.ai.prompt) por Maestro, bloco e acao
 # So LE os Maestros/logs. Grava somente na propria Table (precos e
 # fotografias periodicas dos totais, para medir o ritmo real).
 # =====================================================================
 import requests, json, re, base64, time, hmac, hashlib, ast
 b = memoria.get("BEGIN_init", {}) or {}
 SELF_CHAVE = "__SELF_CHAVE__"
 PREFIXO = "__PREFIXO__"
 SEGREDO = "__SEGREDO__"
 TID = int("__CALC_TID__" if not "__CALC_TID__".startswith("__") else "0")
 PERMITIDOS = set(x.strip() for x in "__OPERADORES__".split(",") if x.strip())
 AI_URL = "deskmanager.ai.prompt"
 SNAP_MIN_SEG = 3600
 T0 = time.time()

 class Falha(Exception):
  pass

 def token():
  a = memoria.get("PARSE_Authorization") or {}
  t = str((a.get("Authorization") if isinstance(a, dict) else "") or "").strip()
  if not t:
   raise Falha("Token do ambiente indisponivel: confira se o cron de autenticacao esta ativo.")
  return t

 def checar_ticket():
  t = str(b.get("ticket") or "")
  partes = t.split("|")
  if len(partes) != 3 or SEGREDO.startswith("__"):
   raise Falha("Acesso negado: abra a Calculadora pelo menu do Painel.")
  op, exp, sig = partes
  esp = hmac.new(SEGREDO.encode(), ("%s|%s" % (op, exp)).encode(), hashlib.sha256).hexdigest()
  if not hmac.compare_digest(esp, sig):
   raise Falha("Acesso negado: ticket invalido. Abra a Calculadora de novo pelo menu do Painel.")
  if not exp.isdigit() or int(exp) < time.time():
   raise Falha("Sessao expirada. Feche e abra de novo pelo menu do Painel.")
  if op not in PERMITIDOS:
   raise Falha("Seu operador nao tem permissao para usar a Calculadora.")

 TK = {"t": ""}
 HOST = "https://%s.desk.ms" % PREFIXO
 def H():
  return {"Authorization": TK["t"], "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8", "X-Requested-With": "XMLHttpRequest"}

 def post(caminho, form, timeout=60):
  r = requests.post(HOST + caminho, data=form, headers=H(), timeout=timeout)
  try:
   return r.json()
  except Exception:
   raise Falha("Resposta inesperada da plataforma em %s (HTTP %d)" % (caminho, r.status_code))

 def dados(d, **e):
  f = {"Dados": json.dumps(d, ensure_ascii=False)}; f.update(e); return f

 def lista_maestros():
  vistos = {}; rod = ""
  for o in ([], [{"Coluna": "Chave", "Direcao": "true"}], [{"Coluna": "Chave", "Direcao": "false"}], [{"Coluna": "Nome", "Direcao": "true"}], [{"Coluna": "Nome", "Direcao": "false"}]):
   r = post("/Maestro/lista", dados({"Pesquisa": "", "Ativo": "1", "Ordem": o}, App="Panel", Mobile="false"))
   rod = rod or str(r.get("rodape") or "")
   for x in r.get("root") or []:
    vistos[str(x.get("Chave"))] = x
   try:
    if len(vistos) >= int(r.get("total") or 0):
     break
   except Exception:
    break
  txt = re.sub(r"<[^>]+>", " ", rod)
  def n(rot):
   m = re.search(rot + r"\s*:\s*([\d\.]+)", txt)
   return int(m.group(1).replace(".", "")) if m else None
  return list(vistos.values()), {"contratado": n("Contratado"), "consumo": n("Consumo"), "texto": re.sub(r"\s+", " ", txt).strip()}

 def logs(ch):
  r = requests.post(HOST + "/Logs/lista", data="Chave=%s&Local=Maestro&Item=&Extra=&Aba=Aba4Maestro&App=Panel" % ch, headers=H(), timeout=45)
  try:
   return r.json()
  except Exception:
   return {}

 def pull(ch):
  r = post("/Maestro", dados({"Chave": str(ch)}, Origem="Construtor", App="Ticket"), timeout=90)
  tm = r.get("TMaestro") or {}
  try:
   fl = json.loads(tm.get("Fluxo") or "{}")
  except Exception:
   fl = {}
  return tm, fl

 def quando(data, hora):
  try:
   return time.mktime(time.strptime("%s %s" % (data, hora), "%d/%m/%y %H:%M:%S"))
  except Exception:
   return None

 # >>> ANALISADOR (funcoes puras: tambem testadas localmente em r27_calc_teste_analisador.py)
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

 PALAVRAS_ACAO = re.compile(r"acao|case|caso|action|comando|cmd|rota|operacao", re.I)

 def _txt(no):
  try:
   return ast.unparse(no)
  except Exception:
   return ast.dump(no)

 def _strs(no):
  out = []
  for x in ast.walk(no):
   if isinstance(x, ast.Constant) and isinstance(x.value, str) and 0 < len(x.value) <= 60:
    out.append(x.value)
  return out

 def _cond_acoes(test):
  """strings comparadas com algo que parece a acao/case do pedido (==, in)."""
  out = []
  for x in ast.walk(test):
   if isinstance(x, ast.Compare) and all(isinstance(op, (ast.Eq, ast.In)) for op in x.ops):
    lados = [x.left] + list(x.comparators)
    nao_const = [l for l in lados if not (isinstance(l, ast.Constant) or isinstance(l, (ast.Tuple, ast.List, ast.Set)))]
    const = [l for l in lados if l not in nao_const]
    if nao_const and const and any(PALAVRAS_ACAO.search(_txt(l)) for l in nao_const):
     for c in const:
      out += _strs(c)
  return out

 def analisar_python(code):
  """Para cada chamada de IA no codigo: acoes que levam ate ela (ifs e despacho por dicionario, subindo pelas funcoes chamadoras),
  se esta dentro de laco (pode chamar varias vezes) e o nome da funcao."""
  try:
   arv = ast.parse(code)
  except Exception:
   return None
  pai = {}
  for n in ast.walk(arv):
   for f in ast.iter_child_nodes(n):
    pai[f] = n
  # variaveis que guardam a URL da IA (ai_url = cfg.get("ai_url", "https://...ai.prompt"))
  vars_ia = set()
  for n in ast.walk(arv):
   if isinstance(n, ast.Assign):
    v = n.value
    eh_url = (isinstance(v, (ast.Constant, ast.JoinedStr, ast.BinOp)) and any(AI_URL in s for s in _strs(v))) or \
             (isinstance(v, ast.Call) and isinstance(v.func, ast.Attribute) and v.func.attr == "get" and any(AI_URL in s for s in _strs(v)))
    if eh_url:
     for t in n.targets:
      if isinstance(t, ast.Name):
       vars_ia.add(t.id)
  chamadas = []
  defs_nomes = set(n.name for n in ast.walk(arv) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)))
  def direto(a):
   if isinstance(a, ast.Constant) and isinstance(a.value, str) and AI_URL in a.value:
    return True
   if isinstance(a, ast.JoinedStr) and any(AI_URL in s for s in _strs(a)):
    return True
   if isinstance(a, ast.BinOp) and any(AI_URL in s for s in _strs(a)):
    return True
   return isinstance(a, ast.Name) and a.id in vars_ia
  for n in ast.walk(arv):
   if isinstance(n, ast.Call):
    args = list(n.args) + [k.value for k in n.keywords]
    if isinstance(n.func, ast.Name) and n.func.id in defs_nomes and not any(isinstance(a, ast.Constant) and isinstance(a.value, str) and AI_URL in a.value for a in args):
     continue  # repassa a variavel da URL para uma funcao propria: a chamada real e contada dentro dela
    if any(direto(a) for a in args):
     chamadas.append(n)
  # funcoes por nome e onde sao chamadas/referenciadas
  defs = {}
  for n in ast.walk(arv):
   if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
    defs.setdefault(n.name, []).append(n)
  refs = {}
  for n in ast.walk(arv):
   nm = n.id if isinstance(n, ast.Name) else (n.attr if isinstance(n, ast.Attribute) else None)
   if nm and nm in defs and not isinstance(pai.get(n), (ast.FunctionDef, ast.AsyncFunctionDef)):
    refs.setdefault(nm, []).append(n)

  def subir(no, prof, vistos):
   """devolve (acoes, laco, funcoes, irrestrito, condicional): irrestrito = existe caminho ate o topo sem condicao de acao;
   condicional = ha um if que nao e de acao no caminho (ex.: so com anexo, so se a IA estiver ligada)"""
   acoes = set(); laco = False; funcs = []; livre = False; cond = False
   cond_aqui = False
   atual = no
   while atual in pai:
    p = pai[atual]
    if isinstance(p, (ast.For, ast.While, ast.AsyncFor, ast.comprehension, ast.ListComp, ast.DictComp, ast.SetComp, ast.GeneratorExp)):
     if not (isinstance(p, (ast.For, ast.While, ast.AsyncFor)) and atual in getattr(p, "orelse", [])):
      laco = True
    if isinstance(p, ast.If) and (atual in p.body or atual in p.orelse):
     a = _cond_acoes(p.test) if atual in p.body else []
     if a:
      acoes |= set(a); cond_aqui = True
     else:
      cond = True
    if isinstance(p, ast.IfExp) and atual in (p.body, p.orelse):
     a = _cond_acoes(p.test) if atual is p.body else []
     if a:
      acoes |= set(a); cond_aqui = True
     else:
      cond = True
    if isinstance(p, ast.Dict) and atual in p.values:
     k = p.keys[p.values.index(atual)]
     if isinstance(k, ast.Constant) and isinstance(k.value, str):
      acoes.add(k.value); cond_aqui = True
    if isinstance(p, (ast.FunctionDef, ast.AsyncFunctionDef)):
     funcs.append(p.name)
     if cond_aqui:
      return acoes, laco, funcs, False, cond
     usos = [u for u in refs.get(p.name, []) if u not in vistos]
     if not usos or prof >= 5:
      return acoes, laco, funcs, True, cond
     c_todos = True
     for u in usos:
      vistos.add(u)
      a2, l2, f2, li2, c2 = subir(u, prof + 1, vistos)
      acoes |= a2; laco = laco or l2; livre = livre or li2; c_todos = c_todos and c2
      funcs += [f for f in f2 if f not in funcs]
     return acoes, laco, funcs, livre, cond or c_todos
    atual = p
   return acoes, laco, funcs, not cond_aqui, cond

  out = []
  for c in chamadas:
   a, l, f, livre, cond = subir(c, 0, set())
   out.append({"acoes": sorted(a), "laco": l, "funcao": f[0] if f else "", "sem_condicao": livre, "condicional": cond})
  return out

 def acoes_conhecidas_python(code):
  try:
   arv = ast.parse(code)
  except Exception:
   return []
  s = set()
  for n in ast.walk(arv):
   if isinstance(n, (ast.If, ast.IfExp)):
    s |= set(_cond_acoes(n.test))
  return sorted(x for x in s if re.match(r"^[A-Za-z][A-Za-z0-9_\- ]{0,40}$", x))

 def caminho_bloco(fl, nome):
  for p in str(fl.get("tree") or "").split(";"):
   ps = p.split(".")
   if ps and ps[-1] == nome:
    return ps
  return [nome]

 def acoes_do_caminho(fl, ps):
  """acoes exigidas pelos IF/CASE acima do bloco na arvore (so ramos TRUE)."""
  st = dict((x.get("name"), str(x.get("statement") or "")) for x in fl.get("config") or [] if x.get("statement") is not None)
  acoes = []; conds = []
  for i, anc in enumerate(ps[:-1]):
   s = ""
   if anc.startswith("CASE_") and anc in st:
    s = st[anc]  # CASE como ancestral = ramo verdadeiro
   elif anc.startswith("TRUE_"):
    s = st.get("IF_" + anc[5:]) or st.get("CASE_" + anc[5:]) or ""
   if s:
    conds.append(s[:160])
    if PALAVRAS_ACAO.search(s) and not re.search(r"!=|\bnot\b|\$not", s):
     acoes += [x for x in re.findall(r"['\"]([^'\"]{1,60})['\"]", s)]
  return acoes, conds

 def texto_bloco(b):
  return json.dumps(b, ensure_ascii=False)

 def analisar_ia(fl):
  """pontos de IA de um fluxo: por bloco, tipo (HTTP = 1 chamada por vez que o bloco roda; python = conforme a acao)."""
  blocos = []; pontos = 0
  consts = ""
  for c in fl.get("constants") or []:
   k = str(c.get("key", "")); v = str(c.get("value", ""))
   try:
    if k.endswith("_LZSS") and v:
     consts += lz_dec(v)
    elif k.endswith("_B64") and v:
     consts += base64.b64decode(v).decode("utf-8", "replace")
   except Exception:
    pass
  todas = set()
  for bl in fl.get("config") or []:
   nome = str(bl.get("name") or "")
   s = texto_bloco(bl)
   code = str(bl.get("jsonata") or "")
   if code.lstrip().startswith("#python"):
    todas |= set(acoes_conhecidas_python(code.split("\n", 1)[1] if "\n" in code else ""))
   if bl.get("statement") is not None and PALAVRAS_ACAO.search(str(bl.get("statement"))):
    todas |= set(re.findall(r"['\"]([^'\"]{1,40})['\"]", str(bl.get("statement"))))
   n = s.count(AI_URL)
   if not n:
    continue
   ps = caminho_bloco(fl, nome)
   acoes_arv, conds = acoes_do_caminho(fl, ps)
   if bl.get("request") is not None and not code:
    blocos.append({"bloco": nome, "tipo": "HTTP", "chamadas_no_codigo": n, "sempre": True, "laco": False, "acoes": sorted(set(acoes_arv)),
                   "condicoes": conds, "metodo": "1 chamada cada vez que o bloco roda"})
    pontos += 1
    continue
   if code.lstrip().startswith("#python"):
    an = analisar_python(code.split("\n", 1)[1] if "\n" in code else "")
    if an is None:
     blocos.append({"bloco": nome, "tipo": "python", "chamadas_no_codigo": n, "sempre": None, "laco": False, "acoes": sorted(set(acoes_arv)),
                    "condicoes": conds, "metodo": "codigo nao analisavel: conta como possivel a cada execucao do bloco", "pontos": []})
     pontos += n
     continue
    ac = set(acoes_arv); livre = False; laco = False
    for p in an:
     ac |= set(p["acoes"]); livre = livre or (p["sem_condicao"] and not p["acoes"]); laco = laco or p["laco"]
    blocos.append({"bloco": nome, "tipo": "python", "chamadas_no_codigo": len(an) or n, "sempre": bool(livre and not ac),
                   "laco": laco, "acoes": sorted(ac), "condicoes": conds, "pontos": an,
                   "metodo": ("1 ou mais por execucao do bloco nas acoes listadas" if ac else "possivel a cada execucao do bloco (sem acao identificada)")})
    pontos += len(an) or n
   else:
    blocos.append({"bloco": nome, "tipo": "outro", "chamadas_no_codigo": n, "sempre": None, "laco": False, "acoes": sorted(set(acoes_arv)), "condicoes": conds,
                   "metodo": "possivel a cada execucao do bloco"})
    pontos += n
  if AI_URL in consts and not blocos:
   blocos.append({"bloco": "(constantes)", "tipo": "outro", "chamadas_no_codigo": consts.count(AI_URL), "sempre": None, "laco": False, "acoes": [], "condicoes": [],
                  "metodo": "URL de IA em constante: conferir manualmente"})
  return {"pontos": pontos, "blocos": blocos, "acoes_conhecidas": sorted(todas)[:80]}

 def ia_na_execucao(analise, acao, rodaram):
  """(min, max, detalhes) de chamadas de IA numa execucao, a partir dos blocos que rodaram e da acao do pedido."""
  mn = 0; mx = 0; det = []
  for bl in analise["blocos"]:
   if bl["bloco"] not in rodaram:
    continue
   if bl["tipo"] == "HTTP":
    mn += 1; mx += 1; det.append(bl["bloco"]); continue
   pts = bl.get("pontos") or []
   if pts:
    # pontos especificos da acao + pontos sem condicao de acao dentro do bloco
    esp = [p for p in pts if p["acoes"] and acao in p["acoes"]]
    livres = [p for p in pts if not p["acoes"]]
    if bl["acoes"] and acao not in bl["acoes"] and not livres:
     continue
    cand = esp + livres
    if not cand:
     continue
    # o bloco rodou nesta acao: minimo = 1 se alguma chamada nao depende de outra condicao (anexo, config ligada...)
    mn += 1 if any(not p.get("condicional") for p in cand) else 0
    mx += sum(3 if p["laco"] else 1 for p in cand)
    det.append(bl["bloco"])
   else:
    mn += 0 if bl.get("sempre") is None else 1
    mx += max(1, int(bl.get("chamadas_no_codigo") or 1)); det.append(bl["bloco"] + "?")
  return mn, mx, det

 def ia_por_acao(analise):
  """estimativa (min, max) de chamadas de IA por execucao, para cada acao conhecida do Maestro (usada na Simulacao)."""
  acoes = set(analise.get("acoes_conhecidas") or [])
  for bl in analise["blocos"]:
   acoes |= set(bl["acoes"])
   for p in bl.get("pontos") or []:
    acoes |= set(p["acoes"])
  out = {}
  for a in sorted(acoes):
   todos = set(bl["bloco"] for bl in analise["blocos"] if not bl["acoes"] or a in bl["acoes"])
   mn, mx, det = ia_na_execucao(analise, a, todos)
   if mx:
    out[a] = {"min": mn, "max": mx, "blocos": det}
  todos = set(bl["bloco"] for bl in analise["blocos"] if not bl["acoes"])
  mn, mx, det = ia_na_execucao(analise, "(outra)", todos)
  out["(qualquer outra acao)"] = {"min": mn, "max": mx, "blocos": det}
  return out

 def blocos_que_rodaram(log_txt, nomes):
  return set(nm for nm in nomes if re.search(r"(?<![A-Za-z0-9_])" + re.escape(nm) + r" Iniciando", log_txt))

 def acao_do_pedido(req_txt):
  try:
   j = json.loads(req_txt)
  except Exception:
   j = None
  if isinstance(j, dict):
   for k in ("acao", "case", "action", "tipo_acao", "comando", "cmd"):
    v = j.get(k)
    if isinstance(v, str) and v.strip():
     return v.strip()[:60]
   if "operador_cod" in j or "usuario_cod" in j:
    return "(abertura pelo Painel/Portal)"
   if not j:
    return "(sem parametros: tela ou cron)"
   return "(outro: " + ",".join(sorted(j.keys()))[:40] + ")"
  m = re.search(r'"(?:acao|case)"\s*:\s*"([^"]{1,60})"', req_txt or "")
  if m:
   return m.group(1)
  return "(sem parametros: tela ou cron)" if not (req_txt or "").strip() else "(nao identificado)"
 # <<< ANALISADOR

 # ------------------------------------------------------------ Table da calculadora (config + fotografias)
 def tab_lista():
  if not TID:
   return []
  try:
   r = requests.post("https://api.desk.ms/TablesMaestro%d/lista" % TID, headers={"Authorization": TK["t"], "Content-Type": "application/json"},
                     json={"Pesquisa": "", "Ativo": "1"}, timeout=40)
   j = r.json()
   return (j.get("root") or []) if isinstance(j, dict) else []
  except Exception:
   return []

 def tab_gravar(reg):
  if not TID:
   raise Falha("Table da calculadora nao configurada.")
  r = requests.put("https://api.desk.ms/TablesMaestro%d" % TID, headers={"Authorization": TK["t"], "Content-Type": "application/json"},
                   json={"TTableMaestro": reg}, timeout=40)
  if r.status_code != 200 or "erro" in r.text[:200].lower():
   raise Falha("Falha ao gravar na Table da calculadora: " + r.text[:120])
  return r.text

 PADRAO_CFG = {"contratado": None, "valor_plano": 0, "preco_execucao": 0, "modo_maestro": "excedente", "preco_ia": 0, "moeda": "R$"}

 def ler_config(rows):
  cfg = dict(PADRAO_CFG); chave = ""
  for x in rows:
   if str(x.get("Campo26")) == "CONFIG":
    try:
     cfg.update(json.loads(x.get("Campo28") or "{}")); chave = str(x.get("Chave"))
    except Exception:
     pass
  return cfg, chave

 def snaps(rows):
  out = []
  for x in rows:
   if str(x.get("Campo26")) == "SNAP":
    try:
     d = json.loads(x.get("Campo28") or "{}")
     out.append({"ts": int(d.get("ts") or 0), "consumo": d.get("c"), "t": d.get("t") or {}})
    except Exception:
     pass
  out.sort(key=lambda z: z["ts"])
  return out

 def num(v, nome, mn=0, mx=1e9):
  try:
   f = float(str(v).replace(",", "."))
  except Exception:
   raise Falha("Valor invalido em %s." % nome)
  if f != f or f < mn or f > mx:
   raise Falha("Valor fora da faixa em %s." % nome)
  return f

 # ------------------------------------------------------------ acoes
 NAO_NEXO = re.compile(r"^(nexo manager|nexo - agente de gestao|nexospend|calculadora|migrador)", re.I)
 def grupo(nome):
  n = str(nome or "").strip()
  if NAO_NEXO.match(n):
   return "Outros"
  return "Nexo" if re.match(r"^(nexo\b|nexo_|rfq\b|configura|formulario_compras|al.ada de requisi|spend analysis agent$|rfq agent$)", n, re.I) else "Outros"

 def a_inicio():
  ms, plano = lista_maestros()
  rows = tab_lista(); cfg, _ = ler_config(rows)
  return {"ok": "S", "prefixo": PREFIXO, "self": SELF_CHAVE, "plano": plano, "config": cfg,
          "maestros": sorted([{"chave": str(m.get("Chave")), "nome": m.get("Nome"), "grupo": grupo(m.get("Nome"))} for m in ms], key=lambda z: int(z["chave"])),
          "snapshots": len(snaps(rows))}

 def a_tempo_real():
  ms, plano = lista_maestros()
  agora = time.time(); hoje = time.strftime("%d/%m/%y")
  rows = tab_lista(); hist = snaps(rows); cfg, _ = ler_config(rows)
  res = []; totais = {}
  lista = sorted(ms, key=lambda z: int(z.get("Chave") or 0))
  def lg_de(m):
   try:
    return str(m.get("Chave")), logs(str(m.get("Chave")))
   except Exception:
    return str(m.get("Chave")), None
  try:
   from concurrent.futures import ThreadPoolExecutor
   with ThreadPoolExecutor(max_workers=8) as p:
    LG = dict(p.map(lg_de, lista))
  except Exception:
   LG = dict(lg_de(m) for m in lista)
  for m in lista:
   ch = str(m.get("Chave"))
   lg = LG.get(ch)
   if lg is None:
    res.append({"chave": ch, "nome": m.get("Nome"), "grupo": grupo(m.get("Nome")), "pendente": "S", "self": ch == SELF_CHAVE}); continue
   rs = lg.get("root") or []
   tot = int(lg.get("total") or 0); totais[ch] = tot
   tss = [t for t in (quando(r.get("Data"), r.get("Hora")) for r in rs) if t]
   falhas = sum(1 for r in rs if not str(r.get("Descricao") or "").lower().startswith("sucesso"))
   ritmo = None; fonte = ""
   # 1) medido entre fotografias (preferido): a mais antiga dos ultimos 7 dias com pelo menos 1 h
   base = [s for s in hist if agora - s["ts"] >= 3600 and agora - s["ts"] <= 7 * 86400 and ch in s["t"]]
   if base:
    s0 = base[0]; dias = (agora - s0["ts"]) / 86400.0
    ritmo = max(0, tot - int(s0["t"][ch])) / dias; fonte = "medido (%.1f dia(s))" % dias
   elif tot and tss:
    if tot <= len(rs):
     dias = max(1.0, (agora - min(tss)) / 86400.0)
     ritmo = tot / dias; fonte = "todas as %d execucoes" % tot
    elif len(tss) >= 2 and max(tss) > min(tss):
     # janela minima de 1 dia: rajadas (15 execucoes em minutos) nao viram ritmo de centenas por dia
     dias = max((agora - min(tss)) / 86400.0, 1.0)
     ritmo = len(tss) / dias; fonte = "ultimas %d execucoes (estimativa)" % len(tss)
   elif tot == 0:
    ritmo = 0.0; fonte = "sem execucoes"
   n_hoje = sum(1 for r in rs if r.get("Data") == hoje)
   res.append({"chave": ch, "nome": m.get("Nome"), "grupo": grupo(m.get("Nome")), "total": tot, "ritmo_dia": ritmo, "fonte": fonte,
               "hoje": n_hoje, "hoje_mais": n_hoje == len(rs) and tot > len(rs), "falhas_amostra": falhas, "amostra": len(rs),
               "ultima": ("%s %s" % (rs[0].get("Data"), rs[0].get("Hora"))) if rs else "", "self": ch == SELF_CHAVE})
  gravou = False
  if TID and totais and (not hist or agora - hist[-1]["ts"] >= SNAP_MIN_SEG):
   try:
    tab_gravar({"Chave": "", "Campo26": "SNAP", "Campo27": time.strftime("%Y-%m-%d %H:%M"), "Campo28": json.dumps({"ts": int(agora), "c": plano.get("consumo"), "t": totais}, separators=(",", ":"))})
    gravou = True; hist.append({"ts": int(agora), "consumo": plano.get("consumo"), "t": totais})
   except Exception:
    gravou = False
  serie = [{"ts": s["ts"], "consumo": s["consumo"], "total": sum(int(v) for v in s["t"].values())} for s in hist[-120:]]
  return {"ok": "S", "prefixo": PREFIXO, "plano": plano, "config": cfg, "maestros": res, "gerado_em": time.strftime("%d/%m/%Y %H:%M:%S"),
          "foto_gravada": gravou, "fotos": len(hist), "serie": serie}

 def a_analisar():
  ch = str(b.get("chave") or "")
  if not ch.isdigit():
   raise Falha("Chave de Maestro invalida.")
  tm, fl = pull(ch)
  if not tm:
   raise Falha("Maestro %s nao encontrado." % ch)
  an = analisar_ia(fl)
  return {"ok": "S", "chave": ch, "nome": tm.get("Nome"), "blocos": len(fl.get("config") or []), "ia": an, "ia_por_acao": ia_por_acao(an)}

 def amostra_ia(ch, tm, fl, an, limite_t=200):
  """le request.info + log.info das ultimas execucoes (em paralelo) e estima as chamadas de IA de cada uma."""
  nomes = [str(x.get("name")) for x in fl.get("config") or [] if x.get("name")]
  lg = logs(ch); rs = (lg.get("root") or [])[:15]
  def uma(x):
   desc = str(x.get("Descricao") or "").replace("\\/", "/")
   links = re.findall(r'href="([^"]+)"', desc)
   req = [u for u in links if "request.info" in u]; lgi = [u for u in links if "log.info" in u]
   acao = "(nao identificado)"; rodaram = set(); okl = False
   if time.time() - T0 < limite_t:
    try:
     if req:
      acao = acao_do_pedido(requests.get(req[0], timeout=15).text)
    except Exception:
     pass
    try:
     if lgi and an["blocos"]:
      rodaram = blocos_que_rodaram(re.sub(r"\s+", " ", requests.get(lgi[0], timeout=15).text), nomes); okl = True
    except Exception:
     pass
   mn, mx, det = ia_na_execucao(an, acao, rodaram) if okl else (0, 0, [])
   return {"quando": "%s %s" % (x.get("Data"), x.get("Hora")), "acao": acao, "ok": desc.lower().startswith("sucesso"),
           "ia_min": mn, "ia_max": mx, "ia_blocos": det, "log_lido": okl or not an["blocos"]}
  try:
   from concurrent.futures import ThreadPoolExecutor
   with ThreadPoolExecutor(max_workers=8) as p:
    ex = list(p.map(uma, rs))
  except Exception:
   ex = [uma(x) for x in rs]
  por = {}
  for e in ex:
   p = por.setdefault(e["acao"], {"acao": e["acao"], "execucoes": 0, "ia_min": 0, "ia_max": 0})
   p["execucoes"] += 1; p["ia_min"] += e["ia_min"]; p["ia_max"] += e["ia_max"]
  lidas = [e for e in ex if e["log_lido"]]
  n = float(len(lidas) or 1)
  return {"chave": ch, "nome": tm.get("Nome"), "total": int(lg.get("total") or 0), "amostra": len(ex), "lidas": len(lidas),
          "ia_por_execucao_min": sum(e["ia_min"] for e in lidas) / n, "ia_por_execucao_max": sum(e["ia_max"] for e in lidas) / n,
          "por_acao": sorted(por.values(), key=lambda z: -z["execucoes"]), "execucoes": ex}

 def a_ia_resumo():
  """analise de IA de todos os Maestros + amostra das execucoes recentes dos que tem IA."""
  ms, _ = lista_maestros()
  def analisa(m):
   ch = str(m.get("Chave"))
   try:
    tm, fl = pull(ch)
    return ch, tm, fl, analisar_ia(fl)
   except Exception as e:
    return ch, {"Nome": m.get("Nome")}, {}, {"pontos": 0, "blocos": [], "acoes_conhecidas": [], "erro": str(e)[:120]}
  try:
   from concurrent.futures import ThreadPoolExecutor
   with ThreadPoolExecutor(max_workers=6) as p:
    an = list(p.map(analisa, ms))
  except Exception:
   an = [analisa(m) for m in ms]
  out = []
  for ch, tm, fl, a in sorted(an, key=lambda z: int(z[0])):
   item = {"chave": ch, "nome": tm.get("Nome"), "grupo": grupo(tm.get("Nome")), "pontos": a["pontos"], "blocos_ia": a["blocos"], "ia_por_acao": ia_por_acao(a) if a["pontos"] else {},
           "acoes_conhecidas": a.get("acoes_conhecidas") or []}
   if a["pontos"]:
    if time.time() - T0 < 170:
     s = amostra_ia(ch, tm, fl, a)
     item.update({k: s[k] for k in ("amostra", "lidas", "ia_por_execucao_min", "ia_por_execucao_max", "por_acao")})
    else:
     item["pendente"] = "S"
   out.append(item)
  return {"ok": "S", "maestros": out, "gerado_em": time.strftime("%d/%m/%Y %H:%M:%S")}

 def a_amostra():
  ch = str(b.get("chave") or "")
  if not ch.isdigit():
   raise Falha("Chave de Maestro invalida.")
  tm, fl = pull(ch)
  if not tm:
   raise Falha("Maestro %s nao encontrado." % ch)
  an = analisar_ia(fl)
  r = amostra_ia(ch, tm, fl, an)
  r.update({"ok": "S", "ia": an, "ia_por_acao": ia_por_acao(an)})
  return r

 def a_salvar_config():
  c = b.get("config") or {}
  if not isinstance(c, dict):
   raise Falha("Configuracao invalida.")
  novo = {"valor_plano": num(c.get("valor_plano") or 0, "valor do plano"), "preco_execucao": num(c.get("preco_execucao") or 0, "preco por execucao", 0, 1e6),
          "preco_ia": num(c.get("preco_ia") or 0, "preco por chamada de IA", 0, 1e6),
          "modo_maestro": "todas" if c.get("modo_maestro") == "todas" else "excedente",
          "contratado": (int(num(c.get("contratado"), "execucoes contratadas", 0, 1e9)) if str(c.get("contratado") or "").strip() else None),
          "moeda": "R$", "alterado_em": time.strftime("%Y-%m-%d %H:%M:%S"), "alterado_por": str(b.get("ticket") or "").split("|")[0]}
  rows = tab_lista(); _, chave = ler_config(rows)
  tab_gravar({"Chave": chave, "Campo26": "CONFIG", "Campo27": novo["alterado_em"], "Campo28": json.dumps(novo, separators=(",", ":"))})
  cfg2, _ = ler_config(tab_lista())
  if abs(float(cfg2.get("preco_ia") or 0) - novo["preco_ia"]) > 1e-9 or abs(float(cfg2.get("preco_execucao") or 0) - novo["preco_execucao"]) > 1e-9:
   raise Falha("A configuracao foi enviada mas nao foi confirmada na leitura.")
  return {"ok": "S", "config": cfg2}

 ACOES = {"inicio": a_inicio, "tempo_real": a_tempo_real, "analisar": a_analisar, "amostra": a_amostra, "ia_resumo": a_ia_resumo, "salvar_config": a_salvar_config}
 try:
  acao = str(b.get("acao") or "")
  if acao not in ACOES:
   return {"ok": "N", "erro": "acao desconhecida"}
  checar_ticket()
  TK["t"] = token()
  return ACOES[acao]()
 except Falha as e:
  return {"ok": "N", "erro": str(e)}
 except Exception as e:
  return {"ok": "N", "erro": "erro interno: " + str(e)[:200]}
resultado = logica(memoria)
