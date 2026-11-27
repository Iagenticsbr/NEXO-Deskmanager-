"""MiaAgente (8784): agente de IA da MIA. SOMENTE LEITURA (nenhuma ferramenta grava no sistema).
Fluxo: (1) planejador de IA escolhe ferramentas; (2) o backend as executa com o MESMO escopo de permissao dos comandos de barra;
(3) a IA redige uma resposta curta sobre os dados reais. Se a IA falhar, usa regras (fallback) e nunca inventa dados.
Ferramentas: cmd (/rc, /rfq, /mia spend - lista/status/spend), grafico (qualquer recorte), listar (rc/rfq/oc com filtros),
abrir_rc / preencher_rc (so devolvem campos para a casca pre-preencher o formulario; quem envia e o usuario), abrir_tela.
Construido por montagem textual a partir do COMANDO2 (helpers + comandos), para manter UMA unica regra de escopo."""
import r5_comandos_backend as r5

_C2 = r5.COMANDO2

_i_texto = _C2.index('  texto = str(b.get("comando")')
_PRO = _C2[:_i_texto].replace('out = {"ok": "N", "erro": "", "cmd_json": "{}"}', 'out = {"ok": "N", "erro": "", "agente_json": "{}"}', 1)
assert 'agente_json' in _PRO
_i_help = _C2.index('  _C = {}')
_i_ajuda = _C2.index('  AJUDA = (')
_i_fim = _C2.index('  out["cmd_json"] = _j.dumps(res')
_HELPERS = _C2[_i_help:_i_ajuda]
_CHAIN = _C2[_i_ajuda:_i_fim]
_CHAIN_IND = "\n".join((" " + ln if ln else ln) for ln in _CHAIN.rstrip("\n").split("\n"))

_CMD = '''  def _cmd(texto):
   m = _re.match(r"^/(\\w+)\\s*(.*)$", texto, _re.S)
   if not m:
    return None
   cmd = m.group(1).lower()
   arg = (m.group(2) or "").strip()
''' + _CHAIN_IND + '''
   return res
'''

