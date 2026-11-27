"""IAG-183 — Superaprovador: destravar RCs (Maestro 8784).
Guard: superaprovador OU master. ListarRCsTravadas: RCs 'Aguardando Aprovador Indicado'
paradas ha mais de X dias (ConfigNexo CFG:destravar_dias.valor, padrao 3) OU cujo aprovador
efetivo esta inativo/ausente. DestravarRC: aprovar/reprovar/reatribuir com justificativa
OBRIGATORIA; grava evento RCDestravada (cadeia IAG-36 ja consome e destaca); notifica o
aprovador original (SMTP Table 4 se existir, senao aviso na trilha); nao aprova a propria demanda."""

GUARD = '''#python,resultado!
def logica(memoria):
 def _nx_guard(memoria, nivel):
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
  ok = (nivel == "qualquer") or (nivel in perfis) or ("master" in perfis and nivel == "superaprovador")
  if not ok:
   return negar("Voce nao tem permissao para esta acao.")
  b["por"] = str(d.get("n", "")).strip()[:80]
  b["_email"] = email
  b["_nome"] = str(d.get("n", "")).strip()
  b["_alias"] = alias
  b["_perfis"] = sorted(perfis)
  return True

'''

# shared helpers (nested) for aprovador efetivo + aprovadores inativos/ausentes
HELP = '''
 def _carregar(H):
  import requests, json as _j, datetime
  hoje = datetime.date.today().strftime("%Y-%m-%d")
  r1 = requests.post("https://api.desk.ms/TablesMaestro1/lista", headers=H, json={"Pesquisa": "Aguardando Aprovador Indicado", "Ativo": "1"}, timeout=40)
  rcs = [x for x in ((r1.json() or {}).get("root") or []) if str(x.get("Campo33", "")) == "Aguardando Aprovador Indicado"]
  r2 = requests.post("https://api.desk.ms/TablesMaestro21/lista", headers=H, json={"Pesquisa": "", "Ativo": "1"}, timeout=50)
  aud = sorted(((r2.json() or {}).get("root") or []), key=lambda x: str(x.get("Campo29", "")))
  efet = {}
  dind = {}
  for a in aud:
   ac = str(a.get("Campo27"))
   pac = str(a.get("Campo26", ""))
   if ac == "AprovadorIndicadoPendente":
    efet[pac] = a.get("Campo28", "")
    dind[pac] = a.get("Campo29", "")
   elif ac == "Delegacao":
    try:
     efet[pac] = _j.loads(a.get("Campo31") or "{}").get("delegado_para", efet.get(pac, ""))
    except Exception:
     pass
  # perfis ativos (nome->ativo) + ausencias ativas
  ativos = {}
  ausentes = set()
  for a in aud:
   if str(a.get("Campo27")) == "PerfilAcesso":
    try:
     dd = _j.loads(a.get("Campo31") or "{}")
    except Exception:
     dd = {}
    nm = str(dd.get("nome") or dd.get("alias") or "").strip().lower()
    if nm:
     ativos[nm] = str(dd.get("ativo", "S")).upper() != "N"
   elif str(a.get("Campo27")) == "Ausencia":
    try:
     dd = _j.loads(a.get("Campo31") or "{}")
    except Exception:
     dd = {}
    if str(dd.get("ativo", "S")).upper() != "N" and str(dd.get("inicio", "")) <= hoje <= str(dd.get("fim", "")):
     tn = str(dd.get("titular_nome") or a.get("Campo28") or "").strip().lower()
     if tn:
      ausentes.add(tn)
  return rcs, efet, dind, ativos, ausentes, hoje
 def _dias(dt_ini, hoje):
  import datetime
  try:
   a = datetime.datetime.strptime(str(dt_ini)[:10], "%Y-%m-%d").date()
   b2 = datetime.datetime.strptime(hoje, "%Y-%m-%d").date()
   return (b2 - a).days
  except Exception:
   return 0
 def _destravar_dias(H):
  import requests, json as _j
  try:
   r = requests.post("https://api.desk.ms/TablesMaestro21/lista", headers=H, json={"Pesquisa": "CFG:destravar_dias", "Ativo": "1"}, timeout=30)
   ev = [x for x in ((r.json() or {}).get("root") or []) if x.get("Campo27") == "ConfigNexo" and str(x.get("Campo26", "")) == "CFG:destravar_dias"]
   ev.sort(key=lambda x: (str(x.get("Campo29", "")), int(x.get("Chave") or 0)))
   if ev:
    return int(_j.loads(ev[-1].get("Campo31") or "{}").get("valor", 3) or 3)
  except Exception:
   pass
  return 3
'''

