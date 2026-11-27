"""B2 backend blocks for Maestro 8495 (OPS). Three new actions:
 - MapaMatriz        (IAG-174): matriz item x fornecedor + insights MIA (IA via integrations) + fallback.
 - GetSelecao        (IAG-175): le a selecao por linha persistida (eventos Table 21, ultimo vale) + base para empacotar.
 - SalvarSelecao     (IAG-175): grava a selecao por linha (split qtd), valida soma=qtd requisitada, evento SelecaoConcluida.
 - SolicitarAjustePreco (IAG-175): registra preco negociado + motivo (evento Table 21), notifica fornecedor por SMTP;
                       NAO reabre a proposta nem muda seu status.
Padrao: 1a linha '#python,resultado!'; tudo aninhado em logica(memoria); indentacao de 1 espaco.
Modelo de dados confirmado (b2_probe): 1 item por linha de RFQ (Table26 Campo27 = 'RFQ-<bc>-NN'); proposta (Table7)
 Campo26 = codigo da LINHA, Campo28 = fornecedor, Campo34 = preco unit, Campo29 = prazo dias, Campo30 = condicao,
 Campo45 = campos extras (dict). Pacote = prefixo 'RFQ-<bc>'. Proposta parcial = fornecedor sem linha p/ aquele item.
Eventos Table 21: Campo26 chave 'SELECAO:<pacote>', Campo27 acao, Campo28 autor, Campo29 data, Campo30 motivo, Campo31 JSON.
"""

# Common nested helpers (shared text, inserted into each block)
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
 def _preco(p):
  try:
   v = str(p.get("Campo34") or "").replace(",", ".")
   if v:
    return float(v)
   return float(p.get("Campo1") or 0) / 100.0
  except Exception:
   return 0.0
 def _int(v, d=0):
  try:
   return int(float(str(v).replace(",", ".")))
  except Exception:
   return d
 def _flt(v, d=0.0):
  try:
   return float(str(v).replace(",", "."))
  except Exception:
   return d
 def _linhas_pacote(H, pacote):
  rows = [x for x in _rows(H, 26, pacote) if str(x.get("Campo27", "")).startswith(pacote + "-") or str(x.get("Campo27", "")) == pacote]
  rows.sort(key=lambda x: str(x.get("Campo27", "")))
  return rows
 def _props_pacote(H, pacote):
  out = []
  for x in _rows(H, 7, pacote):
   c26 = str(x.get("Campo26", ""))
   if c26 == pacote or c26.startswith(pacote + "-"):
    out.append(x)
  return out
 def _convs_pacote(H, pacote):
  out = []
  for x in _rows(H, 6, pacote):
   c26 = str(x.get("Campo26", ""))
   if c26 == pacote or c26.startswith(pacote + "-"):
    out.append(x)
  return out
 def _cfg(H, pacote):
  import json as _j
  def _snap(_sn):
   return {"email_envio": _sn.get("email_envio", ""), "prazo_max_entrega": _sn.get("prazo_max_entrega", ""),
    "prazos_pagamento_aceitos": _sn.get("prazos_pagamento_aceitos", ""), "instrucoes_mapa": _sn.get("instrucoes_mapa", ""),
    "regras_aceite": _sn.get("regras_aceite", "")}
  try:
   for _s in _rows(H, 25):
    c26 = str(_s.get("Campo26", ""))
    if c26 == pacote or c26.startswith(pacote):
     return _snap(_j.loads(_s.get("Campo27") or "{}"))
  except Exception:
   pass
  rows = _rows(H, 8)
  r0 = rows[0] if rows else {}
  return {"email_envio": r0.get("Campo26", ""), "prazo_max_entrega": r0.get("Campo9", ""),
   "prazos_pagamento_aceitos": r0.get("Campo30", ""), "instrucoes_mapa": r0.get("Campo29", ""),
   "regras_aceite": r0.get("Campo31", "")}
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
 def _ev_sel(H, pacote):
  """Ultimo evento de selecao (JSON) por pacote; None se nao houver."""
  import json as _j
  chave = "SELECAO:" + pacote
  evs = [x for x in _rows(H, 21, chave) if str(x.get("Campo26")) == chave and str(x.get("Campo27")) in ("SelecaoSalva", "SelecaoConcluida")]
  evs.sort(key=lambda x: (str(x.get("Campo29", "")), _int(x.get("Chave"), 0)))
  if not evs:
   return None, []
  ult = evs[-1]
  try:
   return _j.loads(ult.get("Campo31") or "{}"), evs
  except Exception:
   return None, evs
