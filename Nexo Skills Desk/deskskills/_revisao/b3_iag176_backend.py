"""IAG-176 — Aprovacao da selecao por alcada de VALOR. Maestro 8784.

Config (ConfigNexo CFG:alcada_compra, JSON lista de faixas) + 5 acoes novas no 8784:
 - SalvarAlcadaCompra (master): grava as faixas {empresa, min, max, aprovador|papel, nome}.
 - ListarAlcadaCompra (qualquer): le as faixas + lista de aprovadores (perfis gestor/master) p/ a tela.
 - SugerirAprovadorSelecao (qualquer): dado o pacote, calcula o total da selecao concluida e devolve a faixa
   e o aprovador sugerido; indica se o proprio comprador esta abaixo da faixa.
 - SolicitarAprovacaoSelecao (qualquer): registra o pedido de aprovacao (evento APROVSEL:<pacote>) com o
   aprovador indicado pelo comprador DENTRO da faixa; impede o comprador de indicar a si mesmo.
 - DecidirAprovacaoSelecao (qualquer): o aprovador aprova/reprova com motivo; impede auto-aprovacao
   (quem solicitou != quem aprova); registra na trilha (Table 10) e na cadeia (evento consultado por CadeiaAprovacaoRC).
 - ListarSelecoesParaAprovar (qualquer): selecoes 'em aprovacao' em que o usuario logado e o aprovador designado,
   para a secao 'Selecoes para aprovar' em Minhas aprovacoes.

Eventos Table 21 (sem alterar schema):
 - CFG:alcada_compra  acao ConfigNexo  Campo31 = {"faixas":[...]}  (ultimo vale)
 - APROVSEL:<pacote>  acoes: AprovacaoSelecaoSolicitada / SelecaoAprovada / SelecaoReprovada
   Campo28 autor, Campo29 data, Campo30 motivo, Campo31 JSON {pacote,total,faixa,aprovador,aprovador_email,solicitante,solicitante_email,...}

O guard preenche b["_email"], b["_nome"], b["_alias"], b["_perfis"], b["por"].
Tudo aninhado em logica(memoria); indentacao de 1 espaco.
"""

GUARD = r'''def _nx_guard(memoria, nivel):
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
  if nivel != "qualquer" and nivel not in perfis:
   return negar("Voce nao tem permissao para esta acao.")
  b["por"] = str(d.get("n", "")).strip()[:80]
  b["_email"] = email
  b["_nome"] = str(d.get("n", "")).strip()
  b["_alias"] = alias
  b["_perfis"] = sorted(perfis)
  return True
'''