LISTAR = GUARD + ''' r = _nx_guard(memoria, 'superaprovador')
 if r is not True:
  return r
 import requests, json as _j, datetime
 b = memoria.get("BEGIN_init", {})
 token = memoria.get("PARSE_Authorization", {}).get("Authorization", "")
 H = {"Authorization": token, "Content-Type": "application/json"}
''' + HELP + ''' out = {"ok": "N", "erro": "", "travadas_json": "[]", "x_dias": 3}
 try:
  xdias = _destravar_dias(H)
  out["x_dias"] = xdias
  rcs, efet, dind, ativos, ausentes, hoje = _carregar(H)
  por_pac = {}
  for r in rcs:
   pac = str(r.get("Campo52") or r.get("Campo26") or "")
   g = por_pac.setdefault(pac, {"pacote": pac, "rc": r.get("Campo26", ""), "itens": 0, "valor": 0.0,
    "solicitante": r.get("Campo32", ""), "solicitante_email": r.get("Campo51", ""), "centro_custo": r.get("Campo31", ""),
    "data": r.get("Campo34", ""), "categoria": r.get("Campo37", "")})
   g["itens"] += 1
   try:
    g["valor"] += float(str(r.get("Campo30") or "0").replace(",", "."))
   except Exception:
    pass
  travadas = []
  for pac, g in por_pac.items():
   ap = str(efet.get(pac, "")).strip()
   apl = ap.lower()
   dias = _dias(dind.get(pac) or g["data"], hoje)
   motivos = []
   if dias >= xdias:
    motivos.append("parada ha %d dia(s) (SLA %d)" % (dias, xdias))
   if apl and apl in ativos and not ativos[apl]:
    motivos.append("aprovador inativo")
   if apl and apl in ausentes:
    motivos.append("aprovador ausente")
   if not ap:
    motivos.append("sem aprovador definido")
   if motivos:
    g["valor"] = "%.2f" % g["valor"]
    g["aprovador"] = ap
    g["dias_parada"] = dias
    g["motivos"] = motivos
    travadas.append(g)
  travadas.sort(key=lambda x: -int(x.get("dias_parada", 0)))
  out["travadas_json"] = _j.dumps(travadas, ensure_ascii=False)
  out["ok"] = "S"
 except Exception as e:
  out["erro"] = str(e)[:200]
 return out
resultado = logica(memoria)'''