_AGENTE = r'''
  PERMIT = ("rc", "rfq", "mia", "spend", "nova", "ajuda")
  def _s(v, n=200):
   return str(v if v is not None else "").replace("\x00", "").strip()[:n]
  def _ocs_escopo():
   conv, rfq_rc, oc_rfq = _rel()
   cods = set()
   for r in _escopo_rcs():
    for q in rfq_rc.get(str(r.get("Campo26")), []):
     cods.add(str(q.get("Campo27")))
   return [o for o in _tab(11) if str(o.get("Campo27")) in cods]
  def _rfqs_escopo():
   conv, rfq_rc, oc_rfq = _rel()
   vis = {}
   for r in _escopo_rcs():
    for q in rfq_rc.get(str(r.get("Campo26")), []):
     vis.setdefault(_pacote(str(q.get("Campo27"))), q)
   return list(vis.values())
  def _dias_ok(data, dias):
   if not dias:
    return True
   x = _dt(data)
   return bool(x) and (agora - x).days <= dias
  def t_cmd(a):
   texto = _s(a.get("c"), 160)
   mm = _re.match(r"^/(\w+)", texto)
   if not mm or mm.group(1).lower() not in PERMIT:
    return {"tipo": "erro", "resposta": "Esse comando não pode ser usado pelo agente."}
   r = _cmd(texto)
   return r or {"tipo": "info", "resposta": "Sem resultado."}
  def t_listar(a):
   ent = _s(a.get("entidade"), 8).lower() or "rc"
   termo = _norm(a.get("texto"))
   try:
    lim = max(1, min(int(a.get("limite") or 20), 40))
   except Exception:
    lim = 20
   try:
    dias = int(a.get("dias") or 0)
   except Exception:
    dias = 0
   if ent == "oc":
    its = []
    for o in _ocs_escopo():
     if not _dias_ok(o.get("Campo37"), dias):
      continue
     alvo = " ".join([str(o.get("Campo26")), str(o.get("Campo28")), str(o.get("Campo29")), str(o.get("Campo31")), str(o.get("Campo35"))]).lower()
     if termo and termo not in alvo:
      continue
     its.append({"oc": str(o.get("Campo26")), "rfq": _pacote(str(o.get("Campo27"))), "rc": str(o.get("Campo28")), "item": _s(o.get("Campo29"), 60), "fornecedor": _s(o.get("Campo31"), 60),
      "status": _s(o.get("Campo35"), 40), "valor": _num(o.get("Campo41")), "valor_fmt": _brl(_num(o.get("Campo41"))), "data": _dbr(o.get("Campo37")), "_ord": _s(o.get("Campo37"), 19)})
    its.sort(key=lambda z: z["_ord"], reverse=True)
    for z in its:
     z.pop("_ord", None)
    return {"tipo": "lista_oc", "resposta": "Encontrei **%d** OC(s)." % len(its), "total": len(its), "itens": its[:lim]}
   if ent == "rfq":
    return t_cmd({"c": "/rfq " + _s(a.get("texto"), 80)})
   pk = _pacotes(_escopo_rcs())
   st = _norm(a.get("status"))
   cat = _norm(a.get("categoria"))
   sol = _norm(a.get("solicitante"))
   out_ = []
   for p in pk:
    if dias and not _dias_ok(p["data"], dias):
     continue
    e = _norm(p["etapa"])
    if st:
     g = ("reprovada" if e.startswith("reprov") else "concluida" if e.startswith("oc emitida") else "aprovacao" if ("aprova" in e and "aguardando abertura" not in e and "cotação aprovada" not in e and not e.startswith("aprovada")) else "cotacao" if "cota" in e else "outro")
     if st not in (g, e) and st not in e:
      continue
    if cat and cat not in _norm(p["categoria"]):
     continue
    if sol and sol not in _norm(p["solicitante"]):
     continue
    if termo and termo not in " ".join([p["rc"], p["item"], p["solicitante"], p["categoria"], p["etapa"]]).lower():
     continue
    out_.append(p)
   if _norm(a.get("ordenar")) == "valor":
    out_.sort(key=lambda z: -z["valor"])
   tot = len(out_)
   return {"tipo": "lista_rc", "resposta": "Encontrei **%d** requisição(ões)." % tot, "total": tot, "itens": [_pub(p) for p in out_[:lim]]}
  def t_grafico(a):
   ent = (_s(a.get("entidade"), 8).lower() or "rc")
   ag = (_s(a.get("agrupar"), 16).lower() or "categoria")
   met = (_s(a.get("metrica"), 8).lower() or "valor")
   tp = (_s(a.get("tipo"), 8).lower() or "bar")
   try:
    top = max(3, min(int(a.get("top") or 8), 15))
   except Exception:
    top = 8
   try:
    dias = int(a.get("dias") or 0)
   except Exception:
    dias = 0
   cat_f = _norm(a.get("categoria"))
   MES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]
   rows = []
   if ent == "oc":
    rfq_cat = {}
    for q in _tab(26):
     rfq_cat[str(q.get("Campo27"))] = _s(q.get("Campo38"), 60)
    for o in _ocs_escopo():
     if _dias_ok(o.get("Campo37"), dias):
      rows.append({"fornecedor": _s(o.get("Campo31"), 50) or "(sem fornecedor)", "mes": _s(o.get("Campo37"), 7), "categoria": rfq_cat.get(str(o.get("Campo27"))) or "(sem categoria)",
       "status": _s(o.get("Campo35"), 40) or "(sem status)", "valor": _num(o.get("Campo41"))})
   elif ent == "rfq":
    for q in _rfqs_escopo():
     if _dias_ok(q.get("Campo35"), dias):
      cs = _convs(q)
      rows.append({"situacao": _s(q.get("Campo33"), 40) or "(sem status)", "status": _s(q.get("Campo33"), 40) or "(sem status)", "mes": _s(q.get("Campo35"), 7), "categoria": _s(q.get("Campo38"), 60) or "(sem categoria)",
       "solicitante": _s(q.get("Campo34"), 50) or "(sem nome)", "valor": _num(q.get("Campo31"))})
   else:
    ent = "rc"
    for p in _pacotes(_escopo_rcs()):
     if _dias_ok(p["data"], dias) and not p["etapa"].startswith("Reprovada"):
      rows.append({"categoria": p["categoria"] or "(sem categoria)", "mes": p["data"][:7], "status": p["etapa"].split(":")[0].split(" (")[0], "solicitante": p["solicitante"] or "(sem nome)",
       "cc": _s(p["_rows"][0].get("Campo31"), 40) or "(sem centro de custo)", "urgencia": _s(p["_rows"][0].get("Campo29"), 12) or "(sem urgência)", "valor": p["valor"]})
   if cat_f:
    rows = [r for r in rows if cat_f in _norm(r.get("categoria"))]
   if ag not in (rows[0].keys() if rows else []):
    ag = "mes" if (rows and ag == "mes") else ("categoria" if rows and "categoria" in rows[0] else ag)
   if not rows or ag not in rows[0]:
    return {"tipo": "info", "resposta": "Não encontrei dados para montar esse gráfico no seu escopo."}
   soma = {}
   for r in rows:
    k = r.get(ag) or "(sem info)"
    soma[k] = soma.get(k, 0) + (1 if met == "qtd" else r.get("valor", 0))
   if ag == "mes":
    ks = sorted(soma.keys())[-12:]
    labels = [(MES[int(k[5:7]) - 1] + "/" + k[2:4]) if len(k) >= 7 and k[5:7].isdigit() and 1 <= int(k[5:7]) <= 12 else k for k in ks]
    vals = [round(soma[k], 2) for k in ks]
    if tp not in ("line", "bar"):
     tp = "bar"
   else:
    itens = sorted(soma.items(), key=lambda z: -z[1])
    ls = itens[:top]
    if len(itens) > top:
     ls.append(("Outras", sum(v for k, v in itens[top:])))
    labels = [k for k, v in ls]
    vals = [round(v, 2) for k, v in ls]
    if tp not in ("bar", "donut", "pie"):
     tp = "bar"
   if tp == "pie":
    tp = "donut"
   NOMES = {"categoria": "categoria", "mes": "mês", "status": "etapa", "solicitante": "solicitante", "cc": "centro de custo", "urgencia": "urgência", "fornecedor": "fornecedor", "situacao": "situação"}
   ENT = {"rc": "requisições", "oc": "OCs", "rfq": "cotações"}
   tit = _s(a.get("titulo"), 90) or ("%s %s por %s" % ("Quantidade de" if met == "qtd" else "Valor de", ENT[ent], NOMES.get(ag, ag)))
   g = {"id": "g1", "tipo": tp, "titulo": tit, "formato": "num" if met == "qtd" else "brl", "labels": labels, "series": [{"nome": "Quantidade" if met == "qtd" else "Valor", "valores": vals}]}
   if tp == "bar" and ag != "mes":
    g["orient"] = "h"
   return {"tipo": "grafico", "resposta": "", "grafico": g, "graficos": [g]}
  CAMPOS_OK = ("item", "quantidade", "unidade", "valor_estimado", "urgencia", "data_necessidade", "centro_custo", "justificativa", "observacoes", "categoria_nome", "local", "fornecedor_sugerido", "condicao_pagamento", "prazo_entrega", "moeda", "escopo_tecnico")
  def _campos(c):
   if not isinstance(c, dict):
    return {}
   r = {}
   for k in CAMPOS_OK:
    v = c.get(k)
    if v not in (None, "", 0, "0", 0.0):
     r[k] = _s(v, 600)
   its = []
   if isinstance(c.get("itens"), list):
    for it in c.get("itens")[:20]:
     if isinstance(it, dict) and _s(it.get("item")):
      its.append(dict((k, _s(it.get(k), 200)) for k in ("item", "quantidade", "unidade", "valor_estimado") if it.get(k) not in (None, "", 0, "0", 0.0)))
   if its:
    r["itens"] = its
   if c.get("limpar"):
    r["limpar"] = True
   return r
  def t_abrir_rc(a):
   c = _campos(a.get("campos"))
   return {"tipo": "abrir_rc", "texto_rc": _s(a.get("texto"), 400), "campos": c, "resposta": ""}
  def t_preencher(a):
   return {"tipo": "preencher_rc", "campos": _campos(a.get("campos")), "resposta": ""}
  def t_tela(a):
   return {"tipo": "abrir_tela", "tela": _s(a.get("tela"), 20), "rotulo": _s(a.get("rotulo"), 60), "resposta": ""}
  TOOLS = {"cmd": t_cmd, "listar": t_listar, "grafico": t_grafico, "abrir_rc": t_abrir_rc, "preencher_rc": t_preencher, "abrir_tela": t_tela}

  pergunta = _s(b.get("pergunta"), 600)
  hist = b.get("historico") if isinstance(b.get("historico"), list) else []
  tela = b.get("tela") if isinstance(b.get("tela"), dict) else {}
  form = b.get("form") if isinstance(b.get("form"), dict) else {}
  telas = b.get("telas") if isinstance(b.get("telas"), list) else []
  if not pergunta:
   out["erro"] = "Pergunta vazia."
   return out
  H_ai = {"Authorization": token, "Content-Type": "application/json"}
  def ia(system, user, t=50):
   try:
    r = requests.post("https://integrations.desk.ms/v1/deskmanager.ai.prompt", headers=H_ai, json={"system": system, "user": user}, timeout=t)
    tx = (r.json() or {}).get("response", "") if r.status_code == 200 else ""
    i0, i1 = tx.find("{"), tx.rfind("}")
    return _j.loads(tx[i0:i1 + 1]) if (i0 > -1 and i1 > i0) else None
   except Exception:
    return None
  papel = "master" if eh_master else ("comprador" if eh_comp else ("gestor" if eh_gestor else "solicitante"))
  SYS_PLAN = ("Voce e a MIA, agente de compras do Nexo (pt-BR). Voce NAO altera nada no sistema: so le dados, monta graficos/listas e prepara formularios para o usuario revisar. "
   "Decida quais ferramentas chamar para responder. Ferramentas (args em JSON): "
   '1) cmd {"c":"/rc"} lista as RCs | {"c":"/rc RC-XXXX"} status de uma RC | {"c":"/rfq"} lista cotacoes | {"c":"/rfq RC-XXXX"} status da cotacao da RC | {"c":"/mia spend"} resumo+graficos de spend | {"c":"/mia spend 30d"} spend de um periodo (30d, 3 meses, mes, mes passado, ano, setembro, 2026-09, 01/09/2026 a 30/09/2026). '
   '2) listar {"entidade":"rc|rfq|oc","status":"aprovacao|cotacao|concluida|reprovada","categoria":"","solicitante":"","texto":"","dias":0,"ordenar":"valor|data","limite":20}. '
   '3) grafico {"entidade":"rc|oc|rfq","agrupar":"categoria|mes|status|solicitante|cc|urgencia|fornecedor","metrica":"valor|qtd","tipo":"bar|line|donut","top":8,"dias":0,"categoria":"","titulo":""} (fornecedor so para oc). '
   '4) abrir_rc {"texto":"pedido do usuario","campos":{"item":"","quantidade":1,"unidade":"UN|Servico|Licenca|Mensalidade|Diaria|Hora|Kg|Caixa|Outro","valor_estimado":0,"urgencia":"baixa|media|alta|critica","data_necessidade":"AAAA-MM-DD","centro_custo":"","justificativa":"","itens":[{"item":"","quantidade":1,"unidade":"UN","valor_estimado":0}]}} abre o formulario de nova RC ja preenchido (use quando o usuario quer comprar/solicitar algo; NUNCA invente valores nem datas que ele nao disse). '
   '5) preencher_rc {"campos":{...}} altera so os campos pedidos do formulario que ja esta aberto (use "form" para saber o estado atual). '
   '6) abrir_tela {"tela":"id","rotulo":"nome"} navega para uma das telas disponiveis. '
   "Regras: cite apenas dados vindos das ferramentas; nunca invente codigos; se a pergunta nao precisar de dados, responda direto em 'resposta' (ate 4 linhas) e deixe ferramentas vazio; ate 3 ferramentas. Hoje: " + agora.strftime("%Y-%m-%d") + ". "
   'Responda SOMENTE JSON: {"resposta":"","ferramentas":[{"nome":"","args":{}}],"sugestoes":["..",".."]}')
  usr = _j.dumps({"pergunta": pergunta, "historico": [{"r": _s(h.get("r"), 6), "t": _s(h.get("t"), 400)} for h in hist[-8:] if isinstance(h, dict)], "perfil": papel,
   "tela_atual": {"id": _s(tela.get("id"), 20), "titulo": _s(tela.get("titulo"), 60)}, "form_rc_aberto": form, "telas_disponiveis": [{"id": _s(t.get("id"), 20), "titulo": _s(t.get("t"), 60)} for t in telas[:25] if isinstance(t, dict)]}, ensure_ascii=False)
  plano = ia(SYS_PLAN, usr, 50)
  usou_ia = isinstance(plano, dict)
  ferr = []
  if usou_ia:
   for f in (plano.get("ferramentas") or [])[:3]:
    if isinstance(f, dict) and f.get("nome") in TOOLS:
     ferr.append((f.get("nome"), f.get("args") if isinstance(f.get("args"), dict) else {}))
  resposta = _s((plano or {}).get("resposta"), 1500) if usou_ia else ""
  sugest = [_s(x, 80) for x in ((plano or {}).get("sugestoes") or [])[:4] if _s(x)] if usou_ia else []
  if not usou_ia:
   pl = pergunta.lower()
   mcod = _re.search(r"\b((?:rc|pac|rfq)-[a-z0-9\-]{4,})\b", pl)
   if _re.search(r"(gr[aá]fico|spend|gasto|gastos)", pl):
    ferr = [("cmd", {"c": "/mia spend"})]
   elif mcod and "rfq" in pl.replace(mcod.group(1), ""):
    ferr = [("cmd", {"c": "/rfq " + mcod.group(1).upper()})]
   elif mcod:
    ferr = [("cmd", {"c": "/rc " + mcod.group(1).upper()})]
   elif _re.search(r"\b(preciso|quero) (comprar|contratar|solicitar|abrir)|abrir (uma )?(rc|requisi)|nova (rc|requisi)", pl):
    ferr = [("abrir_rc", {"texto": pergunta})]
   elif _re.search(r"(rfq|cota[cç])", pl):
    ferr = [("cmd", {"c": "/rfq"})]
   elif _re.search(r"(rc|requisi)", pl):
    ferr = [("cmd", {"c": "/rc"})]
   else:
    out["erro"] = "ia_indisponivel"
    return out
  blocos = []
  resumo = []
  nomes = []
  for nome, args in ferr:
   try:
    r = TOOLS[nome](args)
   except Exception as e:
    r = {"tipo": "erro", "resposta": "Falha ao executar %s: %s" % (nome, str(e)[:80])}
   if not isinstance(r, dict):
    continue
   nomes.append(nome)
   t = r.get("tipo")
   if t == "ajuda":
    continue
   blocos.append(dict((k, v) for k, v in r.items() if k != "resposta" or t not in ("lista_rc", "lista_oc", "lista_rfq", "grafico", "abrir_rc", "preencher_rc", "abrir_tela")))
   if t in ("lista_rc", "lista_oc", "lista_rfq", "status_rfq", "status_rc", "spend", "grafico", "info", "erro"):
    resumo.append({"ferramenta": nome, "tipo": t, "texto": _s(r.get("resposta"), 300), "total": r.get("total"), "kpis": r.get("kpis"),
     "amostra": [dict((k, it.get(k)) for k in ("rc", "rfq", "oc", "item", "etapa", "situacao", "status", "valor_fmt", "solicitante", "fornecedor") if it.get(k) not in (None, "")) for it in (r.get("itens") or [])[:6]],
     "grafico": ({"titulo": r["grafico"]["titulo"], "labels": r["grafico"]["labels"][:8], "valores": r["grafico"]["series"][0]["valores"][:8]} if r.get("grafico") else None),
     "status": ({k: r.get(k) for k in ("rc", "etapa", "total_fmt", "aprovador", "solicitante")} if t == "status_rc" else None)})
  if resumo:
   SYS_RESP = ("Voce e a MIA. Escreva em pt-BR, direto, ate 5 linhas, uma resposta curta e util sobre os resultados abaixo (as tabelas e graficos ja aparecem para o usuario, nao repita todos os itens). "
    "Use SOMENTE os dados fornecidos; destaque 1-3 numeros ou pontos de atencao; use **negrito** para codigos e valores. Se nao houver dados, diga isso. "
    'Responda SOMENTE JSON: {"resposta":"..."}')
   rr = ia(SYS_RESP, _j.dumps({"pergunta": pergunta, "resultados": resumo}, ensure_ascii=False), 45)
   if isinstance(rr, dict) and _s(rr.get("resposta")):
    resposta = _s(rr.get("resposta"), 1500)
  if not resposta:
   partes = [x["texto"] for x in resumo if x.get("texto")]
   resposta = "\n".join(partes[:2]) if partes else ("Pronto." if blocos else "Não encontrei nada para isso no seu escopo.")
  if any(bl.get("tipo") == "abrir_rc" for bl in blocos) and not resposta:
   resposta = "Abri o formulário de nova requisição com o que entendi. Revise e envie."
  if not sugest:
   sugest = ["Gráfico de gasto por categoria", "Quais RCs estão em aprovação?", "Status das cotações abertas"]
  out["agente_json"] = _j.dumps({"resposta": resposta, "blocos": blocos, "sugestoes": sugest[:4], "ferramentas": nomes, "ia": bool(usou_ia)}, ensure_ascii=False)
  out["ok"] = "S"
 except Exception as e:
  out["erro"] = str(e)[:200]
 return out
resultado = logica(memoria)'''

AGENTE = _PRO + _HELPERS + _CMD + _AGENTE

if __name__ == "__main__":
    compile(AGENTE.split("\n", 1)[1], "<MiaAgente>", "exec")
    AGENTE.encode("cp1252")
    print("compile OK + cp1252 OK:", len(AGENTE), "bytes")