# Helpers compartilhados (aninhados), apos o guard
HELP = r'''
 import requests, json as _j, datetime
 b = memoria.get("BEGIN_init", {})
 token = memoria.get("PARSE_Authorization", {}).get("Authorization", "")
 H = {"Authorization": token, "Content-Type": "application/json"}
 T21 = "https://api.desk.ms/TablesMaestro21"
 def _norm(s):
  return str(s or "").strip().lower()
 def _rows(tid, q=""):
  r = requests.post("https://api.desk.ms/TablesMaestro%d/lista" % tid, headers=H, json={"Pesquisa": q, "Ativo": "1"}, timeout=40)
  try:
   return (r.json() or {}).get("root") or []
  except Exception:
   return []
 def _put21(row):
  return requests.put(T21, headers=H, json={"TTableMaestro": row}, timeout=30)
 def _flt(v, d=0.0):
  try:
   return float(str(v).replace(".", "").replace(",", ".")) if ("," in str(v) and "." in str(v)) else float(str(v).replace(",", "."))
  except Exception:
   return d
 def _pacote(rfq):
  import re as _re
  m = _re.match(r"^(RFQ-.+)-(\d{2})$", str(rfq or ""))
  return m.group(1) if m else str(rfq or "")
 def _faixas():
  r = requests.post(T21 + "/lista", headers=H, json={"Pesquisa": "CFG:alcada_compra", "Ativo": "1"}, timeout=40)
  ev = [x for x in ((r.json() or {}).get("root") or []) if x.get("Campo27") == "ConfigNexo" and str(x.get("Campo26", "")) == "CFG:alcada_compra"]
  ev.sort(key=lambda x: (str(x.get("Campo29", "")), int(x.get("Chave") or 0)))
  if not ev:
   return []
  try:
   d = _j.loads(ev[-1].get("Campo31") or "{}")
   fx = d.get("faixas") or []
  except Exception:
   fx = []
  norm = []
  for f in fx:
   try:
    norm.append({"empresa": str(f.get("empresa", "")).strip(), "min": float(f.get("min", 0) or 0),
     "max": (float(f.get("max")) if str(f.get("max", "")).strip() not in ("", "None") else None),
     "aprovador": str(f.get("aprovador", "")).strip(), "aprovador_email": str(f.get("aprovador_email", "")).strip().lower(),
     "papel": str(f.get("papel", "")).strip()})
   except Exception:
    pass
  norm.sort(key=lambda x: x["min"])
  return norm
 def _faixa_do_total(faixas, total, empresa=""):
  cand = None
  for f in faixas:
   if empresa and f.get("empresa") and _norm(f["empresa"]) != _norm(empresa):
    continue
   lo = f.get("min") or 0
   hi = f.get("max")
   if total >= lo and (hi is None or total <= hi):
    if cand is None or f["min"] > cand["min"]:
     cand = f
  return cand
 def _aprovadores():
  r = requests.post(T21 + "/lista", headers=H, json={"Pesquisa": "PERFIL:", "Ativo": "1"}, timeout=40)
  linhas = [x for x in ((r.json() or {}).get("root") or []) if x.get("Campo27") == "PerfilAcesso" and str(x.get("Campo26", "")).startswith("PERFIL:")]
  linhas.sort(key=lambda x: (str(x.get("Campo29", "")), int(x.get("Chave") or 0)))
  por = {}
  for x in linhas:
   try:
    dd = _j.loads(x.get("Campo31") or "{}")
   except Exception:
    dd = {}
   em = str(x.get("Campo26", ""))[7:].strip().lower()
   if str(dd.get("ativo", "S")).upper() == "N":
    por.pop(em, None)
    continue
   pf = [p for p in (dd.get("perfis") or []) if p in ("gestor", "master", "superaprovador")]
   if pf:
    por[em] = {"email": em, "nome": dd.get("alias") or dd.get("nome", "") or em, "perfis": pf}
  mstr = memoria.get("PARSE_Config28", {}).get("nx_masters", "")
  for em in [x.strip().lower() for x in str(mstr).split(",") if x.strip()]:
   if em not in por:
    por[em] = {"email": em, "nome": em, "perfis": ["master"]}
  return list(por.values())
 def _sel(pacote):
  chave = "SELECAO:" + pacote
  evs = [x for x in _rows(21, chave) if str(x.get("Campo26")) == chave and str(x.get("Campo27")) in ("SelecaoSalva", "SelecaoConcluida")]
  evs.sort(key=lambda x: (str(x.get("Campo29", "")), int(x.get("Chave") or 0)))
  if not evs:
   return None
  try:
   return _j.loads(evs[-1].get("Campo31") or "{}") if str(evs[-1].get("Campo27")) == "SelecaoConcluida" else None
  except Exception:
   return None
 def _aprovsel(pacote):
  chave = "APROVSEL:" + pacote
  evs = [x for x in _rows(21, chave) if str(x.get("Campo26")) == chave]
  evs.sort(key=lambda x: (str(x.get("Campo29", "")), int(x.get("Chave") or 0)))
  return evs
'''


def _blk(nivel, body):
    nested = "\n".join((" " + ln if ln else ln) for ln in GUARD.rstrip("\n").split("\n"))
    chamada = " r = _nx_guard(memoria, %r)\n if r is not True:\n  return r\n" % nivel
    return "#python,resultado!\ndef logica(memoria):\n" + nested + "\n" + chamada + HELP + body + "\nresultado = logica(memoria)"


