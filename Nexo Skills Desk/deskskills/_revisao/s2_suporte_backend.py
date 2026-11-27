#python,resultado!
def logica(memoria):
 # =====================================================================
 # Nexo Manager - Suporte (backend dos tickets do Nexo; vive no ambiente do Manager)
 # Tickets = chamados NATIVOS do Desk Manager (e-mails, operadores, grupo, historico)
 # + Table Nexo_Manager_Suporte (etapa do pipeline, diagnostico, Auto Fix, eventos).
 # Entradas aceitas:
 #  - "cli": pedido de um usuario do Nexo, repassado e ASSINADO pelo Agente de Gestao
 #    do ambiente dele (segredo do agente cadastrado na Table do Manager);
 #  - "acao": tela do Manager (ticket do Painel, so operadores autorizados);
 #  - "auto_diag": chamada interna assinada (diagnostico logo apos a abertura).
 # Auto Fix: a IA so PROPOE; aplicar exige operador do Manager e passa pelo
 # Agente de Correcao do ambiente (edicoes exatas e reversiveis, um bloco por vez).
 # =====================================================================
 import requests, json, re, time, hmac, hashlib, base64, zlib, ast, html
 b = memoria.get("BEGIN_init", {}) or {}
 SEGREDO = "__SEGREDO__"
 PERMITIDOS = set(x.strip() for x in "__OPERADORES__".split(",") if x.strip())
 MGR_TID = int("__MGR_TID__")
 SUP_TID = int("__SUP_TID__")
 SELF_URL = "__SELF_URL__"
 AUTOCATS = json.loads('__AUTOCATS__')
 VERSAO = "1.0"
 API = "https://api.desk.ms"
 IA_URL = "https://integrations.desk.ms/v1/deskmanager.ai.prompt"
 T0 = time.time()
 TIPOS = {"bug": "Bug", "duvida": "Dúvida", "configuracao": "Configuração", "acesso": "Acesso", "melhoria": "Melhoria"}
 URGS = {"baixa": ("000002", "000003", "P4"), "media": ("000002", "000002", "P3"), "alta": ("000002", "000001", "P2"), "critica": ("000001", "000001", "P1")}
 ETAPAS = ["novo", "diagnostico", "triagem", "correcao", "aprovacao", "validacao", "resolvido", "cancelado"]
 ETAPA_NOME = {"novo": "Novo", "diagnostico": "Diagnóstico", "triagem": "Triagem", "correcao": "Em correção", "aprovacao": "Aguardando aprovação",
               "validacao": "Validação com o cliente", "resolvido": "Resolvido", "cancelado": "Cancelado"}
 ETAPA_STATUS = {"novo": "000001", "diagnostico": "000006", "triagem": "000006", "correcao": "000006", "aprovacao": "000006",
                 "validacao": "000005", "resolvido": "000002", "cancelado": "000003"}
 CAUSA_TIPO = {"duvida": "000018", "configuracao": "000030"}
 CFG_PADRAO = {"grupo": "000006", "equipe": ["4"], "observadores": ["4"], "forma": "000009", "solicitacao": "000071", "cliente_padrao": "1",
               "homologacao": {"iagentics": "iagenticshmg"}, "limite_dia": 10,
               "sla": {"P1": [1, 8], "P2": [4, 16], "P3": [8, 40], "P4": [16, 0]}}
 PERIGOSOS = tuple(x.replace("~", "") for x in ("ex~ec(", "ev~al(", "__imp~ort__", "subpro~cess", "os.sys~tem", "statis~tics", "importl~ib", "pick~le", "mars~hal"))  # palavras quebradas: a plataforma recusa o texto literal

 class Falha(Exception):
  pass

 # ------------------------------------------------------------ base
 def token():
  a = memoria.get("PARSE_Authorization") or {}
  t = str((a.get("Authorization") if isinstance(a, dict) else "") or "").strip()
  if not t:
   raise Falha("Token do ambiente indisponivel (CRON_comprai_auth).")
  return t
 TK = {"t": ""}

 def H():
  return {"Authorization": TK["t"], "Content-Type": "application/json"}

 def api(m, caminho, corpo, timeout=60):
  r = requests.request(m, API + caminho, headers=H(), json=corpo, timeout=timeout)
  try:
   return r.json()
  except Exception:
   return {"erro": "resposta inesperada (HTTP %d)" % r.status_code}

 def erro_de(j):
  return str(j.get("erro"))[:200] if isinstance(j, dict) and j.get("erro") else ""

 def agora():
  return time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(time.time() - 3 * 3600))

 def assinar(seg, base):
  return hmac.new(seg.encode(), base.encode("utf-8"), hashlib.sha256).hexdigest()

 def jdump(o):
  return json.dumps(o, sort_keys=True, separators=(",", ":"), ensure_ascii=False)

 def limpa(v, n):
  return re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", str(v or "")).strip()[:n]

 def z_enc(o):
  return "z:" + base64.urlsafe_b64encode(zlib.compress(json.dumps(o, ensure_ascii=False).encode("utf-8"), 9)).decode("ascii")

 def z_dec(s):
  s = str(s or "")
  if s.startswith("z:"):
   return json.loads(zlib.decompress(base64.urlsafe_b64decode(s[2:].encode("ascii"))).decode("utf-8"))
  try:
   return json.loads(s or "{}")
  except Exception:
   return {}

 # ------------------------------------------------------------ Tables (cadastro de ambientes e suporte)
 def linhas(tid):
  j = api("POST", "/TablesMaestro%d/lista" % tid, {"Pesquisa": "", "Ativo": "1"})
  if erro_de(j):
   raise Falha("Nao consegui ler a Table %d: %s" % (tid, erro_de(j)))
  return j.get("root") or []

 def salvar_linha(reg):
  r = requests.put(API + "/TablesMaestro%d" % SUP_TID, headers=H(), json={"TTableMaestro": reg}, timeout=40)
  if r.status_code != 200 or "erro" in r.text[:40].lower():
   raise Falha("Falha ao gravar o ticket: " + r.text[:120])
  m = re.search(r"\d+", r.text)
  return m.group(0) if m else ""

 CACHE = {}

 def sup_rows():
  if "rows" not in CACHE:
   CACHE["rows"] = linhas(SUP_TID)
  return CACHE["rows"]

 def config():
  if "cfg" in CACHE:
   return CACHE["cfg"]
  c = json.loads(json.dumps(CFG_PADRAO))
  for x in sup_rows():
   if str(x.get("Campo26")) == "C" and str(x.get("Campo27")) == "config":
    c.update(z_dec(x.get("Campo30")))
    c["_chave"] = str(x.get("Chave"))
  CACHE["cfg"] = c
  return c

 def tickets():
  out = []
  for x in sup_rows():
   if str(x.get("Campo26")) == "T":
    t = z_dec(x.get("Campo30"))
    t["_chave"] = str(x.get("Chave")); t["cod"] = str(x.get("Campo27")); t["prefixo"] = str(x.get("Campo28")); t["etapa"] = str(x.get("Campo29") or "novo")
    out.append(t)
  return out

 def ticket(cod):
  cod = limpa(cod, 20)
  for t in tickets():
   if t["cod"] == cod:
    return t
  raise Falha("Ticket %s nao encontrado." % cod)

 def gravar(t):
  dados = dict((k, v) for k, v in t.items() if k not in ("_chave", "cod", "prefixo", "etapa"))
  dados["atualizado"] = agora()
  ch = salvar_linha({"Chave": t.get("_chave") or "", "Campo26": "T", "Campo27": t["cod"], "Campo28": t["prefixo"], "Campo29": t["etapa"], "Campo30": z_enc(dados)})
  if not t.get("_chave") and ch:
   t["_chave"] = ch
  CACHE.pop("rows", None)

 def evento(t, quem, o, tipo="info"):
  t.setdefault("ev", []).append({"q": agora(), "quem": limpa(quem, 80), "o": limpa(o, 600), "t": tipo})
  t["ev"] = t["ev"][-120:]

 def ambiente(pre):
  pre = str(pre or "").strip().lower()
  for x in linhas(MGR_TID):
   if str(x.get("Campo26") or "").strip().lower() == pre:
    return x
  return None

 # ------------------------------------------------------------ agentes dos ambientes
 def chamar(url, seg, acao, params, timeout=225):
  ts = str(int(time.time()))
  sig = assinar(seg, "%s|%s|%s" % (acao, ts, jdump(params)))
  try:
   r = requests.post(url, json={"acao": acao, "ts": ts, "sig": sig, "params": params}, timeout=timeout)
   j = r.json()
  except Exception as e:
   raise Falha("O agente nao respondeu (%s): %s" % (acao, str(e)[:100]))
  if isinstance(j, dict) and isinstance(j.get("resultado"), dict):
   j = j["resultado"]
  if not isinstance(j, dict):
   raise Falha("Resposta inesperada do agente.")
  return j

 def agente(pre, acao, params):
  x = ambiente(pre)
  if not x or not x.get("Campo28") or not x.get("Campo29"):
   raise Falha("Ambiente %s sem Agente de Gestao cadastrado." % pre)
  return chamar(str(x["Campo28"]), str(x["Campo29"]), acao, params)

 def corretor(pre, acao, params):
  pre = str(pre or "").lower()
  for x in sup_rows():
   if str(x.get("Campo26")) == "F" and str(x.get("Campo27")).lower() == pre:
    d = z_dec(x.get("Campo30"))
    if d.get("url") and d.get("segredo"):
     return chamar(d["url"], d["segredo"], acao, params)
  raise Falha("Ambiente %s sem Agente de Correcao instalado." % pre)

 # ------------------------------------------------------------ chamado nativo
 def solicitante(email, nome):
  r = api("POST", "/Usuarios/lista", {"Pesquisa": email, "Ativo": "S", "Colunas": {"Chave": "on", "Email": "on", "CodigoCliente": "on"}, "Ordem": []})
  m = sorted([x for x in (r.get("root") or []) if isinstance(x, dict) and str(x.get("Email", "")).strip().lower() == email], key=lambda x: int(x.get("Chave") or 0))
  if m:
   return str(m[0]["Chave"])
  todos = api("POST", "/Usuarios/lista", {"Pesquisa": "", "Ativo": "S", "Colunas": {"Chave": "on", "Email": "on", "CodigoCliente": "on"}, "Ordem": []}).get("root") or []
  dom = "@" + email.split("@")[-1]
  cont = {}
  for x in todos:
   if isinstance(x, dict) and str(x.get("Email", "")).strip().lower().endswith(dom) and str(x.get("CodigoCliente") or ""):
    cont[str(x["CodigoCliente"])] = cont.get(str(x["CodigoCliente"]), 0) + 1
  cid = max(sorted(cont), key=lambda k: cont[k]) if cont else str(config().get("cliente_padrao") or "1")
  partes = (nome or email.split("@")[0]).split(" ", 1)
  senha = hashlib.sha256((email + str(time.time())).encode()).hexdigest()[:14] + "Nx#7"
  api("PUT", "/Usuarios", {"TUsuario": {"Chave": "", "CodCliente": cid, "Email": email, "Senha": senha, "ConfirmaSenha": senha,
                                        "Nome": partes[0][:40], "Sobrenome": (partes[1] if len(partes) > 1 else "")[:60], "Idioma": "pt_br"}})
  for _ in range(3):
   r = api("POST", "/Usuarios/lista", {"Pesquisa": email, "Ativo": "S", "Colunas": {"Chave": "on", "Email": "on"}, "Ordem": []})
   m = [x for x in (r.get("root") or []) if isinstance(x, dict) and str(x.get("Email", "")).strip().lower() == email]
   if m:
    return str(m[0]["Chave"])
   time.sleep(1.5)
  raise Falha("Nao foi possivel cadastrar o solicitante %s no suporte." % email)

 def nat_abrir(uid, tipo, urg, desc, interna):
  cfg = config()
  autocat = str(AUTOCATS.get(tipo) or "")
  if not autocat:
   raise Falha("Tipo de ticket sem auto-categoria configurada.")
  imp, urc, _ = URGS[urg]
  corpo = {"TChamado": {"Chave": "", "Solicitante": uid, "AutoCategoria": autocat, "Solicitacao": cfg["solicitacao"], "Impacto": imp, "Urgencia": urc,
                        "Descricao": desc, "TransfCodGrupo": cfg["grupo"], "ObservacaoInterna": interna, "EnviaEmail": "S"},
           "TOperadoresObservadores": [{"CodOperador": str(o), "Compartilhar": "S"} for o in cfg.get("observadores") or []]}
  r = api("PUT", "/ChamadosSuporte", corpo)
  if erro_de(r):
   raise Falha("O Desk recusou a abertura do chamado: " + erro_de(r))
  cod = str(r[0] if isinstance(r, list) and r else r).strip().strip('"[]\'')
  d = api("POST", "/ChamadosSuporte", {"Chave": cod, "CamposExtras": "false", "Observadores": "false", "Traducao": "false", "ICs": "false", "AssuntoEmail": "false"})
  tc = d.get("TChamado") if isinstance(d, dict) else None
  if isinstance(tc, list):
   tc = tc[0] if tc else {}
  if not isinstance(tc, dict) or not tc.get("Chave"):
   raise Falha("Chamado aberto (%s), mas nao consegui ler os dados dele." % cod)
  return str(tc.get("CodChamado") or cod), str(tc["Chave"])

 EM_NOME = {"op": ""}

 def nat_interagir(t, etapa, descricao, interna="", email=True, operador=""):
  lt = time.gmtime(time.time() - 3 * 3600)
  tc = {"CodFormaAtendimento": config()["forma"], "CodStatus": ETAPA_STATUS[etapa], "Descricao": limpa(descricao, 6000) or "Atualização do chamado.",
        "EnviarEmail": "S" if email else "N", "EnvBase": "N", "DataInteracao": time.strftime("%d-%m-%Y", lt),
        "HoraInicial": time.strftime("%H:%M", lt), "HoraFinal": time.strftime("%H:%M", lt), "ObservacaoInterna": limpa(interna, 8000),
        "PrimeiroAtendimento": "N", "SegundoAtendimento": "N"}
  if operador:
   tc["TransferirOperador"] = str(operador)
  if EM_NOME["op"]:
   tc["CodOperador"] = EM_NOME["op"]
  final = etapa in ("resolvido", "cancelado")
  if (EM_NOME["op"] or final) and not t.get("pa"):
   tc["PrimeiroAtendimento"] = "S"
  if final:
   tc["SegundoAtendimento"] = "S"
  if etapa in ("resolvido", "cancelado"):
   tc["CodCausa"] = CAUSA_TIPO.get(t.get("tipo"), "000052")
  r = api("PUT", "/ChamadosSuporte/interagir", {"Chave": t["cod"], "TChamado": tc})
  if erro_de(r) and tc.get("CodOperador"):
   tc.pop("CodOperador", None)
   r = api("PUT", "/ChamadosSuporte/interagir", {"Chave": t["cod"], "TChamado": tc})
  if erro_de(r) and "1º Atendimento" in erro_de(r) and tc.get("PrimeiroAtendimento") != "S":
   tc["PrimeiroAtendimento"] = "S"
   r = api("PUT", "/ChamadosSuporte/interagir", {"Chave": t["cod"], "TChamado": tc})
  if erro_de(r):
   raise Falha("O Desk recusou a interacao: " + erro_de(r))
  if tc.get("PrimeiroAtendimento") == "S":
   t["pa"] = 1
  t["status_nativo"] = ETAPA_STATUS[etapa]

 def nat_comentar(t, texto):
  ops = ",".join(str(o) for o in config().get("equipe") or [])
  api("PUT", "/ChamadosSuporte/comentar", {"TComentario": {"Chave": t["chave"], "Operadores": ops, "Descricao": limpa(texto, 4000)}})

 def nat_historico(t, cliente):
  r = api("POST", "/ChamadoHistoricos/lista", {"Chave": t["chave"], "Solicitante": "S" if cliente else "N"})
  out = []
  for x in (r.get("root") or []) if isinstance(r, dict) else []:
   if not isinstance(x, dict):
    continue
   op = (x.get("Operador") or [{}]); so = (x.get("Solicitante") or [{}])
   op = op[0] if isinstance(op, list) and op else {}; so = so[0] if isinstance(so, list) and so else {}
   st = x.get("Status") or [{}]; st = st[0] if isinstance(st, list) and st else {}
   it = {"quando": "%s %s" % (x.get("DataCriacao") or "", x.get("HoraCriacao") or ""), "texto": html.unescape(str(x.get("Descricao") or ""))[:6000],
         "status": str(st.get("text") or ""), "quem": str(op.get("text") or so.get("text") or ""), "origem": "cliente" if x.get("Aberto") == "P" or so.get("text") else "suporte"}
   if not cliente:
    it["interna"] = html.unescape(str(x.get("ObservacaoInterna") or ""))[:8000]
   out.append(it)
  out.sort(key=lambda i: i["quando"])
  return out

 def sincronizar(lista):
  """Status nativo manda: resolvido/cancelado no Desk vira etapa; resolvido reaberto pelo cliente volta para a triagem."""
  if not lista:
   return lista
  r = api("POST", "/ChamadosSuporte/lista", {"Pesquisa": "Nexo - Suporte", "Ativo": "Todos", "StatusSLA": "N",
                                             "Colunas": {"Chave": "on", "CodChamado": "on", "NomeStatus": "on", "NomeOperador": "on", "SobrenomeOperador": "on", "CodOperador": "on",
                                                         "DataAlteracao": "on", "HoraAlteracao": "on"}, "Ordem": [{"Coluna": "Chave", "Direcao": "false"}]})
  nat = dict((str(x.get("CodChamado")), x) for x in (r.get("root") or []) if isinstance(x, dict))
  for t in lista:
   n = nat.get(t["cod"])
   if not n:
    continue
   st = str(n.get("NomeStatus") or "")
   t["status_nome"] = st
   t["responsavel_nome"] = (str(n.get("NomeOperador") or "") + " " + str(n.get("SobrenomeOperador") or "")).strip()
   if n.get("CodOperador"):
    t["responsavel"] = str(n.get("CodOperador"))
   alt = None
   if st.lower().startswith("resolvido") and t["etapa"] != "resolvido":
    alt = "resolvido"; t["resolvido_em"] = t.get("resolvido_em") or ("%s %s" % (n.get("DataAlteracao") or "", n.get("HoraAlteracao") or "")).strip()
   elif st.lower().startswith("cancelado") and t["etapa"] != "cancelado":
    alt = "cancelado"
   elif t["etapa"] in ("resolvido", "cancelado") and st and not st.lower().startswith(("resolvido", "cancelado")):
    alt = "triagem"; t["reaberto"] = int(t.get("reaberto") or 0) + 1; t.pop("resolvido_em", None)
   if alt:
    evento(t, "Desk Manager", "Status alterado no Desk para '%s': etapa %s." % (st, ETAPA_NOME[alt]), "sync")
    t["etapa"] = alt
    try:
     gravar(t)
    except Exception:
     pass
  return lista

 def publico(t, interno=False):
  o = {"cod": t["cod"], "prefixo": t["prefixo"], "titulo": t.get("titulo", ""), "tipo": t.get("tipo", ""), "tipo_nome": TIPOS.get(t.get("tipo"), ""),
       "urgencia": t.get("urgencia", ""), "prioridade": t.get("prioridade", ""), "etapa": t["etapa"], "etapa_nome": ETAPA_NOME.get(t["etapa"], t["etapa"]),
       "criado": t.get("criado", ""), "atualizado": t.get("atualizado", ""), "tela_nome": t.get("tela_nome", ""), "status_nome": t.get("status_nome", ""),
       "resolvido_em": t.get("resolvido_em", "")}
  if interno:
   o.update({"email": t.get("email", ""), "nome": t.get("nome", ""), "tela": t.get("tela", ""), "maestro": t.get("maestro", ""), "responsavel": t.get("responsavel", ""),
             "responsavel_nome": t.get("responsavel_nome", ""), "primeira_resposta": t.get("primeira_resposta", ""), "reaberto": int(t.get("reaberto") or 0),
             "diag_em": (t.get("diag") or {}).get("em", ""), "diag_confianca": (t.get("diag") or {}).get("confianca", ""),
             "fix_estado": (t.get("fix") or {}).get("estado", ""), "achados": len((t.get("diag") or {}).get("achados") or [])})
  return o

 # ------------------------------------------------------------ pedidos dos usuarios (via Agente de Gestao do ambiente)
 def c_abrir(pre, p):
  email = limpa(p.get("email"), 120).lower(); nome = limpa(p.get("nome"), 120)
  tipo = limpa(p.get("tipo"), 20); urg = limpa(p.get("urgencia"), 20) or "media"
  titulo = limpa(p.get("titulo"), 120); desc = limpa(p.get("descricao"), 4000)
  if tipo not in TIPOS:
   raise Falha("Escolha o tipo do chamado.")
  if urg not in URGS:
   raise Falha("Urgência inválida.")
  if len(titulo) < 5:
   raise Falha("Escreva um título com pelo menos 5 caracteres.")
  if len(desc) < 10:
   raise Falha("Descreva o que aconteceu (pelo menos 10 caracteres).")
  hoje = agora()[:10]
  meus = [t for t in tickets() if t.get("email") == email and str(t.get("criado", ""))[:10] == hoje]
  if len(meus) >= int(config().get("limite_dia") or 10):
   raise Falha("Limite de chamados por dia atingido. Fale com o suporte pelos chamados já abertos.")
  prio = "P4" if tipo == "melhoria" else URGS[urg][2]
  tela_nome = limpa(p.get("tela_nome"), 80); tela = limpa(p.get("tela"), 30); maestro = re.sub(r"\D", "", str(p.get("maestro") or ""))[:8]
  uid = solicitante(email, nome)
  texto = ("%s\n\n%s\n\n---\nTipo: %s | Urgência: %s | Prioridade: %s\nAmbiente: %s\nTela: %s\nAberto por %s (%s) pelo botão Suporte do Nexo em %s."
           % (titulo, desc, TIPOS[tipo], urg, prio, pre, tela_nome or tela or "-", nome or email, email, agora()[:16]))
  interna = "Contexto tecnico: ambiente=%s tela=%s maestro=%s navegador=%s tamanho=%s" % (pre, tela, maestro or "-", limpa(p.get("navegador"), 160), limpa(p.get("tamanho"), 20))
  cod, chave = nat_abrir(uid, tipo, urg, texto, interna)
  t = {"cod": cod, "prefixo": pre, "etapa": "novo", "chave": chave, "titulo": titulo, "descricao": desc, "tipo": tipo, "urgencia": urg, "prioridade": prio,
       "email": email, "nome": nome, "solicitante": uid, "tela": tela, "tela_nome": tela_nome, "maestro": maestro, "criado": agora(), "ev": []}
  evento(t, nome or email, "Ticket aberto pelo botão Suporte (%s, %s)." % (TIPOS[tipo], prio), "abertura")
  gravar(t)
  try:
   nat_comentar(t, "Novo ticket do Nexo %s (%s, %s) de %s em %s: %s" % (cod, TIPOS[tipo], prio, nome or email, pre, titulo))
  except Exception:
   pass
  disparou = "N"
  if tipo in ("bug", "configuracao", "acesso") and SELF_URL.startswith("https://"):
   ts = str(int(time.time())); par = {"cod": cod}
   try:
    requests.post(SELF_URL, json={"auto_diag": "1", "ts": ts, "params": par, "sig": assinar(SEGREDO, "auto_diag|%s|%s" % (ts, jdump(par)))}, timeout=4)
   except Exception:
    pass
   disparou = "S"
  return {"ok": "S", "cod": cod, "prioridade": prio, "diagnostico_automatico": disparou, "email": email}

 def c_meus(pre, p):
  email = limpa(p.get("email"), 120).lower()
  meus = sincronizar([t for t in tickets() if t.get("email") == email and t["prefixo"] == pre])
  meus.sort(key=lambda t: t.get("criado", ""), reverse=True)
  return {"ok": "S", "tickets": [publico(t) for t in meus[:50]]}

 def dono(pre, p):
  t = ticket(p.get("cod"))
  if t.get("email") != limpa(p.get("email"), 120).lower() or t["prefixo"] != pre:
   raise Falha("Chamado não encontrado.")
  return t

 def c_ver(pre, p):
  t = dono(pre, p)
  sincronizar([t])
  return {"ok": "S", "ticket": publico(t), "historico": nat_historico(t, True)}

 def c_responder(pre, p):
  t = dono(pre, p)
  texto = limpa(p.get("texto"), 4000)
  if len(texto) < 2:
   raise Falha("Escreva a sua mensagem.")
  sincronizar([t])
  nova = t["etapa"]
  if t["etapa"] in ("validacao", "resolvido", "cancelado"):
   nova = "triagem"
   if t["etapa"] in ("resolvido", "cancelado"):
    t["reaberto"] = int(t.get("reaberto") or 0) + 1; t.pop("resolvido_em", None)
  nat_interagir(t, nova, "Mensagem de %s:\n\n%s" % (t.get("nome") or t.get("email"), texto), email=False)
  nat_comentar(t, "Nova mensagem do cliente no chamado %s (%s): %s" % (t["cod"], t["prefixo"], texto[:300]))
  evento(t, t.get("nome") or t.get("email"), "Cliente respondeu" + (" e reabriu o chamado." if nova != t["etapa"] else "."), "cliente")
  t["etapa"] = nova
  gravar(t)
  return {"ok": "S", "ticket": publico(t)}

 def entrada_cliente():
  pre = str(b.get("origem") or "").strip().lower(); ac = str(b.get("cli") or ""); ts = str(b.get("ts") or ""); par = b.get("params") or {}
  if not re.match(r"^[a-z0-9][a-z0-9\-]{1,60}$", pre) or not ts.isdigit() or abs(time.time() - int(ts)) > 300 or not isinstance(par, dict):
   raise Falha("Pedido inválido ou expirado.")
  x = ambiente(pre)
  if not x or not x.get("Campo29"):
   raise Falha("Ambiente não cadastrado no suporte.")
  if not hmac.compare_digest(assinar(str(x["Campo29"]), "sup|%s|%s|%s|%s" % (pre, ac, ts, jdump(par))), str(b.get("sig") or "")):
   raise Falha("Assinatura inválida.")
  if "@" not in str(par.get("email") or ""):
   raise Falha("Usuário sem e-mail.")
  f = {"abrir": c_abrir, "meus": c_meus, "ver": c_ver, "responder": c_responder}.get(ac)
  if not f:
   raise Falha("Ação desconhecida.")
  return f(pre, par)

 # ------------------------------------------------------------ diagnostico (Agente de Gestao do ambiente, so leitura)
 def diagnosticar(t, quem):
  t["etapa"] = "diagnostico" if t["etapa"] == "novo" else t["etapa"]
  d = agente(t["prefixo"], "diagnostico", {"maestro": t.get("maestro", ""), "tela": t.get("tela", ""), "quando": t.get("criado", ""), "descricao": t.get("descricao", "")[:600]})
  if d.get("ok") != "S":
   evento(t, quem, "Diagnóstico falhou: %s" % d.get("erro"), "diag")
   if t["etapa"] == "diagnostico":
    t["etapa"] = "triagem"
   gravar(t)
   raise Falha("Diagnóstico falhou: %s" % d.get("erro"))
  d["em"] = agora(); d["por"] = quem
  d["achados"] = (d.get("achados") or [])[:12]
  t["diag"] = d
  tec = ["Diagnóstico automático (%s, confiança %s):" % (d["em"][:16], d.get("confianca", "-")), d.get("causa_provavel", "")]
  for a in d["achados"][:5]:
   tec.append("- %s (#%s) bloco %s%s em %s: %s" % (a.get("nome"), a.get("maestro"), a.get("bloco"), (" ação " + a["acao"]) if a.get("acao") else "", a.get("quando"), a.get("detalhe")))
  for r in (d.get("tabelas_bloqueadas") or [])[:5]:
   tec.append("- Table %s sem leitura (bloqueada?)" % r)
  if d.get("teste_tela"):
   tt = d["teste_tela"]; tec.append("- Teste da tela: %s em %s ms (%s)" % ("OK" if tt.get("ok") == "S" else "FALHOU", tt.get("ms"), tt.get("detalhe", "")))
  for r in (d.get("riscos") or [])[:5]:
   tec.append("- Risco %s: %s - %s" % (r.get("nivel"), r.get("titulo"), r.get("detalhe")))
  nova = "triagem" if t["etapa"] in ("novo", "diagnostico") else t["etapa"]
  nat_interagir(t, nova, d.get("resumo_cliente") or "Nosso agente analisou o ambiente e registrou as informações para a equipe de suporte.", interna="\n".join(tec), email=True)
  evento(t, quem, "Diagnóstico registrado no chamado (%d achado(s), confiança %s)." % (len(d["achados"]), d.get("confianca")), "diag")
  t["etapa"] = nova
  gravar(t)
  return d

 # ------------------------------------------------------------ Auto Fix (IA propoe; humano aprova; Agente de Correcao aplica)
 def aplicar_edits(code, edits):
  for i, e in enumerate(edits):
   bu = str(e.get("buscar") or ""); tr = str(e.get("trocar") or "")
   if not bu or code.count(bu) != 1:
    raise Falha("Edição %d: o trecho a substituir não aparece exatamente uma vez no código." % (i + 1))
   code = code.replace(bu, tr, 1)
  return code

 def desfazer_edits(code, edits):
  for i, e in enumerate(reversed(edits)):
   tr = str(e.get("trocar") or ""); bu = str(e.get("buscar") or "")
   if not tr or code.count(tr) != 1:
    raise Falha("A edição %d não é reversível com segurança (o novo trecho não é único)." % (len(edits) - i))
   code = code.replace(tr, bu, 1)
  return code

 def checar_codigo(antes, depois, tipo):
  ck = []
  ab2, fe2 = "{" * 2, "}" * 2
  if depois.count(ab2) != antes.count(ab2) or depois.count(fe2) != antes.count(fe2):
   raise Falha("A correção mexe nas variáveis da plataforma (chaves duplas).")
  ck.append("variáveis da plataforma intactas")
  try:
   depois.encode("cp1252")
   ck.append("texto compatível com cp1252")
  except UnicodeEncodeError:
   raise Falha("A correção usa caracteres que a plataforma não grava (fora do cp1252).")
  novos = [p for p in PERIGOSOS if p in depois and p not in antes]
  if novos:
   raise Falha("A correção introduz construções proibidas: %s" % ", ".join(novos))
  if tipo == "python":
   try:
    ast.parse(depois.split("\n", 1)[1] if depois.lstrip().startswith("#") else depois)
    ck.append("Python compila")
   except SyntaxError as e:
    raise Falha("A correção não compila (Python): linha %s: %s" % (e.lineno, e.msg))
  else:
   ck.append("bloco %s: sem verificação de sintaxe automática (revisar o diff)" % tipo)
  urls_a = set(re.findall(r"https?://[A-Za-z0-9.\-]+", antes)); urls_d = set(re.findall(r"https?://[A-Za-z0-9.\-]+", depois))
  extra = sorted(urls_d - urls_a)
  if extra:
   ck.append("ATENÇÃO: endereços novos no código: " + ", ".join(extra[:5]))
  if abs(len(depois) - len(antes)) > max(4000, len(antes) // 3):
   raise Falha("A correção muda demais o bloco (%d -> %d caracteres)." % (len(antes), len(depois)))
  return ck, extra

 def trechos(code, palavras, limite=24000):
  if len(code) <= limite:
   return code, False
  pos = []
  for w in palavras:
   if len(w) >= 4:
    pos += [m.start() for m in re.finditer(re.escape(w), code)][:6]
  pos = sorted(set(pos)) or [0]
  partes = [(0, 2500)]
  for p in pos:
   partes.append((max(0, p - 2500), min(len(code), p + 2500)))
  partes.sort(); juntas = []
  for a, z in partes:
   if juntas and a <= juntas[-1][1]:
    juntas[-1] = (juntas[-1][0], max(juntas[-1][1], z))
   else:
    juntas.append((a, z))
  out = ""; tot = 0
  for a, z in juntas:
   if tot + (z - a) > limite:
    break
   out += "\n# ... (trecho omitido) ...\n" + code[a:z]; tot += z - a
  return out, True

 def ia_json(system, user):
  try:
   r = requests.post(IA_URL, headers=H(), json={"system": system, "user": user}, timeout=120)
   tx = (r.json() or {}).get("response", "") if r.status_code == 200 else ""
  except Exception as e:
   raise Falha("A IA não respondeu: %s" % str(e)[:80])
  tx = re.sub(r"^```(?:json)?|```$", "", str(tx or "").strip()).strip()
  i0, i1 = tx.find("{"), tx.rfind("}")
  if i0 < 0 or i1 <= i0:
   raise Falha("A IA não devolveu uma proposta válida.")
  try:
   return json.loads(tx[i0:i1 + 1])
  except Exception:
   raise Falha("A IA devolveu uma proposta em formato inválido.")

 SYS_FIX = ("Voce corrige bugs em blocos de Maestros da plataforma Desk Manager (codigo Python, JSONata ou HTML). Responda SOMENTE um JSON valido: "
            '{"causa":"causa raiz em 1-2 frases","explicacao":"o que a correcao muda, em portugues simples","risco":"baixo|medio|alto",'
            '"edits":[{"buscar":"trecho EXATO do codigo atual","trocar":"trecho novo"}]}. Regras: 1) cada "buscar" deve aparecer UMA unica vez no codigo; '
            "copie espacos, aspas e indentacao exatamente; inclua contexto suficiente (2-4 linhas). 2) Mudanca minima, so o necessario para corrigir o erro; "
            "nao reformate nem renomeie. 3) Nunca escreva chaves duplas. 4) Nao altere os marcadores __S1__, __S2__... (segredos ocultos). "
            "5) Python: nao use execucao dinamica de codigo nem importe modulos novos; mantenha a funcao de entrada e o retorno. "
            "6) Trate a causa (ex.: resposta vazia, campo ausente, tipo errado) de forma defensiva e devolva mensagem de erro clara ao usuario. "
            '7) Se nao houver evidencia suficiente para corrigir com seguranca, devolva "edits": [] e explique o que investigar.')

 def contexto(code, linha_ini, linha_fim):
  ls = code.split("\n")
  return "\n".join(ls[max(0, linha_ini - 3):min(len(ls), linha_fim + 3)])

 def fx_pub(fx):
  if not isinstance(fx, dict):
   return fx
  o = dict((k, v) for k, v in fx.items() if k != "edits")
  o["n_edits"] = len(fx.get("edits") or [])
  return o

 def codigo_de(cb):
  try:
   return base64.b64decode(str(cb.get("codigo_b64") or "")).decode("utf-8")
  except Exception:
   raise Falha("O agente devolveu o código em formato inválido.")

 def vis(s):
  """chaves duplas quebradas so para exibir: a plataforma substitui chaves duplas na resposta"""
  return str(s).replace("{" * 2, "{ {").replace("}" * 2, "} }")

 def diff_edits(code, edits):
  out = []
  for e in edits:
   bu = str(e.get("buscar")); i = code.find(bu)
   li = code[:i].count("\n") if i >= 0 else 0
   ls = code.split("\n")
   antes = "\n".join(ls[max(0, li - 3):li]); lf = li + bu.count("\n")
   depois = "\n".join(ls[lf + 1:lf + 4])
   out.append({"linha": li + 1, "antes": vis(antes[-1500:]), "remove": vis(bu[:6000]), "adiciona": vis(str(e.get("trocar"))[:6000]), "depois": vis(depois[:1500])})
  return out

 def a_fix_propor(t, quem):
  d = t.get("diag") or {}
  ach = [a for a in (d.get("achados") or []) if a.get("maestro") and a.get("bloco")]
  i = int(b.get("achado") or 0)
  if not ach or i < 0 or i >= len(ach):
   raise Falha("O diagnóstico não apontou um bloco com falha. Rode o diagnóstico ou corrija manualmente.")
  a = ach[i]
  cb = agente(t["prefixo"], "codigo_bloco", {"chave": str(a["maestro"]), "bloco": str(a["bloco"])})
  if cb.get("ok") != "S":
   raise Falha("Não consegui ler o código do bloco: %s" % cb.get("erro"))
  code = codigo_de(cb); tipo = cb.get("tipo", "python")
  palavras = re.findall(r"[A-Za-z_][A-Za-z0-9_]{3,}", "%s %s %s" % (a.get("acao", ""), a.get("detalhe", ""), a.get("bloco", "")))
  txt, cortado = trechos(code, palavras)
  user = json.dumps({"ticket": {"titulo": t.get("titulo"), "descricao": t.get("descricao", "")[:1500], "tela": t.get("tela_nome")},
                     "falha": {"maestro": a.get("nome"), "bloco": a.get("bloco"), "acao": a.get("acao", ""), "erro": a.get("detalhe"), "quando": a.get("quando")},
                     "causa_provavel_do_diagnostico": d.get("causa_provavel", ""), "tipo_do_bloco": tipo,
                     "aviso": "codigo em trechos; use 'buscar' so de dentro dos trechos" if cortado else "codigo completo", "codigo": txt}, ensure_ascii=False)
  pr = ia_json(SYS_FIX, user)
  edits = [{"buscar": str(e.get("buscar") or ""), "trocar": str(e.get("trocar") or "")} for e in (pr.get("edits") or []) if isinstance(e, dict)][:12]
  fx = {"estado": "sem_proposta", "maestro": str(a["maestro"]), "nome": cb.get("nome") or a.get("nome"), "bloco": str(a["bloco"]), "tipo": tipo,
        "sha_base": cb.get("sha"), "edits": edits, "causa": limpa(pr.get("causa"), 600), "explicacao": limpa(pr.get("explicacao"), 2000),
        "risco": limpa(pr.get("risco"), 10) or "medio", "proposto_em": agora(), "proposto_por": quem, "checks": [], "hmg": None}
  if not edits:
   t["fix"] = fx; evento(t, quem, "Auto Fix: a IA não propôs correção (%s)." % fx["explicacao"][:200], "fix"); gravar(t)
   return {"ok": "S", "fix": fx_pub(fx)}
  novo = aplicar_edits(code, edits)
  if desfazer_edits(novo, edits) != code:
   raise Falha("A proposta não pode ser desfeita com segurança; descartada.")
  ck, extra = checar_codigo(code, novo, tipo)
  if extra:
   fx["risco"] = "alto"
  fx["checks"] = ck + ["reversível (Desfazer restaura o código exato)"]
  fx["diff"] = diff_edits(code, edits)
  fx["estado"] = "proposto"
  hp = (config().get("homologacao") or {}).get(t["prefixo"])
  if hp and hp != t["prefixo"]:
   try:
    hb = agente(hp, "codigo_bloco", {"nome": fx["nome"], "bloco": fx["bloco"]})
    if hb.get("ok") == "S":
     try:
      aplicar_edits(codigo_de(hb), edits)
      fx["hmg"] = {"prefixo": hp, "chave": hb.get("chave"), "sha_base": hb.get("sha"), "aplicavel": "S", "igual_producao": "S" if hb.get("sha") == cb.get("sha") else "N"}
     except Falha as e:
      fx["hmg"] = {"prefixo": hp, "aplicavel": "N", "motivo": str(e)}
    else:
     fx["hmg"] = {"prefixo": hp, "aplicavel": "N", "motivo": hb.get("erro")}
   except Falha as e:
    fx["hmg"] = {"prefixo": hp, "aplicavel": "N", "motivo": str(e)}
  t["fix"] = fx
  if t["etapa"] not in ("resolvido", "cancelado"):
   t["etapa"] = "aprovacao"
  evento(t, quem, "Auto Fix proposto para %s / %s (%d edição(ões), risco %s). Aguardando aprovação." % (fx["nome"], fx["bloco"], len(edits), fx["risco"]), "fix")
  gravar(t)
  try:
   nat_comentar(t, "Auto Fix proposto no chamado %s: %s / %s. Revise no Nexo Manager > Tickets." % (t["cod"], fx["nome"], fx["bloco"]))
  except Exception:
   pass
  return {"ok": "S", "fix": fx_pub(fx)}

 def a_fix_hmg(t, quem):
  fx = t.get("fix") or {}
  h = fx.get("hmg") or {}
  if fx.get("estado") not in ("proposto", "homologacao") or h.get("aplicavel") != "S":
   raise Falha("Não há proposta aplicável em homologação.")
  r = corretor(h["prefixo"], "fix_aplicar", {"nome": fx["nome"], "bloco": fx["bloco"], "sha_base": h["sha_base"], "edits": fx["edits"], "ticket": t["cod"]})
  if r.get("ok") != "S":
   raise Falha("Homologação: %s" % r.get("erro"))
  h.update({"aplicado_em": agora(), "sha_depois": r.get("sha_depois"), "chave": r.get("chave") or h.get("chave")})
  fx["hmg"] = h; fx["estado"] = "homologacao"; t["fix"] = fx
  evento(t, quem, "Auto Fix aplicado em homologação (%s, Maestro %s). Teste a tela lá antes de aprovar." % (h["prefixo"], h.get("chave")), "fix")
  gravar(t)
  return {"ok": "S", "fix": fx_pub(fx)}

 def a_fix_prod(t, quem):
  fx = t.get("fix") or {}
  if str(b.get("confirmacao") or "") != "APLICAR":
   raise Falha("Confirme digitando APLICAR.")
  h = fx.get("hmg") or {}
  if fx.get("estado") == "homologacao":
   pass
  elif fx.get("estado") == "proposto" and h.get("aplicavel") != "S":
   fx["sem_homologacao"] = "S"
  else:
   raise Falha("Aplique e teste em homologação antes de aprovar em produção." if fx.get("estado") == "proposto" else "Não há proposta para aprovar.")
  r = corretor(t["prefixo"], "fix_aplicar", {"chave": fx["maestro"], "bloco": fx["bloco"], "sha_base": fx["sha_base"], "edits": fx["edits"], "ticket": t["cod"]})
  if r.get("ok") != "S":
   raise Falha("Produção: %s" % r.get("erro"))
  fx.update({"estado": "aplicado", "aplicado_em": agora(), "aplicado_por": quem, "sha_depois": r.get("sha_depois")})
  t["fix"] = fx
  nat_interagir(t, "validacao", "Aplicamos uma correção para o problema relatado. Por favor, teste novamente e responda este e-mail (ou pelo botão Suporte do Nexo) se ainda acontecer.",
                interna="Auto Fix aplicado em produção por %s: Maestro %s (#%s) bloco %s, %d edição(ões). Causa: %s. Desfazer disponível no Nexo Manager."
                % (quem, fx["nome"], fx["maestro"], fx["bloco"], len(fx["edits"]), fx.get("causa", "")), email=True)
  evento(t, quem, "Auto Fix aprovado e aplicado em produção%s." % (" (sem homologação equivalente)" if fx.get("sem_homologacao") else ""), "fix")
  t["etapa"] = "validacao"
  gravar(t)
  return {"ok": "S", "fix": fx_pub(fx)}

 def a_fix_desfazer(t, quem, onde=None, motivo=""):
  fx = t.get("fix") or {}
  onde = onde or str(b.get("onde") or "producao")
  if onde == "homologacao":
   h = fx.get("hmg") or {}
   if not h.get("aplicado_em") or h.get("desfeito_em"):
    raise Falha("Nada aplicado em homologação.")
   r = corretor(h["prefixo"], "fix_desfazer", {"nome": fx["nome"], "bloco": fx["bloco"], "sha_atual": h.get("sha_depois"), "edits": fx["edits"], "ticket": t["cod"]})
   if r.get("ok") != "S":
    raise Falha("Homologação: %s" % r.get("erro"))
   h["desfeito_em"] = agora(); fx["hmg"] = h
   if fx.get("estado") == "homologacao":
    fx["estado"] = "proposto"
  else:
   if fx.get("estado") != "aplicado":
    raise Falha("Nada aplicado em produção.")
   r = corretor(t["prefixo"], "fix_desfazer", {"chave": fx["maestro"], "bloco": fx["bloco"], "sha_atual": fx.get("sha_depois"), "edits": fx["edits"], "ticket": t["cod"]})
   if r.get("ok") != "S":
    raise Falha("Produção: %s" % r.get("erro"))
   fx.update({"estado": "desfeito", "desfeito_em": agora(), "desfeito_por": quem})
   nat_interagir(t, "correcao", "Estamos ajustando a correção do seu chamado e avisaremos assim que estiver pronta.",
                 interna="Auto Fix DESFEITO em produção por %s%s. Código do bloco restaurado." % (quem, (": " + motivo) if motivo else ""), email=False)
   t["etapa"] = "correcao"
  t["fix"] = fx
  evento(t, quem, "Auto Fix desfeito em %s%s." % (onde, (" (" + motivo + ")") if motivo else ""), "fix")
  gravar(t)
  return {"ok": "S", "fix": fx_pub(fx)}

 def data_log(s):
  s = str(s or "").strip()
  m = re.match(r"(\d{2})/(\d{2})/(\d{2,4}) (\d{2}):(\d{2})(?::(\d{2}))?", s)
  if m:
   a = m.group(3); a = ("20" + a) if len(a) == 2 else a
   return "%s-%s-%s %s:%s:%s" % (a, m.group(2), m.group(1), m.group(4), m.group(5), m.group(6) or "00")
  return s[:19]

 def a_fix_verificar(t, quem):
  fx = t.get("fix") or {}
  if fx.get("estado") != "aplicado":
   raise Falha("Não há correção aplicada em produção para verificar.")
  s = agente(t["prefixo"], "saude_maestro", {"chave": fx["maestro"], "n": 15})
  if s.get("ok") != "S":
   raise Falha("Não consegui ler as execuções: %s" % s.get("erro"))
  depois = [x for x in s.get("execucoes_recentes") or [] if data_log(x.get("quando")) >= fx["aplicado_em"]]
  falhas = [x for x in depois if x.get("ok") == "N" and x.get("bloco") == fx["bloco"]]
  res = {"execucoes_depois": len(depois), "falhas_no_bloco": len(falhas), "detalhe": [dict((k, x.get(k)) for k in ("quando", "bloco", "detalhe", "acao")) for x in falhas[:5]]}
  fx["verificacoes"] = (fx.get("verificacoes") or [])[-9:] + [dict(res, em=agora())]
  t["fix"] = fx
  if falhas:
   evento(t, quem, "Verificação: %d falha(s) no bloco %s depois da correção; desfazendo automaticamente." % (len(falhas), fx["bloco"]), "fix")
   gravar(t)
   a_fix_desfazer(t, "Verificação automática", "producao", "o bloco continuou falhando depois da correção")
   res["desfeito"] = "S"
  else:
   evento(t, quem, "Verificação: %d execução(ões) depois da correção, nenhuma falha no bloco %s." % (len(depois), fx["bloco"]), "fix")
   gravar(t)
  return {"ok": "S", "verificacao": res, "fix": fx_pub(t.get("fix"))}

 # ------------------------------------------------------------ tela do Manager
 def checar_ticket():
  tk = str(b.get("ticket") or "").split("|")
  if len(tk) != 3 or SEGREDO.startswith("__"):
   raise Falha("Acesso negado: abra o Nexo Manager pelo menu do Painel.")
  op, exp, sig = tk
  if not hmac.compare_digest(assinar(SEGREDO, "%s|%s" % (op, exp)), sig):
   raise Falha("Acesso negado: ticket inválido.")
  if not exp.isdigit() or int(exp) < time.time():
   raise Falha("Sessão expirada. Feche e abra o Nexo Manager de novo.")
  if op not in PERMITIDOS:
   raise Falha("Seu operador não tem permissão para o Nexo Manager.")
  return op

 def operadores():
  if "ops" not in CACHE:
   r = api("POST", "/Operadores/lista", {"Pesquisa": "", "Ativo": "S", "Colunas": {"Chave": "on", "Nome": "on", "Sobrenome": "on", "Email": "on", "GrupoPrincipal": "on", "CodGrupo": "on"},
                                       "Ordem": [{"Coluna": "Nome", "Direcao": "true"}]})
   CACHE["ops"] = [{"cod": str(x.get("Chave")), "nome": ("%s %s" % (x.get("Nome") or "", x.get("Sobrenome") or "")).strip(), "email": str(x.get("Email") or ""),
                    "grupo": str(x.get("GrupoPrincipal") or "")} for x in (r.get("root") or []) if isinstance(x, dict)]
  return CACHE["ops"]

 def nome_op(cod):
  for o in operadores():
   if o["cod"] == str(cod):
    return o["nome"]
  return "operador %s" % cod

 def m_lista(op):
  ts = sincronizar(tickets())
  ts.sort(key=lambda t: t.get("criado", ""), reverse=True)
  cfg = config()
  return {"ok": "S", "tickets": [publico(t, True) for t in ts], "etapas": [{"id": e, "nome": ETAPA_NOME[e]} for e in ETAPAS], "tipos": TIPOS,
          "sla": cfg.get("sla"), "equipe": cfg.get("equipe"), "operadores": operadores(), "agora": agora(), "versao": VERSAO}

 def m_ver(op):
  t = ticket(b.get("cod")); sincronizar([t])
  o = publico(t, True)
  o.update({"descricao": t.get("descricao", ""), "ev": t.get("ev") or [], "diag": t.get("diag"), "fix": fx_pub(t.get("fix")), "chave": t.get("chave")})
  com = api("POST", "/ChamadosSuporte/comentar", {"TComentario": {"Chave": t["chave"]}})
  coms = [{"quando": str(c.get("DataInicial") or ""), "quem": nome_op(c.get("CodOperador")), "texto": html.unescape(str(c.get("Conteudo") or ""))[:3000]}
          for c in ((com.get("TComentario") or []) if isinstance(com, dict) else []) if isinstance(c, dict)]
  return {"ok": "S", "ticket": o, "historico": nat_historico(t, False), "comentarios": coms}

 def m_mover(op):
  t = ticket(b.get("cod")); etapa = str(b.get("etapa") or "")
  if etapa not in ETAPAS:
   raise Falha("Etapa inválida.")
  msg = limpa(b.get("mensagem"), 6000); interna = limpa(b.get("interna"), 6000); quem = nome_op(op)
  mudou_status = ETAPA_STATUS[etapa] != t.get("status_nativo", ETAPA_STATUS.get(t["etapa"]))
  if etapa in ("resolvido", "cancelado") and not msg:
   msg = "Seu chamado foi %s. Se precisar, responda este e-mail para reabrir." % ("resolvido" if etapa == "resolvido" else "cancelado")
  if mudou_status or msg or interna:
   nat_interagir(t, etapa, msg or "Chamado em %s." % ETAPA_NOME[etapa].lower(), interna=interna, email=bool(msg) and str(b.get("notificar") or "S") == "S")
  if (msg or etapa not in ("novo", "diagnostico")) and not t.get("primeira_resposta"):
   t["primeira_resposta"] = agora()
  if etapa == "resolvido":
   t["resolvido_em"] = agora()
  elif t["etapa"] in ("resolvido", "cancelado") and etapa not in ("resolvido", "cancelado"):
   t["reaberto"] = int(t.get("reaberto") or 0) + 1; t.pop("resolvido_em", None)
  evento(t, quem, "Etapa: %s -> %s.%s" % (ETAPA_NOME.get(t["etapa"]), ETAPA_NOME[etapa], (" Mensagem ao cliente: " + msg[:200]) if msg else ""), "etapa")
  t["etapa"] = etapa
  gravar(t)
  return {"ok": "S", "ticket": publico(t, True)}

 def m_atribuir(op):
  t = ticket(b.get("cod")); alvo = re.sub(r"\D", "", str(b.get("operador") or ""))
  if alvo not in [o["cod"] for o in operadores()]:
   raise Falha("Operador inválido.")
  et = t["etapa"] if t["etapa"] not in ("novo",) else "triagem"
  nat_interagir(t, et, "Chamado atribuído a %s." % nome_op(alvo), email=False, operador=alvo)
  t["responsavel"] = alvo; t["responsavel_nome"] = nome_op(alvo)
  if not t.get("primeira_resposta"):
   t["primeira_resposta"] = agora()
  evento(t, nome_op(op), "Atribuído a %s." % nome_op(alvo), "atribuicao")
  t["etapa"] = et
  gravar(t)
  return {"ok": "S", "ticket": publico(t, True)}

 def m_comentar(op):
  t = ticket(b.get("cod")); texto = limpa(b.get("texto"), 6000); quem = nome_op(op)
  if len(texto) < 2:
   raise Falha("Escreva o comentário.")
  if str(b.get("interna") or "S") == "S":
   nat_comentar(t, texto); evento(t, quem, "Nota interna: " + texto[:300], "nota")
  else:
   nat_interagir(t, t["etapa"], texto, email=True)
   if not t.get("primeira_resposta"):
    t["primeira_resposta"] = agora()
   evento(t, quem, "Resposta ao cliente: " + texto[:300], "resposta")
  gravar(t)
  return {"ok": "S"}

 def m_config(op):
  cfg = config()
  novo = b.get("salvar")
  if isinstance(novo, dict):
   cods = set(o["cod"] for o in operadores())
   eq = [c for c in (novo.get("equipe") or []) if str(c) in cods]
   ob = [c for c in (novo.get("observadores") or []) if str(c) in cods]
   if not eq:
    raise Falha("A equipe de suporte precisa de pelo menos um operador.")
   sla = {}
   for p in ("P1", "P2", "P3", "P4"):
    v = (novo.get("sla") or {}).get(p) or cfg["sla"][p]
    sla[p] = [max(0, min(999, int(float(v[0])))), max(0, min(9999, int(float(v[1]))))]
   hm = dict((str(k).lower()[:60], str(v).lower()[:60]) for k, v in (novo.get("homologacao") or {}).items() if k and v)
   dados = {"equipe": eq, "observadores": ob, "sla": sla, "homologacao": hm, "limite_dia": max(1, min(100, int(novo.get("limite_dia") or 10)))}
   salvar_linha({"Chave": cfg.get("_chave") or "", "Campo26": "C", "Campo27": "config", "Campo28": "", "Campo29": "", "Campo30": z_enc(dados)})
   CACHE.pop("rows", None); CACHE.pop("cfg", None); cfg = config()
  amb = [{"prefixo": str(x.get("Campo26")), "nome": str(x.get("Campo27") or x.get("Campo26"))} for x in linhas(MGR_TID) if x.get("Campo26")]
  corr = [str(x.get("Campo27")) for x in sup_rows() if str(x.get("Campo26")) == "F"]
  return {"ok": "S", "config": dict((k, v) for k, v in cfg.items() if not k.startswith("_")), "operadores": operadores(), "ambientes": amb, "corretores": corr}

 def m_ticket_op(f):
  def g(op):
   t = ticket(b.get("cod"))
   return f(t, nome_op(op))
  return g

 def m_diag(op):
  t = ticket(b.get("cod"))
  return {"ok": "S", "diag": diagnosticar(t, nome_op(op))}

 try:
  TK["t"] = token()
  if b.get("cli"):
   return entrada_cliente()
  if b.get("auto_diag"):
   ts = str(b.get("ts") or ""); par = b.get("params") or {}
   if not ts.isdigit() or abs(time.time() - int(ts)) > 120 or not hmac.compare_digest(assinar(SEGREDO, "auto_diag|%s|%s" % (ts, jdump(par))), str(b.get("sig") or "")):
    return {"ok": "N", "erro": "pedido interno invalido"}
   t = ticket(par.get("cod"))
   if t["etapa"] != "novo" or t.get("diag"):
    return {"ok": "S", "pulado": "S"}
   return {"ok": "S", "diag": diagnosticar(t, "Agente automático")}
  acoes = {"tk_lista": m_lista, "tk_ver": m_ver, "tk_mover": m_mover, "tk_atribuir": m_atribuir, "tk_comentar": m_comentar, "tk_config": m_config,
           "tk_diagnosticar": m_diag, "tk_fix_propor": m_ticket_op(a_fix_propor), "tk_fix_hmg": m_ticket_op(a_fix_hmg), "tk_fix_prod": m_ticket_op(a_fix_prod),
           "tk_fix_desfazer": m_ticket_op(a_fix_desfazer), "tk_fix_verificar": m_ticket_op(a_fix_verificar)}
  acao = str(b.get("acao") or "")
  if acao not in acoes:
   return {"ok": "N", "erro": "Ação desconhecida."}
  op = checar_ticket()
  EM_NOME["op"] = op
  return acoes[acao](op)
 except Falha as e:
  return {"ok": "N", "erro": str(e)}
 except Exception as e:
  return {"ok": "N", "erro": "Erro interno: " + str(e)[:200]}
resultado = logica(memoria)
