#python,resultado!
def logica(memoria):
 # IAG-307 (R44) Parecer tecnico do requisitante. Uma acao "ParecerTecnico" com op:
 #  requisitante (dono da RFQ, ctx assinado): listar | abrir | salvar | anexar | devolver
 #  compras (comprador/master, escopo de categoria): solicitar | consultar
 # Estado = eventos na Table 21 (Campo26 "PARECER:<rfq>"): ParecerSolicitado / ParecerRascunho / ParecerDevolvido.
 # Laudos = arquivos no registro da RC na Table 1 (files.desk.ms), nome "PT-<h>-c<ciclo>-<alvo>-<arquivo>".
 # O parecer so informa Compras: nao bloqueia selecao, aprovacao nem OC.
 import json, base64, hmac, hashlib, time, datetime, re, requests
 b = memoria.get("BEGIN_init", {}) or {}
 cfg = memoria.get("PARSE_Config28", {}) or {}
 H = {"Authorization": (memoria.get("PARSE_Authorization", {}) or {}).get("Authorization", ""), "Content-Type": "application/json"}
 API = "https://api.desk.ms"
 T21 = API + "/TablesMaestro21"
 FILES = "https://files.desk.ms/v1"
 RESULTADOS = {"aprovado": "Aprovado", "aprovado_ressalvas": "Aprovado com ressalvas", "reprovado": "Reprovado"}
 EXTS = ("pdf", "png", "jpg", "jpeg", "doc", "docx", "xls", "xlsx", "txt", "csv")
 MAX_BYTES = 3 * 1024 * 1024
 MAX_GERAL, MAX_FORN, MAX_MSG = 4000, 2000, 1000

 def negar(m):
  return {"ok": "N", "erro": m, "dados_json": ""}

 # ---------------------------------------------------------------- guard HMAC (mesmo formato do build_nx)
 sec = str(cfg.get("nx_secret") or "")
 ctx = str(b.get("ctx") or "")
 if not sec or "." not in ctx:
  return negar("Sessao invalida. Abra esta tela pelo menu do Nexo.")
 part, sig = ctx.rsplit(".", 1)
 esp = base64.urlsafe_b64encode(hmac.new(sec.encode(), ("nx1." + part).encode(), hashlib.sha256).digest()).decode().rstrip("=")
 if not hmac.compare_digest(esp, sig):
  return negar("Sessao invalida. Abra esta tela pelo menu do Nexo.")
 try:
  dctx = json.loads(base64.urlsafe_b64decode(part + "=" * (-len(part) % 4)).decode())
 except Exception:
  return negar("Sessao invalida. Abra esta tela pelo menu do Nexo.")
 if int(dctx.get("x", 0)) < time.time():
  return negar("Sessao expirada. Recarregue o Nexo (F5).")
 email = str(dctx.get("e", "")).strip().lower()
 nome = str(dctx.get("n", "")).strip()[:80]
 if not email:
  return negar("Sessao sem e-mail; recarregue o Nexo.")

 def _lista(tid, q="", timeout=40):
  try:
   r = requests.post(API + "/TablesMaestro%d/lista" % tid, headers=H, json={"Pesquisa": str(q), "Ativo": "1"}, timeout=timeout)
   return (r.json() or {}).get("root") or []
  except Exception:
   return []

 def _k(x):
  try:
   return int(x.get("Chave") or 0)
  except Exception:
   return 0

 perfis = set()
 if email in [x.strip().lower() for x in str(cfg.get("nx_masters") or "").split(",") if x.strip()]:
  perfis.add("master")
 try:
  pl = [x for x in _lista(21, "PERFIL:" + email, 30) if x.get("Campo27") == "PerfilAcesso" and str(x.get("Campo26", "")) == "PERFIL:" + email]
  pl.sort(key=lambda x: (str(x.get("Campo29", "")), _k(x)))
  if pl:
   dp = json.loads(pl[-1].get("Campo31") or "{}")
   if str(dp.get("ativo", "S")).upper() != "N":
    perfis.update([p for p in (dp.get("perfis") or []) if p in ("master", "comprador", "gestor")])
 except Exception:
  pass

 # ---------------------------------------------------------------- utilitarios
 def _agora():
  return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

 def _dumps(o):
  # a Table remove "<...>": guarda < e > escapados (JSON continua valido)
  return json.dumps(o, ensure_ascii=False).replace("<", "\\u003c").replace(">", "\\u003e")

 def _loads(s):
  try:
   v = json.loads(s or "{}")
   return v if isinstance(v, dict) else {}
  except Exception:
   return {}

 def _txt(v, n):
  s = str(v if v is not None else "")
  s = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", s).strip()
  return s[:n]

 def _pacote(rfq):
  m = re.match(r"^(RFQ-.+)-(\d{2})$", str(rfq or ""))
  return m.group(1) if m else str(rfq or "")

 def _h(rfq):
  return hashlib.sha1(str(rfq).encode("utf-8")).hexdigest()[:6]

 def _put21(row):
  r = requests.put(T21, headers=H, json={"TTableMaestro": row}, timeout=30)
  if r.status_code != 200 or "erro" in str(r.text)[:200].lower():
   raise RuntimeError("falha ao gravar o parecer (%s)" % r.status_code)

 def _evento(rfq, tipo, resumo, dados, chave=""):
  _put21({"Chave": str(chave or ""), "Campo26": "PARECER:" + rfq, "Campo27": tipo, "Campo28": nome or email,
          "Campo29": _agora(), "Campo30": _txt(resumo, 200), "Campo31": _dumps(dados)})

 def _eventos(rfq):
  ch = "PARECER:" + rfq
  ev = [x for x in _lista(21, ch) if str(x.get("Campo26", "")) == ch and str(x.get("Campo27", "")).startswith("Parecer")]
  ev.sort(key=lambda x: (str(x.get("Campo29", "")), _k(x)))
  return ev

 def _estado(ev):
  sol = [x for x in ev if x.get("Campo27") == "ParecerSolicitado"]
  if not sol:
   return None
  s = sol[-1]
  sd = _loads(s.get("Campo31"))
  ciclo = int(sd.get("ciclo") or 1)
  ras = [x for x in ev if x.get("Campo27") == "ParecerRascunho" and int(_loads(x.get("Campo31")).get("ciclo") or 0) == ciclo]
  dev = [x for x in ev if x.get("Campo27") == "ParecerDevolvido" and int(_loads(x.get("Campo31")).get("ciclo") or 0) == ciclo]
  hist = []
  for x in ev:
   if x.get("Campo27") == "ParecerDevolvido":
    dd = _loads(x.get("Campo31"))
    if int(dd.get("ciclo") or 0) != ciclo:
     hist.append({"ciclo": dd.get("ciclo"), "resultado": dd.get("resultado"), "resultado_txt": RESULTADOS.get(dd.get("resultado"), ""),
                  "devolvido_em": x.get("Campo29", ""), "por": x.get("Campo28", ""), "geral": dd.get("geral", "")})
  return {"ciclo": ciclo, "status": "devolvido" if dev else "pendente", "sol": sd, "solicitado_em": s.get("Campo29", ""),
          "solicitado_por": s.get("Campo28", ""), "ras": _loads(ras[-1].get("Campo31")) if ras else {},
          "ras_chave": str(ras[-1].get("Chave") or "") if ras else "",
          "dev": _loads(dev[-1].get("Campo31")) if dev else None, "devolvido_em": dev[-1].get("Campo29", "") if dev else "",
          "historico": hist}

 def _rfq(code):
  if not code:
   return None
  ls = [x for x in _lista(26, code) if str(x.get("Campo27", "")) == code]
  if not ls:
   ls = [x for x in _lista(26, "") if str(x.get("Campo27", "")) == code]
  return ls[0] if ls else None

 def _t1(rc):
  ls = [x for x in _lista(1, rc) if str(x.get("Campo26", "")) == rc]
  ls.sort(key=_k)
  return ls[0] if ls else None

 def _requisitante(q):
  em = str(q.get("Campo52") or "").strip().lower()
  if "@" in em:
   return em
  r1 = _t1(str(q.get("Campo26") or ""))
  em = str((r1 or {}).get("Campo51") or "").strip().lower()
  return em if "@" in em else ""

 def _propostas(rfq, com_anexos=True):
  pac = _pacote(rfq)
  ls = [p for p in _lista(7, pac) if str(p.get("Campo26", "")) in (rfq, pac)]
  if not ls:
   ls = [p for p in _lista(7, "") if str(p.get("Campo26", "")) in (rfq, pac)]
  out_p = []
  for p in sorted(ls, key=_k):
   try:
    v = str(p.get("Campo34") or "").replace(",", ".")
    preco = float(v) if v else float(p.get("Campo1") or 0) / 100.0
   except Exception:
    preco = 0.0
   anx = []
   if com_anexos:
    try:
     ra = requests.post(FILES + "/lista", headers=H, json={"codtable": str(p.get("Chave")), "tables": "TablesMaestro7"}, timeout=20)
     anx = [{"nome": a.get("name"), "url": a.get("urltmp", "")} for a in ((ra.json() or {}).get("root") or [])]
    except Exception:
     anx = []
   out_p.append({"chave": str(p.get("Chave")), "fornecedor": p.get("Campo28", ""), "preco": "%.2f" % preco, "prazo": p.get("Campo29", ""),
                 "condicao": p.get("Campo30", ""), "obs": p.get("Campo31", ""), "status": p.get("Campo33", ""),
                 "moeda": p.get("Campo39", "") or "BRL", "anexos": anx})
  return out_p

 def _anexos_parecer(rc, rfq, ciclo, removidos=None):
  # A API de arquivos do Desk nao tem exclusao: anexo "removido" pelo requisitante fica oculto no Nexo
  # (lista "removidos" do rascunho do ciclo), mas o arquivo continua no registro da RC na Table 1.
  r1 = _t1(rc)
  if not r1:
   return []
  rem = set(removidos or [])
  pre = "PT-%s-c%d-" % (_h(rfq), int(ciclo))
  try:
   ra = requests.post(FILES + "/lista", headers=H, json={"codtable": str(r1.get("Chave")), "tables": "TablesMaestro1"}, timeout=20)
   arqs = (ra.json() or {}).get("root") or []
  except Exception:
   arqs = []
  res = []
  for a in arqs:
   nm = str(a.get("name") or "")
   if not nm.startswith(pre) or nm in rem:
    continue
   partes = nm[len(pre):].split("-", 2)
   if len(partes) == 3 and re.match(r"^u[0-9a-f]{6}$", partes[1]):
    alvo, arq = partes[0], partes[2]
   else:
    alvo, _, arq = nm[len(pre):].partition("-")
   res.append({"id": nm, "alvo": alvo, "nome": arq or nm, "url": a.get("urltmp", ""), "tipo": a.get("type", "")})
  return res

 def _escopo_ok(q):
  if "master" in perfis:
   return True
  if "comprador" not in perfis:
   return False
  cats = set()
  try:
   ev = [x for x in _lista(21, "COMP:", 30) if x.get("Campo27") == "CompradorConfig" and str(x.get("Campo26", "")).startswith("COMP:")]
   ev.sort(key=lambda x: (str(x.get("Campo29", "")), _k(x)))
   por = {}
   for x in ev:
    por[str(x.get("Campo26", ""))] = _loads(x.get("Campo31"))
   for d in por.values():
    if str(d.get("ativo", "S")).upper() == "N" or str(d.get("email", "")).strip().lower() != email:
     continue
    for c in d.get("categorias") or []:
     if isinstance(c, dict) and c.get("categoria"):
      cats.add(str(c.get("categoria")).strip().lower())
  except Exception:
   return True
  if not cats:
   return True
  return str(q.get("Campo38") or "").strip().lower() in cats

 def _esc(s):
  return str(s or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")

 def _link():
  amb = str(b.get("ambiente") or "").strip().lower()
  return ("https://%s.desk.ms" % amb) if re.match(r"^[a-z0-9][a-z0-9-]{1,40}$", amb) else ""

 def _email(para, assunto, titulo, linhas, cta):
  # SMTP da Table 4 (primeira conta). Sem SMTP = "simulado" (fica so o registro na Table 21).
  if not para or "@" not in para:
   return "sem_destinatario"
  try:
   contas = _lista(4, "", 30)
  except Exception:
   contas = []
  if not contas:
   return "simulado"
  smtp = contas[0]
  try:
   import smtplib
   from email.mime.multipart import MIMEMultipart
   from email.mime.text import MIMEText
   srv = str(smtp.get("Campo27") or smtp.get("Campo1") or "")
   porta = int(str(smtp.get("Campo28") or smtp.get("Campo2") or "587") or "587")
   usr = str(smtp.get("Campo29") or smtp.get("Campo3") or "")
   pwd = str(smtp.get("Campo30") or smtp.get("Campo4") or "")
   frm = str(smtp.get("Campo31") or usr)
   if not srv or not usr:
    return "simulado"
   lk = _link()
   corpo = "".join("<p style=\"margin:0 0 12px\">%s</p>" % _esc(x) for x in linhas)
   botao = ("<p style=\"margin:20px 0\"><a href=\"%s\" style=\"background:#0237FF;color:#fff;text-decoration:none;padding:12px 22px;border-radius:10px;font-weight:600\">%s</a></p>"
            "<p style=\"font-size:12px;color:#8B96A8\">Se o botao nao funcionar, copie e cole: %s</p>" % (_esc(lk), _esc(cta), _esc(lk))) if lk else ""
   html = ("<div style=\"background:#EEF2FB;padding:24px;font-family:Arial,sans-serif\"><div style=\"max-width:560px;margin:auto;background:#fff;border-radius:14px;overflow:hidden\">"
           "<div style=\"background:#060E28;color:#fff;padding:18px 24px;font-size:18px;font-weight:700\">Nexo - %s</div><div style=\"padding:24px;color:#060E28;font-size:14px\">%s%s</div></div></div>" % (_esc(titulo), corpo, botao))
   msg = MIMEMultipart("alternative")
   msg["Subject"] = assunto
   msg["From"] = frm
   msg["To"] = para
   msg.attach(MIMEText("\n\n".join(linhas) + (("\n\n" + lk) if lk else ""), "plain", "utf-8"))
   msg.attach(MIMEText(html, "html", "utf-8"))
   s = smtplib.SMTP(srv, porta, timeout=20)
   try:
    s.starttls()
   except Exception:
    pass
   if pwd:
    s.login(usr, pwd)
   s.sendmail(frm, [para], msg.as_string())
   s.quit()
   return "email"
  except Exception:
   return "falha_envio"

 def _limpa_forn(forn, validas):
  res = {}
  if not isinstance(forn, dict):
   return res
  for k, v in list(forn.items())[:40]:
   k = str(k)
   if k not in validas:
    continue
   com = _txt((v or {}).get("comentario") if isinstance(v, dict) else v, MAX_FORN)
   if com:
    res[k] = {"fornecedor": validas[k], "comentario": com}
  return res

 def _dono(rfq):
  # requisitante: so o dono registrado na solicitacao do ciclo atual
  st = _estado(_eventos(rfq))
  if not st or str(st["sol"].get("requisitante_email", "")).strip().lower() != email:
   return None, negar("Voce nao tem acesso a este parecer.")
  return st, None

 op = str(b.get("op") or "").strip().lower()
 rfq = _txt(b.get("chaveRFQ"), 80)
 out = {"ok": "N", "erro": "", "dados_json": ""}
 try:
  # ------------------------------------------------------------ requisitante
  if op == "listar":
   ev = [x for x in _lista(21, "PARECER:") if str(x.get("Campo26", "")).startswith("PARECER:") and str(x.get("Campo27", "")).startswith("Parecer")]
   por = {}
   for x in ev:
    por.setdefault(str(x.get("Campo26", ""))[8:], []).append(x)
   itens = []
   for code, lst in por.items():
    lst.sort(key=lambda x: (str(x.get("Campo29", "")), _k(x)))
    st = _estado(lst)
    if not st or str(st["sol"].get("requisitante_email", "")).strip().lower() != email:
     continue
    itens.append({"rfq": code, "rc": st["sol"].get("rc", ""), "item": st["sol"].get("item", ""), "categoria": st["sol"].get("categoria", ""),
                  "status": st["status"], "ciclo": st["ciclo"], "solicitado_em": st["solicitado_em"], "solicitado_por": st["solicitado_por"],
                  "resultado": (st["dev"] or {}).get("resultado", ""), "resultado_txt": RESULTADOS.get((st["dev"] or {}).get("resultado", ""), ""),
                  "devolvido_em": st["devolvido_em"]})
   pend = [x for x in itens if x["status"] == "pendente"]
   dev = sorted([x for x in itens if x["status"] != "pendente"], key=lambda x: x["devolvido_em"], reverse=True)
   pend.sort(key=lambda x: x["solicitado_em"], reverse=True)
   out["dados_json"] = json.dumps({"pareceres": pend + dev, "pendentes": len(pend)}, ensure_ascii=False)
   out["ok"] = "S"
   return out

  if op in ("abrir", "salvar", "anexar", "devolver", "remover_anexo"):
   st, erro = _dono(rfq)
   if erro:
    return erro
   ciclo = st["ciclo"]
   rc = str(st["sol"].get("rc", ""))
   removidos = [str(x) for x in (st["ras"].get("removidos") or [])][:200]
   if op == "abrir":
    q = _rfq(rfq) or {}
    props = _propostas(rfq)
    conteudo = st["dev"] if st["status"] == "devolvido" else st["ras"]
    out["dados_json"] = json.dumps({
     "rfq": {"rfq": rfq, "rc": rc, "item": q.get("Campo28", "") or st["sol"].get("item", ""), "qtd": q.get("Campo29", ""),
             "unidade": q.get("Campo39", ""), "valor": q.get("Campo31", ""), "categoria": q.get("Campo38", ""),
             "status": q.get("Campo33", ""), "requisitante": q.get("Campo34", ""), "justificativa": q.get("Campo49", "")},
     "parecer": {"ciclo": ciclo, "status": st["status"], "solicitado_em": st["solicitado_em"], "solicitado_por": st["solicitado_por"],
                 "mensagem": st["sol"].get("mensagem", ""), "geral": (conteudo or {}).get("geral", ""), "forn": (conteudo or {}).get("forn", {}),
                 "resultado": (conteudo or {}).get("resultado", ""), "devolvido_em": st["devolvido_em"]},
     "propostas": props, "anexos": _anexos_parecer(rc, rfq, ciclo, removidos), "historico": st["historico"],
     "limites": {"max_mb": 3, "extensoes": list(EXTS), "max_geral": MAX_GERAL, "max_forn": MAX_FORN}}, ensure_ascii=False)
    out["ok"] = "S"
    return out
   if st["status"] != "pendente":
    return negar("Este parecer ja foi devolvido para Compras e nao pode mais ser alterado.")
   if op in ("salvar", "devolver"):
    validas = dict((p["chave"], p["fornecedor"]) for p in _propostas(rfq, com_anexos=False))
    geral = _txt(b.get("geral"), MAX_GERAL)
    forn = _limpa_forn(b.get("forn"), validas)
    if op == "salvar":
     _evento(rfq, "ParecerRascunho", "rascunho", {"ciclo": ciclo, "geral": geral, "forn": forn, "removidos": removidos}, st["ras_chave"])
     out["dados_json"] = json.dumps({"salvo_em": _agora(), "fornecedores_comentados": len(forn)}, ensure_ascii=False)
     out["ok"] = "S"
     return out
    res = str(b.get("resultado") or "").strip().lower()
    if res not in RESULTADOS:
     return negar("Escolha o parecer: aprovado, aprovado com ressalvas ou reprovado.")
    if res != "aprovado" and not geral:
     return negar("Explique no comentario geral o motivo das ressalvas ou da reprovacao.")
    anexos = _anexos_parecer(rc, rfq, ciclo, removidos)
    sol_em = str(st["sol"].get("solicitado_por_email", ""))
    via = _email(sol_em, "[Nexo] Parecer tecnico devolvido: %s" % rfq, "Parecer tecnico devolvido",
                 ["%s devolveu o parecer tecnico da cotacao %s (%s)." % (nome or email, rfq, st["sol"].get("item", "")),
                  "Parecer: %s." % RESULTADOS[res],
                  ("Comentario geral: %s" % geral) if geral else "Sem comentario geral.",
                  "%d fornecedor(es) comentado(s) e %d anexo(s). Veja os detalhes no dossie da cotacao." % (len(forn), len(anexos))],
                 "Abrir o Nexo")
    _evento(rfq, "ParecerDevolvido", "%s | %s" % (RESULTADOS[res], via),
            {"ciclo": ciclo, "resultado": res, "geral": geral, "forn": forn, "anexos": [a["alvo"] + ":" + a["nome"] for a in anexos],
             "removidos": removidos, "por_email": email, "notificacao": via})
    out["dados_json"] = json.dumps({"resultado": res, "resultado_txt": RESULTADOS[res], "notificacao": via}, ensure_ascii=False)
    out["ok"] = "S"
    return out
   if op == "remover_anexo":
    aid = _txt(b.get("id"), 200)
    atuais = _anexos_parecer(rc, rfq, ciclo, removidos)
    alvo_rm = next((a for a in atuais if a["id"] == aid), None)
    if not alvo_rm:
     return negar("Anexo nao encontrado neste parecer.")
    ras = st["ras"] or {}
    _evento(rfq, "ParecerRascunho", "rascunho", {"ciclo": ciclo, "geral": ras.get("geral", ""), "forn": ras.get("forn", {}),
                                                "removidos": removidos + [aid]}, st["ras_chave"])
    out["dados_json"] = json.dumps({"anexos": [a for a in atuais if a["id"] != aid], "removido": alvo_rm["nome"]}, ensure_ascii=False)
    out["ok"] = "S"
    return out
   # anexar
   alvo = _txt(b.get("alvo"), 20) or "GERAL"
   if alvo != "GERAL" and alvo not in [p["chave"] for p in _propostas(rfq, com_anexos=False)]:
    return negar("Fornecedor invalido para esta cotacao.")
   arq = _txt(b.get("nome"), 120)
   ext = arq.rsplit(".", 1)[-1].lower() if "." in arq else ""
   if ext not in EXTS:
    return negar("Tipo de arquivo nao aceito. Use: " + ", ".join(EXTS) + ".")
   b64 = str(b.get("base64") or "")
   if "," in b64[:100] and b64.startswith("data:"):
    b64 = b64.split(",", 1)[1]
   if not b64 or len(b64) > 4200000:
    return negar("Arquivo vazio ou maior que 3 MB.")
   try:
    tam = len(base64.b64decode(b64, validate=False))
   except Exception:
    return negar("Arquivo invalido.")
   if tam <= 0 or tam > MAX_BYTES:
    return negar("Arquivo vazio ou maior que 3 MB.")
   r1 = _t1(rc)
   if not r1:
    return negar("Requisicao de origem nao encontrada para guardar o anexo.")
   try:
    import unicodedata
    arq_ascii = unicodedata.normalize("NFKD", arq).encode("ascii", "ignore").decode("ascii")
   except Exception:
    arq_ascii = arq
   base_nm = re.sub(r"[^A-Za-z0-9._ -]", "_", arq_ascii.rsplit(".", 1)[0])[:50].strip() or "arquivo"
   try:
    import uuid
    uid = "u" + uuid.uuid4().hex[:6]
   except Exception:
    uid = "u" + hashlib.sha1(str(time.time()).encode()).hexdigest()[:6]
   nm = "PT-%s-c%d-%s-%s-%s.%s" % (_h(rfq), int(ciclo), alvo, uid, base_nm, ext)
   tipo = _txt(b.get("tipo"), 100) or "application/octet-stream"
   rf = requests.put(FILES + "/enviar", headers=H, json={"codtable": str(r1.get("Chave")), "tables": "TablesMaestro1", "base64": b64, "type": tipo, "name": nm}, timeout=90)
   if rf.status_code != 200:
    return negar("Nao foi possivel enviar o arquivo (%s)." % rf.status_code)
   out["dados_json"] = json.dumps({"anexos": _anexos_parecer(rc, rfq, ciclo, removidos), "bytes": tam}, ensure_ascii=False)
   out["ok"] = "S"
   return out

  # ------------------------------------------------------------ compras
  if op in ("solicitar", "consultar"):
   if not (perfis & set(["master", "comprador"])):
    return negar("Voce nao tem permissao para esta acao.")
   q = _rfq(rfq)
   if not q or not _escopo_ok(q):
    return negar("RFQ nao encontrada")
   st = _estado(_eventos(rfq))
   if op == "consultar":
    dados = {"existe": bool(st)}
    if st:
     dados.update({"ciclo": st["ciclo"], "status": st["status"], "solicitado_em": st["solicitado_em"], "solicitado_por": st["solicitado_por"],
                   "requisitante_email": st["sol"].get("requisitante_email", ""), "requisitante_nome": st["sol"].get("requisitante_nome", ""),
                   "mensagem": st["sol"].get("mensagem", ""), "historico": st["historico"]})
     if st["status"] == "devolvido":
      dv = st["dev"] or {}
      dados.update({"resultado": dv.get("resultado", ""), "resultado_txt": RESULTADOS.get(dv.get("resultado", ""), ""), "geral": dv.get("geral", ""),
                    "forn": dv.get("forn", {}), "devolvido_em": st["devolvido_em"], "notificacao": dv.get("notificacao", ""),
                    "anexos": _anexos_parecer(str(st["sol"].get("rc", "")), rfq, st["ciclo"], dv.get("removidos") or (st["ras"] or {}).get("removidos"))})
    out["dados_json"] = json.dumps(dados, ensure_ascii=False)
    out["ok"] = "S"
    return out
   # solicitar
   if st and st["status"] == "pendente":
    out["dados_json"] = json.dumps({"ja_pendente": "S", "ciclo": st["ciclo"], "solicitado_em": st["solicitado_em"],
                                    "requisitante_email": st["sol"].get("requisitante_email", "")}, ensure_ascii=False)
    out["ok"] = "S"
    return out
   req_em = _requisitante(q)
   if not req_em:
    return negar("Nao encontrei o e-mail do requisitante desta RFQ.")
   props = _propostas(rfq, com_anexos=False)
   if not props:
    return negar("Ainda nao ha propostas nesta cotacao para o requisitante avaliar.")
   ciclo = (st["ciclo"] + 1) if st else 1
   msg = _txt(b.get("mensagem"), MAX_MSG)
   via = _email(req_em, "[Nexo] Parecer tecnico solicitado: %s" % rfq, "Parecer tecnico solicitado",
                ["%s pediu o seu parecer tecnico sobre as propostas da cotacao %s (%s)." % (nome or email, rfq, q.get("Campo28", "")),
                 ("Mensagem de Compras: %s" % msg) if msg else "Avalie cada fornecedor, anexe laudos ou especificacoes se precisar e devolva para Compras.",
                 "No Nexo, abra Requisicoes > Parecer tecnico (ou Minhas requisicoes)."],
                "Abrir o Nexo")
   _evento(rfq, "ParecerSolicitado", "solicitado | %s" % via,
           {"ciclo": ciclo, "rfq": rfq, "rc": str(q.get("Campo26", "")), "item": q.get("Campo28", ""), "categoria": q.get("Campo38", ""),
            "requisitante_email": req_em, "requisitante_nome": q.get("Campo34", ""), "solicitado_por_email": email,
            "mensagem": msg, "propostas": len(props), "notificacao": via})
   out["dados_json"] = json.dumps({"ja_pendente": "N", "ciclo": ciclo, "requisitante_email": req_em, "notificacao": via}, ensure_ascii=False)
   out["ok"] = "S"
   return out

  return negar("Operacao invalida.")
 except Exception as e:
  out["ok"] = "N"
  out["erro"] = str(e)[:200]
  return out
resultado = logica(memoria)