SALVAR_ALCADA = _blk("master", r'''
 out = {"ok": "N", "erro": ""}
 try:
  faixas = b.get("faixas")
  if isinstance(faixas, str):
   try:
    faixas = _j.loads(faixas or "[]")
   except Exception:
    faixas = []
  if not isinstance(faixas, list):
   out["erro"] = "faixas invalidas"
   return out
  norm = []
  for f in faixas:
   emp = str(f.get("empresa", "")).strip()
   try:
    mn = float(str(f.get("min", 0)).replace(",", ".") or 0)
   except Exception:
    mn = 0.0
   mxs = str(f.get("max", "")).strip()
   mx = None
   if mxs not in ("", "None"):
    try:
     mx = float(mxs.replace(",", "."))
    except Exception:
     mx = None
   apr = str(f.get("aprovador", "")).strip()
   apre = str(f.get("aprovador_email", "")).strip().lower()
   pap = str(f.get("papel", "")).strip()
   if not apr and not pap:
    out["erro"] = "Cada faixa precisa de um aprovador ou um papel."
    return out
   if mx is not None and mx < mn:
    out["erro"] = "Faixa invalida: maximo menor que o minimo."
    return out
   norm.append({"empresa": emp, "min": mn, "max": mx, "aprovador": apr, "aprovador_email": apre, "papel": pap})
  agora = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
  rr = _put21({"Chave": "", "Campo26": "CFG:alcada_compra", "Campo27": "ConfigNexo",
   "Campo28": str(b.get("por", ""))[:80], "Campo29": agora, "Campo30": "",
   "Campo31": _j.dumps({"faixas": norm}, ensure_ascii=False)})
  if rr.status_code != 200 or "erro" in rr.text[:40]:
   out["erro"] = "Falha ao salvar: " + rr.text[:160]
   return out
  out.update({"ok": "S", "qtd": len(norm)})
 except Exception as e:
  out["erro"] = str(e)[:200]
 return out''')


LISTAR_ALCADA = _blk("qualquer", r'''
 out = {"ok": "N", "erro": "", "faixas_json": "[]", "aprovadores_json": "[]"}
 try:
  out["faixas_json"] = _j.dumps(_faixas(), ensure_ascii=False)
  out["aprovadores_json"] = _j.dumps(_aprovadores(), ensure_ascii=False)
  out["ok"] = "S"
 except Exception as e:
  out["erro"] = str(e)[:200]
 return out''')


SUGERIR = _blk("qualquer", r'''
 out = {"ok": "N", "erro": "", "sugestao_json": "{}"}
 try:
  rfq = str(b.get("chaveRFQ", "") or b.get("pacote", "")).strip()
  if not rfq:
   out["erro"] = "chaveRFQ/pacote obrigatorio"
   return out
  pacote = _pacote(rfq)
  sel = _sel(pacote)
  if not sel:
   out["erro"] = "Nao ha selecao concluida para este pacote."
   return out
  total = float(sel.get("total_geral") or 0)
  empresa = str(b.get("empresa", "")).strip()
  faixas = _faixas()
  faixa = _faixa_do_total(faixas, total, empresa)
  aprovadores = _aprovadores()
  # aprovadores elegiveis: se a faixa tem papel, filtra por papel; senao, todos; sempre inclui o aprovador fixo da faixa
  eleg = aprovadores
  if faixa and faixa.get("papel"):
   eleg = [a for a in aprovadores if faixa["papel"] in a.get("perfis", [])] or aprovadores
  sugerido = ""
  sugerido_email = ""
  if faixa:
   if faixa.get("aprovador"):
    sugerido = faixa["aprovador"]
    sugerido_email = faixa.get("aprovador_email", "")
   elif eleg:
    sugerido = eleg[0]["nome"]
    sugerido_email = eleg[0]["email"]
  ap = _aprovsel(pacote)
  estado = "nenhuma"
  if ap:
   ult = str(ap[-1].get("Campo27"))
   estado = {"AprovacaoSelecaoSolicitada": "pendente", "SelecaoAprovada": "aprovada", "SelecaoReprovada": "reprovada"}.get(ult, "nenhuma")
  # comprador abaixo da faixa? sem faixa configurada => exige aprovacao se houver qualquer faixa; se nenhuma faixa, libera
  exige = bool(faixas) and (faixa is not None)
  out["sugestao_json"] = _j.dumps({"pacote": pacote, "total": round(total, 2), "faixa": faixa,
   "aprovador_sugerido": sugerido, "aprovador_sugerido_email": sugerido_email,
   "aprovadores_elegiveis": eleg, "exige_aprovacao": exige, "estado": estado,
   "tem_faixas": bool(faixas)}, ensure_ascii=False)
  out["ok"] = "S"
 except Exception as e:
  out["erro"] = str(e)[:200]
 return out''')


