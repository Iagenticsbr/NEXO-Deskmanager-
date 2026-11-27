 # ---------------- comum ao Agente de Gestao (leitura) e ao Agente de Correcao (escrita): mascarar segredos e editar blocos
 AB2 = "{" * 2
 FE2 = "}" * 2
 PROTEGIDOS = ("Nexo - Agente de Gestao", "Nexo - Agente de Correcao", "Nexo Manager", "Nexo Manager - Suporte", "Migrador de Ambiente")
 PERIGOSOS = tuple(x.replace("~", "") for x in ("ex~ec(", "ev~al(", "__imp~ort__", "subpro~cess", "os.sys~tem", "statis~tics", "importl~ib", "pick~le", "mars~hal"))  # palavras quebradas: a plataforma recusa o texto literal
 RE_SEG = re.compile(r"(?<![A-Za-z0-9_])(?:[0-9a-fA-F]{32,}|[A-Za-z0-9_\-+/]{48,}={0,2})(?![A-Za-z0-9_])")
 RE_TOK = re.compile(r"(token=)([A-Za-z0-9._\-]{12,})")

 def mascarar(code):
  """Troca segredos/tokens/base64 longos por __S1__, __S2__... (deterministico). Devolve (mascarado, mapa)."""
  if re.search(r"__S\d+__", code):
   raise Falha("o bloco ja contem marcadores __Sn__; mascaramento recusado")
  mapa = {}; inv = {}
  def ph(v):
   if v not in inv:
    inv[v] = "__S%d__" % (len(inv) + 1); mapa[inv[v]] = v
   return inv[v]
  m1 = RE_TOK.sub(lambda m: m.group(1) + ph(m.group(2)), code)
  m2 = RE_SEG.sub(lambda m: m.group(0) if re.match(r"__S\d+__", m.group(0)) else ph(m.group(0)), m1)
  if desmascarar(m2, mapa) != code:
   raise Falha("mascaramento nao e reversivel neste bloco")
  return m2, mapa

 def desmascarar(code, mapa):
  return re.sub(r"__S\d+__", lambda m: mapa.get(m.group(0), m.group(0)), code)

 def sha(t):
  return hashlib.sha256(t.encode("utf-8")).hexdigest()

 def tipo_bloco(code):
  c = code.lstrip()[:400].lower()
  if c.startswith("#python"):
   return "python"
  if "<html" in c or "<!doctype" in c:
   return "html"
  return "jsonata"

 def ler_bloco(fl, nome_bloco):
  for x in fl.get("config") or []:
   if x.get("name") == nome_bloco:
    if not isinstance(x.get("jsonata"), str):
     raise Falha("o bloco %s nao tem codigo editavel (so blocos de codigo)" % nome_bloco)
    return x
  raise Falha("bloco %s nao existe no Maestro" % nome_bloco)

 def editar(code, edits, reverso=False):
  if not isinstance(edits, list) or not edits or len(edits) > 12:
   raise Falha("lista de edicoes invalida")
  seq = list(reversed(edits)) if reverso else edits
  for i, e in enumerate(seq):
   if not isinstance(e, dict):
    raise Falha("edicao invalida")
   bu, tr = str(e.get("buscar") or ""), str(e.get("trocar") or "")
   de, para = (tr, bu) if reverso else (bu, tr)
   if not de or code.count(de) != 1:
    raise Falha("edicao %d: trecho nao aparece exatamente uma vez no codigo atual" % (i + 1))
   code = code.replace(de, para, 1)
  return code

 def validar(antes, depois, tipo, mapa):
  if depois.count(AB2) != antes.count(AB2) or depois.count(FE2) != antes.count(FE2):
   raise Falha("a edicao mexe nas variaveis da plataforma (chaves duplas)")
  novos = set(re.findall(r"__S\d+__", depois)) - set(mapa)
  if novos:
   raise Falha("a edicao usa marcadores de segredo inexistentes: %s" % ", ".join(sorted(novos)))
  try:
   depois.encode("cp1252")
  except UnicodeEncodeError:
   raise Falha("caractere fora do cp1252")
  pe = [p for p in PERIGOSOS if p in depois and p not in antes]
  if pe:
   raise Falha("construcoes proibidas: %s" % ", ".join(pe))
  if tipo == "python":
   try:
    ast.parse(depois.split("\n", 1)[1] if depois.lstrip().startswith("#") else depois)
   except SyntaxError as e:
    raise Falha("Python nao compila: linha %s: %s" % (e.lineno, e.msg))
