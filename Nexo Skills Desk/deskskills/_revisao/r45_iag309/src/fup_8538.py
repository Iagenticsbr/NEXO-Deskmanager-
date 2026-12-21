# -*- coding: utf-8 -*-
"""IAG-309: patch do PARSE_FUPAuto (RFQ - Operacoes de Cotacao, 8495 / hmg 8538), chamado pelo CRON_FUP_RFQ todo dia as 08:00.
Acrescenta, num trecho isolado, o lembrete do parecer tecnico: pedido pendente e vencido -> 1 lembrete por dia util ao
requisitante (SMTP da Table 4, ou "simulado"), registrado como ParecerLembrete na Table 21. Uma falha aqui nunca derruba
o FUP dos fornecedores (try proprio; resultado em out["pareceres_lembrados"])."""

MARCA = "# IAG-309 lembrete do parecer tecnico"

FUNC = r'''
 # IAG-309 lembrete do parecer tecnico (pendente e vencido): 1x por dia util ao requisitante
 def _iag309_lembrete(H):
  import requests, json, datetime, time, re
  T21 = "https://api.desk.ms/TablesMaestro21"
  def _lst(tid, q):
   try:
    r = requests.post("https://api.desk.ms/TablesMaestro%d/lista" % tid, headers=H, json={"Pesquisa": q, "Ativo": "1"}, timeout=40)
    return (r.json() or {}).get("root") or []
   except Exception:
    return []
  def _ld(s):
   try:
    v = json.loads(s or "{}")
    return v if isinstance(v, dict) else {}
   except Exception:
    return {}
  def _k(x):
   try:
    return int(x.get("Chave") or 0)
   except Exception:
    return 0
  try:
   off = int(time.localtime().tm_gmtoff or 0)
  except Exception:
   off = 0
  hoje = (datetime.datetime.utcfromtimestamp(time.time()) - datetime.timedelta(hours=3)).date()
  if hoje.weekday() >= 5:
   return "fim de semana: nenhum lembrete"
  def _data(ts):
   s = str(ts or "")
   try:
    return (datetime.datetime.strptime(s[:19], "%Y-%m-%d %H:%M:%S") - datetime.timedelta(seconds=off) - datetime.timedelta(hours=3)).date()
   except Exception:
    try:
     return datetime.datetime.strptime(s[:10], "%Y-%m-%d").date()
    except Exception:
     return None
  def _uteis(d, n):
   n = int(n)
   while n > 0:
    d = d + datetime.timedelta(days=1)
    if d.weekday() < 5:
     n -= 1
   return d
  padrao = 3
  try:
   cf = [x for x in _lst(21, "CFG:parecer_prazo_dias") if x.get("Campo27") == "ConfigNexo" and str(x.get("Campo26", "")) == "CFG:parecer_prazo_dias"]
   cf.sort(key=lambda x: (str(x.get("Campo29", "")), _k(x)))
   if cf:
    padrao = max(1, min(30, int(_ld(cf[-1].get("Campo31")).get("valor") or 3)))
  except Exception:
   padrao = 3
  ev = [x for x in _lst(21, "PARECER:") if str(x.get("Campo26", "")).startswith("PARECER:") and str(x.get("Campo27", "")).startswith("Parecer")]
  por = {}
  for x in ev:
   por.setdefault(str(x.get("Campo26", ""))[8:], []).append(x)
  smtp = None
  try:
   contas = _lst(4, "")
   smtp = next((c for c in contas if str(c.get("Campo26") or "").strip() == "RC_SMTP"), contas[0] if contas else None)
  except Exception:
   smtp = None
  def _mail(para, assunto, linhas, link):
   if not smtp or not para or "@" not in para:
    return "simulado" if para else "sem_destinatario"
   try:
    import smtplib
    from email.mime.multipart import MIMEMultipart
    from email.mime.text import MIMEText
    srv = str(smtp.get("Campo27") or "").strip()
    usr = str(smtp.get("Campo29") or "").strip()
    pwd = str(smtp.get("Campo28") or "")
    frm = str(smtp.get("Campo30") or "").strip() or usr
    if "@" not in frm and "@" in usr:
     frm = ("%s <%s>" % (frm, usr)) if frm else usr
    try:
     porta = int(str(smtp.get("Campo1") or "587").strip() or "587")
    except Exception:
     porta = 587
    if not srv or not usr:
     return "simulado"
    def e(s):
     return str(s or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")
    corpo = "".join("<p style=\"margin:0 0 12px\">%s</p>" % e(x) for x in linhas)
    botao = ("<p style=\"margin:20px 0\"><a href=\"%s\" style=\"background:#0237FF;color:#fff;text-decoration:none;padding:12px 22px;border-radius:10px;font-weight:600\">Abrir o Nexo</a></p>"
             "<p style=\"font-size:12px;color:#8B96A8\">Se o botao nao funcionar, copie e cole: %s</p>" % (e(link), e(link))) if link else ""
    html = ("<div style=\"background:#EEF2FB;padding:24px;font-family:Arial,sans-serif\"><div style=\"max-width:560px;margin:auto;background:#fff;border-radius:14px;overflow:hidden\">"
            "<div style=\"background:#060E28;color:#fff;padding:18px 24px;font-size:18px;font-weight:700\">Nexo - Lembrete de parecer tecnico</div>"
            "<div style=\"padding:24px;color:#060E28;font-size:14px\">%s%s</div></div></div>" % (corpo, botao))
    msg = MIMEMultipart("alternative")
    msg["Subject"] = assunto
    msg["From"] = frm
    msg["To"] = para
    msg.attach(MIMEText("\n\n".join(linhas) + (("\n\n" + link) if link else ""), "plain", "utf-8"))
    msg.attach(MIMEText(html, "html", "utf-8"))
    s = smtplib.SMTP(srv, porta, timeout=20)
    try:
     s.starttls()
    except Exception:
     pass
    if pwd:
     s.login(usr, pwd)
    s.sendmail(usr if "@" in usr else frm, [para], msg.as_string())
    s.quit()
    return "email"
   except Exception:
    return "falha_envio"
  feitos = []
  for code, lst in por.items():
   if len(feitos) >= 50:
    break
   lst.sort(key=lambda x: (str(x.get("Campo29", "")), _k(x)))
   sol = [x for x in lst if x.get("Campo27") == "ParecerSolicitado"]
   if not sol:
    continue
   s0 = sol[-1]
   sd = _ld(s0.get("Campo31"))
   ciclo = int(sd.get("ciclo") or 1)
   if any(x.get("Campo27") == "ParecerDevolvido" and int(_ld(x.get("Campo31")).get("ciclo") or 0) == ciclo for x in lst):
    continue
   ve = str(sd.get("vence_em") or "")[:10]
   try:
    dve = datetime.datetime.strptime(ve, "%Y-%m-%d").date()
   except Exception:
    try:
     pz = int(sd.get("prazo_dias")) if str(sd.get("prazo_dias", "")).strip() != "" else padrao
    except Exception:
     pz = padrao
    dve = _uteis(_data(s0.get("Campo29", "")) or hoje, pz)
   if hoje < dve:
    continue
   hoje_txt = hoje.strftime("%Y-%m-%d")
   if any(x.get("Campo27") == "ParecerLembrete" and int(_ld(x.get("Campo31")).get("ciclo") or 0) == ciclo and str(_ld(x.get("Campo31")).get("data")) == hoje_txt for x in lst):
    continue
   try:
    q = [x for x in _lst(26, code) if str(x.get("Campo27", "")) == code]
    if q and str(q[0].get("Campo33", "")).strip().lower().startswith("cotacao aprovada"):
     continue
   except Exception:
    pass
   atraso = 0
   d = dve
   while d < hoje:
    d = d + datetime.timedelta(days=1)
    if d.weekday() < 5:
     atraso += 1
   para = str(sd.get("requisitante_email") or "").strip().lower()
   amb = str(sd.get("ambiente") or "").strip().lower()
   link = ("https://%s.desk.ms" % amb) if re.match(r"^[a-z0-9][a-z0-9-]{1,40}$", amb) else ""
   via = _mail(para, "[Nexo] Lembrete: parecer tecnico pendente - %s" % code,
               ["O parecer tecnico da cotacao %s (%s) pedido por %s ainda nao foi devolvido para Compras." % (code, sd.get("item", ""), s0.get("Campo28", "") or "Compras"),
                ("O prazo venceu em %s (%d dia(s) util(eis) de atraso)." % (dve.strftime("%d/%m/%Y"), atraso)) if atraso else ("O prazo vence hoje, %s." % dve.strftime("%d/%m/%Y")),
                "No Nexo, abra Requisicoes > Parecer tecnico (ou Minhas requisicoes) para responder."], link)
   try:
    r = requests.put(T21, headers=H, json={"TTableMaestro": {"Chave": "", "Campo26": "PARECER:" + code, "Campo27": "ParecerLembrete",
                     "Campo28": "Rotina 08:00", "Campo29": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                     "Campo30": ("lembrete %s | %s" % (hoje.strftime("%d/%m/%Y"), via))[:200],
                     "Campo31": json.dumps({"ciclo": ciclo, "data": hoje_txt, "vence_em": dve.strftime("%Y-%m-%d"), "dias_atraso": atraso,
                                            "via": via, "para": para}, ensure_ascii=False)}}, timeout=30)
    feitos.append(code + ":" + (via if r.status_code == 200 else "falha_registro"))
   except Exception as e2:
    feitos.append(code + ":erro " + str(e2)[:40])
  return ("%d lembrete(s)" % len(feitos)) + ((": " + "; ".join(feitos))[:300] if feitos else "")
'''

CALL = r'''
 # IAG-309 lembrete do parecer tecnico (isolado: nao afeta o FUP dos fornecedores)
 try:
  out["pareceres_lembrados"] = _iag309_lembrete(H)
 except Exception as _e309:
  out["pareceres_lembrados"] = "erro: " + str(_e309)[:120]
'''

ANCORA_FUNC = "\n import requests, json, datetime\n H = _api(memoria)\n"
ANCORA_CALL = "\n return out\nresultado = logica(memoria)"


def patch(src):
    assert MARCA not in src, "IAG-309 ja aplicado no FUPAuto"
    assert src.count(ANCORA_FUNC) == 1, "ancora da funcao mudou"
    assert src.count(ANCORA_CALL) == 1, "ancora do retorno mudou"
    src = src.replace(ANCORA_FUNC, FUNC + ANCORA_FUNC)
    return src.replace(ANCORA_CALL, CALL + ANCORA_CALL)