SOLICITAR = _blk("qualquer", r'''
 out = {"ok": "N", "erro": ""}
 try:
  rfq = str(b.get("chaveRFQ", "") or b.get("pacote", "")).strip()
  aprovador = str(b.get("aprovador", "")).strip()
  aprovador_email = str(b.get("aprovador_email", "")).strip().lower()
  if not rfq or not (aprovador or aprovador_email):
   out["erro"] = "chaveRFQ e aprovador sao obrigatorios"
   return out
  pacote = _pacote(rfq)
  sel = _sel(pacote)
  if not sel:
   out["erro"] = "Nao ha selecao concluida para este pacote."
   return out
  total = float(sel.get("total_geral") or 0)
  solic_email = _norm(b.get("_email"))
  solic_nome = str(b.get("_nome") or b.get("por") or "").strip()
  # impedir que o comprador aprove a propria selecao: aprovador != solicitante
  if aprovador_email and aprovador_email == solic_email:
   out["erro"] = "Voce nao pode aprovar a propria selecao. Indique outro aprovador."
   return out
  if aprovador and _norm(aprovador) == _norm(solic_nome) and not aprovador_email:
   out["erro"] = "Voce nao pode aprovar a propria selecao. Indique outro aprovador."
   return out
  faixas = _faixas()
  faixa = _faixa_do_total(faixas, total, str(b.get("empresa", "")).strip())
  ap = _aprovsel(pacote)
  if ap and str(ap[-1].get("Campo27")) == "AprovacaoSelecaoSolicitada":
   out["erro"] = "Ja existe uma aprovacao pendente para esta selecao."
   return out
  if ap and str(ap[-1].get("Campo27")) == "SelecaoAprovada":
   out["erro"] = "Esta selecao ja foi aprovada."
   return out
  agora = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
  payload = {"pacote": pacote, "total": round(total, 2), "faixa": faixa,
   "aprovador": aprovador, "aprovador_email": aprovador_email,
   "solicitante": solic_nome, "solicitante_email": solic_email, "solicitado_em": agora}
  rr = _put21({"Chave": "", "Campo26": "APROVSEL:" + pacote, "Campo27": "AprovacaoSelecaoSolicitada",
   "Campo28": solic_nome or solic_email, "Campo29": agora, "Campo30": "",
   "Campo31": _j.dumps(payload, ensure_ascii=False)})
  if rr.status_code != 200 or "erro" in rr.text[:40]:
   out["erro"] = "Falha ao registrar: " + rr.text[:160]
   return out
  # trilha da RFQ (Table 10) na 1a linha do pacote
  linha0 = ((sel.get("linhas") or [{}])[0] or {}).get("codigo") or (pacote + "-01")
  requests.put("https://api.desk.ms/TablesMaestro10", headers=H, json={"TTableMaestro": {"Chave": "",
   "Campo26": linha0, "Campo27": "", "Campo28": solic_nome, "Campo29": "selecao", "Campo30": agora,
   "Campo31": "Aprovacao da selecao solicitada a %s (total %.2f)" % (aprovador or aprovador_email, total)}}, timeout=30)
  out.update({"ok": "S", "aprovador": aprovador or aprovador_email, "total": round(total, 2)})
 except Exception as e:
  out["erro"] = str(e)[:200]
 return out''')


