"""IAG-177 — Notificar vencedores e perdedores automaticamente. Maestro 8495, acao NotificarResultado.

Dispara SO depois da aprovacao da selecao (evento APROVSEL:<pacote> == SelecaoAprovada, ou OC ja gerada).
Templates padrao:
 - Vencedor: linhas/quantidades ganhas + orientacao de aguardar a OC.
 - Vencedor parcial: so as linhas ganhas.
 - Nao selecionado: agradecimento, SEM expor precos dos concorrentes (nem o preco vencedor).
Usa o SMTP do snapshot da RFQ (Table25 -> Table4). Inclui o bloco de resposta direta (IAG-180).
Idempotente: registra RESULTADO:<pacote> por fornecedor na Table10 (FUP) e NAO reenvia. Cada fornecedor
convidado recebe EXATAMENTE 1 e-mail. Nenhum e-mail de perdedor contem preco.
Modo simulacao (simular='S' OU sem SMTP valido): monta/valida conteudo e registra, sem enviar (envio='SIMULADO').
Padrao: 1a linha '#python,resultado!'; tudo aninhado em logica(memoria); 1 espaco de indentacao.
"""

HELPERS = r'''
 def _api(memoria):
  t = memoria.get("PARSE_Authorization", {}).get("Authorization", "")
  return {"Authorization": t, "Content-Type": "application/json"}
 def _rows(H, tid, q=""):
  import requests
  r = requests.post("https://api.desk.ms/TablesMaestro%d/lista" % tid, headers=H, json={"Pesquisa": q, "Ativo": "1"}, timeout=30)
  try:
   return (r.json() or {}).get("root") or []
  except Exception:
   return []
 def _put(H, tid, row):
  import requests
  return requests.put("https://api.desk.ms/TablesMaestro%d" % tid, headers=H, json={"TTableMaestro": row}, timeout=30)
 def _pacote(rfq):
  import re as _re
  m = _re.match(r"^(RFQ-.+)-(\d{2})$", str(rfq or ""))
  return m.group(1) if m else str(rfq or "")
 def _int(v, d=0):
  try:
   return int(float(str(v).replace(",", ".")))
  except Exception:
   return d
 def _linhas_pacote(H, pacote):
  rows = [x for x in _rows(H, 26, pacote) if str(x.get("Campo27", "")).startswith(pacote + "-") or str(x.get("Campo27", "")) == pacote]
  rows.sort(key=lambda x: str(x.get("Campo27", "")))
  return rows
 def _convs_pacote(H, pacote):
  out = []
  for x in _rows(H, 6, pacote):
   c26 = str(x.get("Campo26", ""))
   if c26 == pacote or c26.startswith(pacote + "-"):
    out.append(x)
  return out
 def _snap(H, pacote):
  import json as _j
  try:
   for _s in _rows(H, 25):
    c26 = str(_s.get("Campo26", ""))
    if c26 == pacote or c26.startswith(pacote):
     return _j.loads(_s.get("Campo27") or "{}")
  except Exception:
   pass
  return {}
 def _smtp(H, email_envio):
  rows = _rows(H, 4)
  alvo = rows[0] if rows else {}
  idu = str(email_envio or "").strip()
  for x in rows:
   if idu and str(x.get("Campo26") or "").strip() == idu:
    alvo = x
    break
  return {"host": alvo.get("Campo27", ""), "senha": alvo.get("Campo28", ""), "user": alvo.get("Campo29", ""),
   "from": alvo.get("Campo30", ""), "porta": str(alvo.get("Campo1", "") or "587")}
 def _sel(H, pacote):
  import json as _j
  chave = "SELECAO:" + pacote
  evs = [x for x in _rows(H, 21, chave) if str(x.get("Campo26")) == chave and str(x.get("Campo27")) == "SelecaoConcluida"]
  evs.sort(key=lambda x: (str(x.get("Campo29", "")), _int(x.get("Chave"), 0)))
  if not evs:
   return None
  try:
   return _j.loads(evs[-1].get("Campo31") or "{}")
  except Exception:
   return None
 def _aprovado(H, pacote):
  chave = "APROVSEL:" + pacote
  evs = [x for x in _rows(H, 21, chave) if str(x.get("Campo26")) == chave]
  evs.sort(key=lambda x: (str(x.get("Campo29", "")), _int(x.get("Chave"), 0)))
  return bool(evs) and str(evs[-1].get("Campo27")) == "SelecaoAprovada"
 def _ja_notificados(H, pacote):
  import json as _j
  chave = "RESULTADO:" + pacote
  evs = [x for x in _rows(H, 10, chave) if str(x.get("Campo26")) == chave and str(x.get("Campo27")) == "ResultadoNotificado"]
  env = set()
  for e in evs:
   try:
    d = _j.loads(e.get("Campo31") or "{}")
    for f in (d.get("fornecedores") or []):
     env.add(str(f).strip().lower())
   except Exception:
    pass
  return env
'''