DESTRAVAR = GUARD + ''' r = _nx_guard(memoria, 'superaprovador')
 if r is not True:
  return r
 import requests, json as _j, datetime
 b = memoria.get("BEGIN_init", {})
 token = memoria.get("PARSE_Authorization", {}).get("Authorization", "")
 H = {"Authorization": token, "Content-Type": "application/json"}
 T21 = "https://api.desk.ms/TablesMaestro21"
 out = {"ok": "N", "erro": "", "notificacao": ""}
 try:
  pacote = str(b.get("rc_pacote") or b.get("pacote") or "").strip()
  decisao = str(b.get("decisao") or "").strip().lower()
  justificativa = str(b.get("justificativa") or "").strip()
  reatribuir_para = str(b.get("reatribuir_para") or "").strip()
  quem = str(b.get("_nome") or b.get("_alias") or b.get("por") or "").strip()
  meu_email = str(b.get("_email") or "").strip().lower()
  if not pacote:
   out["erro"] = "Informe a RC/pacote."
   return out
  if decisao not in ("aprovar", "reprovar", "reatribuir"):
   out["erro"] = "Decisao invalida (aprovar/reprovar/reatribuir)."
   return out
  if not justificativa:
   out["erro"] = "A justificativa e obrigatoria."
   return out
  if decisao == "reatribuir" and not reatribuir_para:
   out["erro"] = "Informe para quem reatribuir."
   return out
  r1 = requests.post("https://api.desk.ms/TablesMaestro1/lista", headers=H, json={"Pesquisa": pacote, "Ativo": "1"}, timeout=30)
  rows = [x for x in ((r1.json() or {}).get("root") or []) if str(x.get("Campo52") or x.get("Campo26")) == pacote]
  if not rows:
   out["erro"] = "RC/pacote nao encontrado."
   return out
  sol_email = str(rows[0].get("Campo51", "")).strip().lower()
  sol_nome = str(rows[0].get("Campo32", "")).strip().lower()
  if meu_email and meu_email == sol_email:
   out["erro"] = "O superaprovador nao pode aprovar a propria demanda."
   return out
  if quem and quem.strip().lower() == sol_nome:
   out["erro"] = "O superaprovador nao pode aprovar a propria demanda."
   return out
  # aprovador original (efetivo) para notificar
  r2 = requests.post(T21 + "/lista", headers=H, json={"Pesquisa": pacote, "Ativo": "1"}, timeout=30)
  evs = sorted([x for x in ((r2.json() or {}).get("root") or []) if str(x.get("Campo26")) == pacote], key=lambda x: str(x.get("Campo29", "")))
  original = ""
  for a in evs:
   if str(a.get("Campo27")) == "AprovadorIndicadoPendente":
    original = a.get("Campo28", "")
   elif str(a.get("Campo27")) == "Delegacao":
    try:
     original = _j.loads(a.get("Campo31") or "{}").get("delegado_para", original)
    except Exception:
     pass
  agora = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
  if decisao == "reatribuir":
   # novo aprovador indicado + mantem pendente
   requests.put(T21, headers=H, json={"TTableMaestro": {"Chave": "", "Campo26": pacote, "Campo27": "AprovadorIndicadoPendente",
    "Campo28": reatribuir_para, "Campo29": agora, "Campo30": "", "Campo31": _j.dumps({"reatribuido_por_superaprovador": quem}, ensure_ascii=False)}}, timeout=30)
   novo_status = "Aguardando Aprovador Indicado"
   det = {"decisao": "reatribuido", "reatribuido": reatribuir_para}
  elif decisao == "aprovar":
   novo_status = "Aberto"
   det = {"decisao": "aprovado"}
  else:
   novo_status = "Reprovado pelo Aprovador Indicado"
   det = {"decisao": "reprovado"}
  for row in rows:
   up = dict(row)
   up["Campo33"] = novo_status
   if decisao == "reprovar":
    up["Campo49"] = (("Reprovado por superaprovador: " + justificativa + " | ") + str(row.get("Campo49") or ""))[:2000]
   requests.put("https://api.desk.ms/TablesMaestro1", headers=H, json={"TTableMaestro": up}, timeout=30)
  # trilha com destaque
  requests.put(T21, headers=H, json={"TTableMaestro": {"Chave": "", "Campo26": pacote, "Campo27": "RCDestravada",
   "Campo28": quem, "Campo29": agora, "Campo30": justificativa,
   "Campo31": _j.dumps(dict(det, aprovador_original=original, destaque="aprovado por superaprovador" if decisao == "aprovar" else ("reatribuido por superaprovador" if decisao == "reatribuir" else "reprovado por superaprovador")), ensure_ascii=False)}}, timeout=30)
  # notificar aprovador original: SMTP se existir, senao aviso na trilha
  notif = "trilha"
  smtp = None
  try:
   rs = requests.post("https://api.desk.ms/TablesMaestro4/lista", headers=H, json={"Pesquisa": "", "Ativo": "1"}, timeout=30)
   contas = [x for x in ((rs.json() or {}).get("root") or [])]
   if contas:
    smtp = contas[0]
  except Exception:
   smtp = None
  email_orig = ""
  try:
   rp = requests.post(T21 + "/lista", headers=H, json={"Pesquisa": "PERFIL:", "Ativo": "1"}, timeout=30)
   for x in ((rp.json() or {}).get("root") or []):
    if str(x.get("Campo27")) == "PerfilAcesso":
     try:
      dd = _j.loads(x.get("Campo31") or "{}")
     except Exception:
      dd = {}
     if str(dd.get("nome", "")).strip().lower() == str(original).strip().lower() or str(dd.get("alias", "")).strip().lower() == str(original).strip().lower():
      email_orig = str(x.get("Campo26", ""))[7:]
      break
  except Exception:
   pass
  enviado = False
  if smtp and email_orig:
   try:
    import smtplib
    from email.mime.text import MIMEText
    srv = str(smtp.get("Campo27") or smtp.get("Campo1") or "")
    porta = int(str(smtp.get("Campo28") or smtp.get("Campo2") or "587") or "587")
    usr = str(smtp.get("Campo29") or smtp.get("Campo3") or "")
    pwd = str(smtp.get("Campo30") or smtp.get("Campo4") or "")
    frm = str(smtp.get("Campo31") or usr)
    if srv and usr:
     msg = MIMEText("A requisicao %s foi %s pelo superaprovador %s. Justificativa: %s" % (pacote, det.get("decisao"), quem, justificativa), "plain", "utf-8")
     msg["Subject"] = "[Nexo] RC %s destravada pelo superaprovador" % pacote
     msg["From"] = frm
     msg["To"] = email_orig
     s = smtplib.SMTP(srv, porta, timeout=20)
     try:
      s.starttls()
     except Exception:
      pass
     if pwd:
      s.login(usr, pwd)
     s.sendmail(frm, [email_orig], msg.as_string())
     s.quit()
     enviado = True
     notif = "email"
   except Exception as e2:
    enviado = False
    notif = "trilha"
  # aviso na trilha sempre (fallback e tambem registro)
  requests.put(T21, headers=H, json={"TTableMaestro": {"Chave": "", "Campo26": pacote, "Campo27": "AvisoSuperaprovador",
   "Campo28": quem, "Campo29": agora, "Campo30": ("notificado por e-mail" if enviado else "aviso registrado na trilha (sem SMTP)"),
   "Campo31": _j.dumps({"aprovador_original": original, "email_original": email_orig, "decisao": det.get("decisao"), "via": notif}, ensure_ascii=False)}}, timeout=30)
  out["notificacao"] = notif
  out["ok"] = "S"
 except Exception as e:
  out["erro"] = str(e)[:200]
 return out
resultado = logica(memoria)'''