DECIDIR = _blk("qualquer", r'''
 out = {"ok": "N", "erro": "", "decisao": ""}
 try:
  rfq = str(b.get("chaveRFQ", "") or b.get("pacote", "")).strip()
  decisao = _norm(b.get("decisao"))
  motivo = str(b.get("motivo", "")).strip()
  if not rfq or decisao not in ("aprovar", "reprovar"):
   out["erro"] = "chaveRFQ e decisao (aprovar/reprovar) sao obrigatorios"
   return out
  if decisao == "reprovar" and not motivo:
   out["erro"] = "Informe o motivo da reprovacao."
   return out
  pacote = _pacote(rfq)
  ap = _aprovsel(pacote)
  if not ap or str(ap[-1].get("Campo27")) != "AprovacaoSelecaoSolicitada":
   out["erro"] = "Nao ha aprovacao de selecao pendente para este pacote."
   return out
  try:
   ped = _j.loads(ap[-1].get("Campo31") or "{}")
  except Exception:
   ped = {}
  eu_email = _norm(b.get("_email"))
  eu_nome = str(b.get("_nome") or b.get("por") or "").strip()
  # impedir auto-aprovacao: quem solicitou nao pode decidir
  if eu_email and eu_email == _norm(ped.get("solicitante_email")):
   out["erro"] = "Voce solicitou esta aprovacao e nao pode aprova-la."
   return out
  # quem decide precisa ser o aprovador designado (por e-mail quando houver), master pode sempre
  apr_email = _norm(ped.get("aprovador_email"))
  apr_nome = _norm(ped.get("aprovador"))
  perfis = b.get("_perfis") or []
  autorizado = ("master" in perfis) or (apr_email and apr_email == eu_email) or (not apr_email and apr_nome and apr_nome in (_norm(eu_nome), _norm(b.get("_alias"))))
  if not autorizado:
   out["erro"] = "Voce nao e o aprovador designado para esta selecao."
   return out
  agora = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
  acao = "SelecaoAprovada" if decisao == "aprovar" else "SelecaoReprovada"
  payload = dict(ped)
  payload.update({"decisao": decisao, "aprovado_por": eu_nome or eu_email, "aprovado_por_email": eu_email,
   "decidido_em": agora, "motivo": motivo})
  rr = _put21({"Chave": "", "Campo26": "APROVSEL:" + pacote, "Campo27": acao,
   "Campo28": eu_nome or eu_email, "Campo29": agora, "Campo30": motivo[:200],
   "Campo31": _j.dumps(payload, ensure_ascii=False)})
  if rr.status_code != 200 or "erro" in rr.text[:40]:
   out["erro"] = "Falha ao registrar: " + rr.text[:160]
   return out
  sel = _sel(pacote)
  linha0 = ((sel.get("linhas") if sel else None) or [{}])
  linha0 = (linha0[0] or {}).get("codigo") or (pacote + "-01")
  txt = ("Selecao APROVADA por %s" % (eu_nome or eu_email)) if decisao == "aprovar" else ("Selecao REPROVADA por %s - Motivo: %s" % (eu_nome or eu_email, motivo))
  requests.put("https://api.desk.ms/TablesMaestro10", headers=H, json={"TTableMaestro": {"Chave": "",
   "Campo26": linha0, "Campo27": "", "Campo28": eu_nome or eu_email, "Campo29": "selecao", "Campo30": agora,
   "Campo31": txt}}, timeout=30)
  out.update({"ok": "S", "decisao": decisao, "por": eu_nome or eu_email, "quando": agora})
 except Exception as e:
  out["erro"] = str(e)[:200]
 return out''')