'''


MAPA_MATRIZ = "#python,resultado!\ndef logica(memoria):" + HELPERS + r'''
 import json, requests
 b = memoria.get("BEGIN_init", {})
 H = _api(memoria)
 out = {"ok": "N", "erro": "", "matriz_json": ""}
 try:
  rfq = str(b.get("chaveRFQ", "")).strip()
  if not rfq:
   out["erro"] = "chaveRFQ obrigatoria"
   return out
  pacote = _pacote(rfq)
  linhas_rfq = _linhas_pacote(H, pacote)
  if not linhas_rfq:
   out["erro"] = "RFQ nao encontrada"
   return out
  cfg = _cfg(H, pacote)
  prazo_max = _flt(cfg.get("prazo_max_entrega"), 0) or None
  pagtos = [x.strip() for x in str(cfg.get("prazos_pagamento_aceitos") or "").split(",") if x.strip()]
  instr = str(cfg.get("instrucoes_mapa") or "")
  encerrada = any(str(q.get("Campo33", "")).lower() == "cotacao aprovada" for q in linhas_rfq)
  props = _props_pacote(H, pacote)
  convs = _convs_pacote(H, pacote)
  # Fornecedores (colunas): uniao de convidados + quem cotou, por nome
  forn_set = {}
  for c in convs:
   nm = str(c.get("Campo31", "")).strip()
   if nm and nm not in forn_set:
    forn_set[nm] = {"nome": nm, "email": c.get("Campo32", "")}
  for p in props:
   nm = str(p.get("Campo28", "")).strip()
   if nm and nm not in forn_set:
    forn_set[nm] = {"nome": nm, "email": ""}
  fornecedores = list(forn_set.values())
  # proposta por (linha, fornecedor)
  prop_idx = {}
  for p in props:
   key = (str(p.get("Campo26", "")), str(p.get("Campo28", "")).strip())
   prop_idx[key] = p
  # Ultima compra do mesmo item (OC/proposta anterior fora deste pacote): por descricao do item
  hist_por_item = {}
  try:
   ocs = _rows(H, 11)
   for o in ocs:
    item_oc = str(o.get("Campo29", "")).strip().lower()
    if not item_oc:
     continue
    val = _flt(o.get("Campo41"), 0)
    if val > 0:
     prev = hist_por_item.get(item_oc)
     if prev is None or str(o.get("Campo37", "")) > str(prev.get("data", "")):
      hist_por_item[item_oc] = {"valor": val, "fornecedor": o.get("Campo31", ""), "data": o.get("Campo37", ""), "origem": "OC"}
  except Exception:
   hist_por_item = {}
  itens = []
  total_por_forn = {}
  for q in linhas_rfq:
   cod = str(q.get("Campo27", ""))
   item_desc = q.get("Campo28", "")
   qtd = _int(q.get("Campo29"), 0)
   celulas = []
   precos_linha = []
   prazos_linha = []
   cotados = 0
   for f in fornecedores:
    p = prop_idx.get((cod, f["nome"]))
    if not p:
     celulas.append({"fornecedor": f["nome"], "cotado": False})
     continue
    cotados += 1
    pu = _preco(p)
    prazo = _int(p.get("Campo29"), 0)
    cond = p.get("Campo30", "")
    tot = round(pu * qtd, 2) if qtd else pu
    conforme_prazo = (prazo_max is None or (prazo > 0 and prazo <= prazo_max))
    conforme_pagto = True
    if pagtos:
     cond_norm = "".join(ch for ch in str(cond) if ch.isdigit())
     conforme_pagto = any("".join(ch for ch in pg if ch.isdigit()) == cond_norm for pg in pagtos) if cond_norm else False
    celulas.append({"fornecedor": f["nome"], "cotado": True, "chave_proposta": str(p.get("Chave")),
     "preco_unit": round(pu, 2), "total": tot, "prazo": prazo, "condicao": cond,
     "conforme_prazo": conforme_prazo, "conforme_pagamento": conforme_pagto,
     "valor_negociado": _flt(p.get("Campo35"), 0) if str(p.get("Campo35") or "").strip() else None})
    if pu > 0:
     precos_linha.append((pu, f["nome"]))
     total_por_forn[f["nome"]] = round(total_por_forn.get(f["nome"], 0.0) + tot, 2)
    if prazo > 0:
     prazos_linha.append((prazo, f["nome"]))
   melhor_preco = min(precos_linha)[1] if precos_linha else None
   melhor_prazo = min(prazos_linha)[1] if prazos_linha else None
   ult = hist_por_item.get(str(item_desc).strip().lower())
   itens.append({"codigo": cod, "item": item_desc, "qtd": qtd, "celulas": celulas,
    "melhor_preco_forn": melhor_preco, "melhor_prazo_forn": melhor_prazo,
    "cotados": cotados, "fornecedor_unico": cotados == 1, "ultima_compra": ult})
  # ---- Insights MIA (IA via integrations.desk.ms) com fallback por regra ----
  insights = {"por_linha": [], "outliers": [], "riscos": [], "resumo": "", "fonte": "regra"}
  # fallback por regra (sempre calculado; a IA so enriquece/sobrescreve o resumo)
  for it in itens:
   mp = it["melhor_preco_forn"]
   if mp:
    cel = [c for c in it["celulas"] if c.get("fornecedor") == mp and c.get("cotado")]
    pu = cel[0]["preco_unit"] if cel else None
    insights["por_linha"].append({"item": it["item"], "recomendado": mp, "preco_unit": pu,
     "motivo": "Menor preco cotado para a linha" + (" (fornecedor unico)" if it["fornecedor_unico"] else "")})
   if it["fornecedor_unico"] and it["cotados"] == 1:
    insights["riscos"].append("Linha '%s' tem apenas 1 fornecedor cotando (risco de dependencia)." % it["item"])
   if prazo_max is not None:
    for c in it["celulas"]:
     if c.get("cotado") and c.get("conforme_prazo") is False:
      insights["riscos"].append("Linha '%s': prazo de %sd do fornecedor %s acima do maximo aceitavel (%sd)." % (it["item"], c.get("prazo"), c.get("fornecedor"), int(prazo_max)))
   if it.get("ultima_compra") and mp:
    cel = [c for c in it["celulas"] if c.get("fornecedor") == mp and c.get("cotado")]
    if cel:
     uc = it["ultima_compra"]
     dif = cel[0]["preco_unit"] - uc["valor"]
     if abs(dif) > 0.004:
      insights["por_linha"][-1]["vs_ultima_compra"] = {"valor_anterior": uc["valor"], "fornecedor_anterior": uc["fornecedor"], "variacao": round(dif, 2), "variacao_pct": round(dif / uc["valor"] * 100.0, 1) if uc["valor"] else 0}
  # outliers de preco por linha (desvio > 30% da mediana da linha)
  for it in itens:
   vals = [c["preco_unit"] for c in it["celulas"] if c.get("cotado") and c.get("preco_unit", 0) > 0]
   if len(vals) >= 3:
    sv = sorted(vals)
    n = len(sv)
    med = sv[n // 2] if n % 2 else (sv[n // 2 - 1] + sv[n // 2]) / 2.0
    for c in it["celulas"]:
     if c.get("cotado") and c.get("preco_unit", 0) > 0 and med > 0 and abs(c["preco_unit"] - med) / med > 0.30:
      insights["outliers"].append("Linha '%s': %s a %.2f destoa >30%% da mediana (%.2f)." % (it["item"], c.get("fornecedor"), c["preco_unit"], med))
  insights["riscos"] = insights["riscos"][:8]
  insights["outliers"] = insights["outliers"][:8]
  try:
   resumo_itens = [{"item": it["item"], "qtd": it["qtd"], "cotacoes": [{"forn": c.get("fornecedor"), "preco_unit": c.get("preco_unit"), "prazo": c.get("prazo"), "cond": c.get("condicao")} for c in it["celulas"] if c.get("cotado")]} for it in itens]
   prompt = ("Voce e um analista de compras. Dada a matriz de cotacoes (itens x fornecedores) de uma RFQ, "
    "recomende a melhor combinacao por linha (menor custo respeitando prazo/condicao), aponte outliers de preco e riscos "
    "(fornecedor unico, prazo acima do necessario). "
    + ("Prazo maximo de entrega aceitavel: %sd. " % int(prazo_max) if prazo_max else "")
    + ("Prazos de pagamento aceitos (dias): %s. " % ", ".join(pagtos) if pagtos else "")
    + ("Instrucoes do comprador: %s. " % instr if instr else "")
    + "Matriz: " + json.dumps(resumo_itens, ensure_ascii=False)
    + ". Responda SOMENTE JSON: {\"resumo\": \"..\", \"combinacao\": [{\"item\":\"..\",\"fornecedor\":\"..\",\"motivo\":\"..\"}], \"outliers\": [\"..\"], \"riscos\": [\"..\"]}")
   ria = requests.post("https://integrations.desk.ms/v1/deskmanager.ai.prompt", headers=H,
    json={"system": "Responda somente JSON valido.", "user": prompt}, timeout=120)
   txt = (ria.json() or {}).get("response", "")
   ini, fim = txt.find("{"), txt.rfind("}")
   ja = json.loads(txt[ini:fim + 1]) if ini > -1 else {}
   if ja:
    insights["fonte"] = "ia"
    insights["resumo"] = str(ja.get("resumo", ""))[:500]
    comb = ja.get("combinacao") or []
    if comb:
     insights["combinacao_ia"] = [{"item": str(x.get("item", ""))[:120], "fornecedor": str(x.get("fornecedor", ""))[:120], "motivo": str(x.get("motivo", ""))[:200]} for x in comb][:30]
    for x in (ja.get("outliers") or [])[:8]:
     if str(x) not in insights["outliers"]:
      insights["outliers"].append(str(x)[:200])
    for x in (ja.get("riscos") or [])[:8]:
     if str(x) not in insights["riscos"]:
      insights["riscos"].append(str(x)[:200])
  except Exception as e:
   if not insights["resumo"]:
    insights["resumo"] = "Analise por regra (IA indisponivel): recomendacao pelo menor preco por linha respeitando prazo." 
   insights["fonte"] = "regra"
  sel, _ = _ev_sel(H, pacote)
  out["matriz_json"] = json.dumps({"pacote": pacote, "rfq_recebida": rfq, "encerrada": encerrada,
   "fornecedores": fornecedores, "itens": itens, "total_por_fornecedor": total_por_forn,
   "insights": insights, "selecao": sel, "regras": {"prazo_max_entrega": prazo_max, "prazos_pagamento_aceitos": pagtos}}, ensure_ascii=False)
  out["ok"] = "S"
 except Exception as e:
  out["erro"] = str(e)[:200]
 return out
resultado = logica(memoria)'''


GET_SELECAO = "#python,resultado!\ndef logica(memoria):" + HELPERS + r'''
 import json
 b = memoria.get("BEGIN_init", {})
 H = _api(memoria)
 out = {"ok": "N", "erro": "", "selecao_json": ""}
 try:
  rfq = str(b.get("chaveRFQ", "")).strip()
  if not rfq:
   out["erro"] = "chaveRFQ obrigatoria"
   return out
  pacote = _pacote(rfq)
  sel, evs = _ev_sel(H, pacote)
  estado = "nenhuma"
  if evs:
   estado = "em aprovacao" if str(evs[-1].get("Campo27")) == "SelecaoConcluida" else "rascunho"
  out["selecao_json"] = json.dumps({"pacote": pacote, "selecao": sel, "estado": estado}, ensure_ascii=False)
  out["ok"] = "S"
 except Exception as e:
  out["erro"] = str(e)[:200]
 return out
resultado = logica(memoria)'''


SALVAR_SELECAO = "#python,resultado!\ndef logica(memoria):" + HELPERS + r'''
 import json, datetime
 b = memoria.get("BEGIN_init", {})
 H = _api(memoria)
 out = {"ok": "N", "erro": "", "estado": ""}
 try:
  rfq = str(b.get("chaveRFQ", "")).strip()
  if not rfq:
   out["erro"] = "chaveRFQ obrigatoria"
   return out
  pacote = _pacote(rfq)
  autor = str(b.get("autor", "") or b.get("por", "")).strip() or "Comprador"
  concluir = str(b.get("concluir", "")).strip().upper() == "S"
  linhas_sel = b.get("selecao")
  if isinstance(linhas_sel, str):
   try:
    linhas_sel = json.loads(linhas_sel or "[]")
   except Exception:
    linhas_sel = []
  if not isinstance(linhas_sel, list) or not linhas_sel:
   out["erro"] = "selecao vazia"
   return out
  # Nao permitir alterar selecao se ja ha OC gerada para o pacote
  if [o for o in _rows(H, 11) if str(o.get("Campo27", "")).startswith(pacote)]:
   out["erro"] = "Ja existe OC gerada para este pacote — a selecao nao pode mais ser alterada."
   return out
  linhas_rfq = _linhas_pacote(H, pacote)
  qtd_por_cod = {str(q.get("Campo27", "")): _int(q.get("Campo29"), 0) for q in linhas_rfq}
  props = _props_pacote(H, pacote)
  prop_por_cod_forn = {(str(p.get("Campo26", "")), str(p.get("Campo28", "")).strip()): p for p in props}
  # Validacao: por linha, soma das quantidades = quantidade requisitada; fornecedor precisa ter cotado a linha
  norm = []
  total_geral = 0.0
  total_por_forn = {}
  for ln in linhas_sel:
   cod = str(ln.get("codigo", "")).strip()
   if cod not in qtd_por_cod:
    out["erro"] = "Linha %s nao pertence a este pacote" % cod
    return out
   req = qtd_por_cod[cod]
   divisoes = ln.get("divisoes") or []
   soma = 0
   dnorm = []
   for d in divisoes:
    forn = str(d.get("fornecedor", "")).strip()
    qd = _int(d.get("qtd"), 0)
    if not forn or qd <= 0:
     continue
    p = prop_por_cod_forn.get((cod, forn))
    if not p:
     out["erro"] = "Fornecedor '%s' nao cotou a linha %s (proposta parcial)" % (forn, cod)
     return out
    pu = _preco(p)
    pu_neg = _flt(d.get("preco_negociado"), 0)
    pu_final = pu_neg if pu_neg > 0 else pu
    subtotal = round(pu_final * qd, 2)
    soma += qd
    total_geral = round(total_geral + subtotal, 2)
    total_por_forn[forn] = round(total_por_forn.get(forn, 0.0) + subtotal, 2)
    dnorm.append({"fornecedor": forn, "qtd": qd, "chave_proposta": str(p.get("Chave")),
     "preco_unit": round(pu, 2), "preco_negociado": round(pu_neg, 2) if pu_neg > 0 else None, "subtotal": subtotal})
   if dnorm and soma != req:
    out["erro"] = "Linha %s: soma das quantidades (%d) difere da requisitada (%d)" % (cod, soma, req)
    return out
   norm.append({"codigo": cod, "qtd_requisitada": req, "divisoes": dnorm})
  agora = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
  payload = {"pacote": pacote, "linhas": norm, "total_geral": total_geral, "total_por_fornecedor": total_por_forn,
   "autor": autor, "data": agora, "concluida": concluir}
  acao = "SelecaoConcluida" if concluir else "SelecaoSalva"
  _put(H, 21, {"Chave": "", "Campo26": "SELECAO:" + pacote, "Campo27": acao, "Campo28": autor,
   "Campo29": agora, "Campo30": ("Selecao concluida (em aprovacao)" if concluir else "Selecao salva"),
   "Campo31": json.dumps(payload, ensure_ascii=False)})
  # Gancho IAG-176: ao concluir, registra tambem na timeline (Table 10) da 1a linha para a trilha da RFQ
  if concluir:
   _put(H, 10, {"Chave": "", "Campo26": norm[0]["codigo"] if norm else (pacote + "-01"), "Campo27": "",
    "Campo28": autor, "Campo29": "selecao", "Campo30": agora,
    "Campo31": "Selecao de vencedores concluida por %s — total %.2f (aguardando aprovacao)" % (autor, total_geral)})
  out.update({"ok": "S", "estado": "em aprovacao" if concluir else "rascunho",
   "total_geral": total_geral, "total_por_fornecedor": total_por_forn})
 except Exception as e:
  out["erro"] = str(e)[:200]
 return out
resultado = logica(memoria)'''


SOLICITAR_AJUSTE = "#python,resultado!\ndef logica(memoria):" + HELPERS + r'''
 import json, datetime, smtplib, html as htmlmod
 from email.mime.text import MIMEText
 from email.mime.multipart import MIMEMultipart
 b = memoria.get("BEGIN_init", {})
 H = _api(memoria)
 out = {"ok": "N", "erro": "", "email_enviado": "N"}
 try:
  rfq = str(b.get("chaveRFQ", "")).strip()
  cp = str(b.get("chaveProposta", "")).strip()
  preco_neg = _flt(b.get("precoNegociado"), 0)
  motivo = str(b.get("motivo", "")).strip()
  autor = str(b.get("autor", "") or b.get("por", "")).strip() or "Comprador"
  if not (rfq and cp and preco_neg > 0):
   out["erro"] = "chaveRFQ, chaveProposta e precoNegociado (>0) sao obrigatorios"
   return out
  pacote = _pacote(rfq)
  props = _props_pacote(H, pacote)
  alvo = [p for p in props if str(p.get("Chave")) == cp]
  if not alvo:
   out["erro"] = "Proposta nao encontrada neste pacote"
   return out
  p = alvo[0]
  preco_orig = _preco(p)
  forn = p.get("Campo28", "")
  cod_linha = str(p.get("Campo26", ""))
  status_antes = p.get("Campo33", "")
  agora = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
  # Registra o pedido de ajuste como evento (NAO altera a proposta — status preservado)
  payload = {"pacote": pacote, "linha": cod_linha, "chave_proposta": cp, "fornecedor": forn,
   "preco_original": round(preco_orig, 2), "preco_negociado": round(preco_neg, 2),
   "economia": round(preco_orig - preco_neg, 2), "motivo": motivo, "autor": autor, "data": agora,
   "status_proposta_preservado": status_antes}
  _put(H, 21, {"Chave": "", "Campo26": "AJUSTEPRECO:" + pacote, "Campo27": "AjustePrecoSolicitado",
   "Campo28": autor, "Campo29": agora, "Campo30": motivo[:200],
   "Campo31": json.dumps(payload, ensure_ascii=False)})
  _put(H, 10, {"Chave": "", "Campo26": cod_linha, "Campo27": cp, "Campo28": forn,
   "Campo29": "negociacao", "Campo30": agora,
   "Campo31": "Ajuste de preco solicitado a %s: %.2f -> %.2f%s" % (forn, preco_orig, preco_neg, (" (%s)" % motivo if motivo else ""))})
  # Notifica o fornecedor por e-mail (SMTP/template da RFQ quando disponivel) — best-effort
  try:
   convs = [c for c in _convs_pacote(H, pacote) if str(c.get("Chave")) == str(p.get("Campo27"))]
   if not convs:
    convs = [c for c in _convs_pacote(H, pacote) if str(c.get("Campo31", "")).strip() == str(forn).strip()]
   destino = convs[0].get("Campo32", "") if convs else ""
   cfg = _cfg(H, pacote)
   s = _smtp(H, cfg.get("email_envio"))
   if destino and s["host"] and s["user"] and s["senha"]:
    corpo = ("<!DOCTYPE html><html><body style='margin:0;background:#EEF2FB;font-family:Arial,sans-serif;padding:22px;'>"
     "<div style='max-width:560px;margin:auto;background:#fff;border-radius:12px;overflow:hidden;'>"
     "<div style='background:#060E28;padding:18px 26px;'><h2 style='color:#fff;margin:0;font-size:18px;'>Solicitacao de ajuste de preco — " + htmlmod.escape(cod_linha) + "</h2>"
     "<p style='color:#0237FF;margin:4px 0 0;font-size:12px;'><b>Central de Compras - IAgentics</b></p></div>"
     "<div style='padding:22px 26px;color:#333;font-size:14px;'><p>Ola, <b>" + htmlmod.escape(str(forn)) + "</b>!</p>"
     "<p>Gostariamos de negociar o preco da sua proposta para esta cotacao.</p>"
     "<p>Preco atual: <b>R$ " + ("%.2f" % preco_orig) + "</b><br>Preco pretendido: <b>R$ " + ("%.2f" % preco_neg) + "</b></p>"
     + ("<p><b>Motivo:</b> " + htmlmod.escape(motivo) + "</p>" if motivo else "")
     + "<p style='margin-top:16px;padding:12px 14px;background:#F7F9FE;border-radius:8px;font-size:13px;'>Para responder, basta responder a este e-mail. Sua proposta atual permanece registrada e valida.</p>"
     "</div></div></body></html>")
    msg = MIMEMultipart("alternative")
    msg["Subject"] = "[rfq-" + cod_linha + "] Solicitacao de ajuste de preco"
    msg["From"] = s["from"] or s["user"]
    msg["To"] = destino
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
    out["email_enviado"] = "S"
   else:
    out["email_enviado"] = "SEM_SMTP"
  except Exception as e:
   out["email_enviado"] = "ERRO"
   out["email_erro"] = str(e)[:120]
  # Confirma que a proposta nao mudou de status
  pos = [x for x in _props_pacote(H, pacote) if str(x.get("Chave")) == cp]
  out["status_proposta"] = pos[0].get("Campo33", "") if pos else status_antes
  out.update({"ok": "S", "fornecedor": forn, "preco_original": round(preco_orig, 2),
   "preco_negociado": round(preco_neg, 2), "economia": round(preco_orig - preco_neg, 2)})
 except Exception as e:
  out["erro"] = str(e)[:200]
 return out
resultado = logica(memoria)'''


if __name__ == "__main__":
    for nm, src in (("MapaMatriz", MAPA_MATRIZ), ("GetSelecao", GET_SELECAO),
                    ("SalvarSelecao", SALVAR_SELECAO), ("SolicitarAjustePreco", SOLICITAR_AJUSTE)):
        body = src.split("\n", 1)[1]  # drop the '#python,resultado!' marker for compile
        compile(body, "<%s>" % nm, "exec")
        print("compile OK: %-22s %6d bytes" % (nm, len(src)))