NOTIFICAR = "#python,resultado!\ndef logica(memoria):" + HELPERS + r'''
 import json, datetime, smtplib, html as htmlmod
 from email.mime.text import MIMEText
 from email.mime.multipart import MIMEMultipart
 b = memoria.get("BEGIN_init", {})
 H = _api(memoria)
 out = {"ok": "N", "erro": "", "enviados": 0, "ja_notificados": 0, "modo": "", "detalhe_json": "[]"}
 try:
  rfq = str(b.get("chaveRFQ", "") or b.get("pacote", "")).strip()
  if not rfq:
   out["erro"] = "chaveRFQ obrigatoria"
   return out
  pacote = _pacote(rfq)
  simular = str(b.get("simular", "")).strip().upper() == "S"
  sel = _sel(H, pacote)
  if not sel or not sel.get("linhas"):
   out["erro"] = "Nao ha selecao concluida para este pacote."
   return out
  # dispara SO depois da aprovacao (SelecaoAprovada) OU se ja ha OC gerada
  tem_oc = bool([o for o in _rows(H, 11) if str(o.get("Campo27", "")).startswith(pacote) or str(o.get("Campo28", "")).startswith(pacote)])
  if not (_aprovado(H, pacote) or tem_oc):
   out["erro"] = "A selecao ainda nao foi aprovada. A notificacao so dispara apos a aprovacao."
   out["aprovacao_pendente"] = "S"
   return out
  linhas_rfq = _linhas_pacote(H, pacote)
  item_por_cod = {str(q.get("Campo27", "")): q.get("Campo28", "") for q in linhas_rfq}
  convs = _convs_pacote(H, pacote)
  # fornecedores convidados (nome -> email), 1 entrada por nome
  conv_por_nome = {}
  for c in convs:
   nm = str(c.get("Campo31", "")).strip()
   if nm and nm not in conv_por_nome:
    conv_por_nome[nm] = str(c.get("Campo32", "")).strip()
  # ganhos por fornecedor (linhas/quantidades) a partir da selecao
  ganhos = {}
  for ln in sel["linhas"]:
   cod = str(ln.get("codigo", ""))
   for d in (ln.get("divisoes") or []):
    fn = str(d.get("fornecedor", "")).strip()
    if not fn:
     continue
    ganhos.setdefault(fn, []).append({"item": item_por_cod.get(cod, cod), "linha": cod, "qtd": _int(d.get("qtd"), 0)})
  # universo = convidados UNIAO vencedores (garante 1 e-mail por convidado + por vencedor)
  universo = {}
  for nm, em in conv_por_nome.items():
   universo[nm] = em
  for nm in ganhos:
   if nm not in universo:
    universo[nm] = ""
  snap = _snap(H, pacote)
  s = _smtp(H, snap.get("email_envio", ""))
  tem_smtp = bool(s["host"] and s["user"] and s["senha"])
  modo = "SIMULADO" if (simular or not tem_smtp) else "ENVIADO"
  out["modo"] = modo
  ja = _ja_notificados(H, pacote)
  REPLY = "Para falar com o comprador, basta responder a este e-mail."
  enviados_agora = []
  detalhe = []
  for nm in sorted(universo.keys()):
   nmk = nm.strip().lower()
   destino = universo[nm]
   if nmk in ja:
    out["ja_notificados"] += 1
    detalhe.append({"fornecedor": nm, "status": "ja_notificado"})
    continue
   venceu = nm in ganhos and sum(x["qtd"] for x in ganhos[nm]) > 0
   total_linhas = len(linhas_rfq)
   linhas_ganhas = len(ganhos.get(nm, []))
   parcial = venceu and linhas_ganhas < total_linhas
   if venceu:
    itens_tx = "".join("<tr><td style='padding:6px 10px;border-bottom:1px solid #eee;'>%s</td><td style='padding:6px 10px;border-bottom:1px solid #eee;'>%d</td></tr>" % (htmlmod.escape(str(x["item"])), x["qtd"]) for x in ganhos[nm])
    titulo = "Resultado da cotacao — voce foi selecionado"
    intro = ("Parabens! Sua proposta foi selecionada" + (" para parte dos itens" if parcial else "") + " nesta cotacao.")
    corpo = ("<!DOCTYPE html><html><body style='margin:0;background:#EEF2FB;font-family:Arial,sans-serif;padding:22px;'>"
     "<div style='max-width:600px;margin:auto;background:#fff;border-radius:12px;overflow:hidden;'>"
     "<div style='background:#060E28;padding:18px 26px;'><h2 style='color:#fff;margin:0;font-size:18px;'>" + titulo + "</h2>"
     "<p style='color:#0062FF;margin:4px 0 0;font-size:12px;'><b>Central de Compras - Nexo</b></p></div>"
     "<div style='padding:22px 26px;color:#333;font-size:14px;'><p>Ola, <b>" + htmlmod.escape(nm) + "</b>!</p>"
     "<p>" + intro + "</p>"
     "<p><b>Itens e quantidades ganhos:</b></p>"
     "<table style='width:100%;border-collapse:collapse;background:#F7F9FD;border-radius:8px;'>"
     "<tr style='font-weight:bold;background:#E4EAF7;'><td style='padding:6px 10px;'>Item</td><td style='padding:6px 10px;'>Quantidade</td></tr>"
     + itens_tx + "</table>"
     "<p style='margin-top:14px;'>Aguarde o recebimento da <b>Ordem de Compra (OC)</b> com os detalhes finais. Nenhuma acao e necessaria agora.</p>"
     "<p style='margin-top:16px;padding:12px 14px;background:#F7F9FE;border-radius:8px;font-size:13px;'>" + REPLY + "</p>"
     "</div></div></body></html>")
    tipo = "vencedor_parcial" if parcial else "vencedor"
   else:
    titulo = "Resultado da cotacao — agradecimento"
    corpo = ("<!DOCTYPE html><html><body style='margin:0;background:#EEF2FB;font-family:Arial,sans-serif;padding:22px;'>"
     "<div style='max-width:600px;margin:auto;background:#fff;border-radius:12px;overflow:hidden;'>"
     "<div style='background:#060E28;padding:18px 26px;'><h2 style='color:#fff;margin:0;font-size:18px;'>" + titulo + "</h2>"
     "<p style='color:#0062FF;margin:4px 0 0;font-size:12px;'><b>Central de Compras - Nexo</b></p></div>"
     "<div style='padding:22px 26px;color:#333;font-size:14px;'><p>Ola, <b>" + htmlmod.escape(nm) + "</b>!</p>"
     "<p>Agradecemos muito a sua participacao nesta cotacao. Desta vez a sua proposta nao foi selecionada.</p>"
     "<p>Valorizamos a parceria e esperamos contar com voce nas proximas oportunidades.</p>"
     "<p style='margin-top:16px;padding:12px 14px;background:#F7F9FE;border-radius:8px;font-size:13px;'>" + REPLY + "</p>"
     "</div></div></body></html>")
    tipo = "nao_selecionado"
   assunto = "[rfq-" + pacote + "] " + ("Voce foi selecionado" if venceu else "Resultado da cotacao")
   envio_status = modo
   erro_envio = ""
   if modo == "ENVIADO" and destino:
    try:
     msg = MIMEMultipart("alternative")
     msg["Subject"] = assunto
     msg["From"] = s["from"] or s["user"]
     msg["To"] = destino
     msg["Reply-To"] = s["from"] or s["user"]
     msg.attach(MIMEText(corpo, "html", "utf-8"))
     porta = _int(s["porta"], 587)
     if porta == 465:
      srv = smtplib.SMTP_SSL(s["host"], porta, timeout=30)
     else:
      srv = smtplib.SMTP(s["host"], porta, timeout=30)
      srv.starttls()
     srv.login(s["user"], s["senha"])
     srv.sendmail(s["from"] or s["user"], [destino], msg.as_string())
     srv.quit()
    except Exception as e:
     envio_status = "ERRO"
     erro_envio = str(e)[:120]
   elif modo == "ENVIADO" and not destino:
    envio_status = "SEM_EMAIL"
   # validacao de conteudo: e-mail de perdedor NAO pode conter preco
   contem_preco = ("R$" in corpo) or ("preco" in corpo.lower())
   if tipo == "nao_selecionado" and contem_preco:
    envio_status = "BLOQUEADO_PRECO"
    erro_envio = "e-mail de perdedor continha preco (abortado)"
   detalhe.append({"fornecedor": nm, "email": destino, "tipo": tipo, "status": envio_status,
    "linhas_ganhas": linhas_ganhas, "erro": erro_envio})
   if envio_status in ("ENVIADO", "SIMULADO", "SEM_EMAIL"):
    enviados_agora.append(nm)
  # idempotencia: registra os notificados agora (1 evento com a lista)
  if enviados_agora:
   agora = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
   _put(H, 10, {"Chave": "", "Campo26": "RESULTADO:" + pacote, "Campo27": "ResultadoNotificado",
    "Campo28": str(b.get("autor", "") or b.get("por", "") or "Sistema"), "Campo29": "resultado", "Campo30": modo,
    "Campo31": json.dumps({"pacote": pacote, "fornecedores": enviados_agora, "modo": modo, "data": agora}, ensure_ascii=False)})
   out["enviados"] = len(enviados_agora)
  out["detalhe_json"] = json.dumps(detalhe, ensure_ascii=False)
  out["ok"] = "S"
 except Exception as e:
  out["erro"] = str(e)[:200]
 return out
resultado = logica(memoria)'''


if __name__ == "__main__":
    compile(NOTIFICAR.split("\n", 1)[1], "<NotificarResultado>", "exec")
    print("compile OK: NotificarResultado %d bytes" % len(NOTIFICAR))