LISTAR_PARA_APROVAR = _blk("qualquer", r'''
 out = {"ok": "N", "erro": "", "selecoes_json": "[]"}
 try:
  eu_email = _norm(b.get("_email"))
  eu_nome = _norm(b.get("_nome"))
  eu_alias = _norm(b.get("_alias"))
  perfis = b.get("_perfis") or []
  r = requests.post(T21 + "/lista", headers=H, json={"Pesquisa": "APROVSEL:", "Ativo": "1"}, timeout=40)
  evs = [x for x in ((r.json() or {}).get("root") or []) if str(x.get("Campo26", "")).startswith("APROVSEL:")]
  evs.sort(key=lambda x: (str(x.get("Campo29", "")), int(x.get("Chave") or 0)))
  ult = {}
  for x in evs:
   ult[str(x.get("Campo26"))] = x
  res = []
  for chave, x in ult.items():
   if str(x.get("Campo27")) != "AprovacaoSelecaoSolicitada":
    continue
   try:
    ped = _j.loads(x.get("Campo31") or "{}")
   except Exception:
    ped = {}
   apr_email = _norm(ped.get("aprovador_email"))
   apr_nome = _norm(ped.get("aprovador"))
   mine = ("master" in perfis) or (apr_email and apr_email == eu_email) or (not apr_email and apr_nome and apr_nome in (eu_nome, eu_alias))
   if not mine:
    continue
   # nao mostrar as que o proprio usuario solicitou
   if eu_email and eu_email == _norm(ped.get("solicitante_email")):
    continue
   res.append({"pacote": ped.get("pacote", chave[9:]), "total": ped.get("total", 0),
    "faixa": ped.get("faixa"), "solicitante": ped.get("solicitante", ""),
    "aprovador": ped.get("aprovador", ""), "solicitado_em": ped.get("solicitado_em", x.get("Campo29", ""))})
  out["selecoes_json"] = _j.dumps(res, ensure_ascii=False)
  out["ok"] = "S"
 except Exception as e:
  out["erro"] = str(e)[:200]
 return out''')


CASES = [
    ("SalvarAlcadaCompra", SALVAR_ALCADA, {"ok": "", "erro": "", "qtd": ""}),
    ("ListarAlcadaCompra", LISTAR_ALCADA, {"ok": "", "erro": "", "faixas_json": "", "aprovadores_json": ""}),
    ("SugerirAprovadorSelecao", SUGERIR, {"ok": "", "erro": "", "sugestao_json": ""}),
    ("SolicitarAprovacaoSelecao", SOLICITAR, {"ok": "", "erro": "", "aprovador": "", "total": ""}),
    ("DecidirAprovacaoSelecao", DECIDIR, {"ok": "", "erro": "", "decisao": "", "por": "", "quando": ""}),
    ("ListarSelecoesParaAprovar", LISTAR_PARA_APROVAR, {"ok": "", "erro": "", "selecoes_json": ""}),
]


def add_cases(fluxo):
    base = "BEGIN_init.PARSE_Config28.PARSE_Authorization.IF_Existe_Tipo_de_Acao.TRUE_Existe_Tipo_de_Acao"
    paths = fluxo["tree"].split(";")
    names = {b["name"]: b for b in fluxo["config"]}
    for acao, code, rm in CASES:
        if "PARSE_" + acao in names:
            names["PARSE_" + acao]["jsonata"] = code
            names["PARSE_" + acao]["response_model"] = rm
            continue
        fluxo["config"].append({"name": "CASE_" + acao, "statement": '{{BEGIN_init.acao}}="%s"' % acao})
        fluxo["config"].append({"name": "PARSE_" + acao, "response_model": rm, "jsonata": code})
        paths.append(base + ".CASE_" + acao)
        paths.append(base + ".CASE_" + acao + ".PARSE_" + acao)
    fluxo["tree"] = ";".join(paths)
    return fluxo


if __name__ == "__main__":
    for acao, code, rm in CASES:
        compile(code.split("\n", 1)[1], "<%s>" % acao, "exec")
        print("compile OK: %-26s %6d bytes" % (acao, len(code)))
