"""IAG-40 backend (Maestro 8784): acoes ListarMinhasRequisicoes e EditarRC.
Guard nivel 'qualquer' (qualquer usuario autenticado via ctx assinado) -- o backend
usa b["_email"]/b["_nome"] preenchidos pelo guard para restringir ao proprio usuario.
Reusa a regra de duplicidade de 30 dias do PARSE_App (deterministica: mesmo email +
mesmo nome de item dentro de janela de dias do Config_Alcada_RC Campo45/Campo46).
RC schema (Table 1): 26=cod RC, 27=item, 28=qtd, 29=urgencia, 30=valor, 31=cc,
32=solicitante, 33=status, 34=data, 35=need(AAAA-MM-DD), 48=justificativa, 49=obs,
51=email solicitante, 52=pacote. Table 21 = eventos/auditoria.
"""

STATUS_PENDENTES = ("Aberto", "Aguardando Aprovador Indicado")

LISTAR = '''#python,resultado!
def logica(memoria):
 import requests, json as _j
 b = memoria.get("BEGIN_init", {})
 token = memoria.get("PARSE_Authorization", {}).get("Authorization", "")
 H = {"Authorization": token, "Content-Type": "application/json"}
 out = {"ok": "N", "erro": "", "requisicoes_json": "[]"}
 try:
  email = str(b.get("_email", "")).strip().lower()
  nome = str(b.get("_nome", "")).strip().lower()
  if not email:
   out["erro"] = "Sessao sem e-mail; recarregue o Nexo."
   return out
  r1 = requests.post("https://api.desk.ms/TablesMaestro1/lista", headers=H, json={"Pesquisa": "", "Ativo": "1"}, timeout=40)
  rcs = (r1.json() or {}).get("root") or []
  r2 = requests.post("https://api.desk.ms/TablesMaestro21/lista", headers=H, json={"Pesquisa": "", "Ativo": "1"}, timeout=40)
  eventos = (r2.json() or {}).get("root") or []
  minhas = [r for r in rcs if str(r.get("Campo51", "")).strip().lower() == email or (nome and str(r.get("Campo32", "")).strip().lower() == nome)]
  trilha_por_pac = {}
  for a in eventos:
   pac = str(a.get("Campo26", ""))
   acao = str(a.get("Campo27", ""))
   if acao in ("AprovadorIndicadoPendente", "AprovadoPeloAprovadorIndicado", "ReprovadoPeloAprovadorIndicado", "Delegacao", "RCEditada", "AvisoAprovadorEdicao"):
    trilha_por_pac.setdefault(pac, []).append({"acao": acao, "por": a.get("Campo28", ""), "quando": a.get("Campo29", ""), "motivo": a.get("Campo30", "")})
  por_pac = {}
  for r in minhas:
   pac = str(r.get("Campo52") or r.get("Campo26") or "")
   g = por_pac.setdefault(pac, {"pacote": pac, "rc": r.get("Campo26", ""), "status": r.get("Campo33", ""), "data": r.get("Campo34", ""), "centro_custo": r.get("Campo31", ""), "urgencia": r.get("Campo29", ""), "need": r.get("Campo35", ""), "itens": [], "valor_total": 0.0})
   try:
    g["valor_total"] += float(str(r.get("Campo30", "0")).replace(",", "."))
   except Exception:
    pass
   g["itens"].append({"chave": str(r.get("Chave", "")), "rc": r.get("Campo26", ""), "item": r.get("Campo27", ""), "qtd": r.get("Campo28", ""), "unidade": r.get("Campo38", ""), "valor": r.get("Campo30", ""), "urgencia": r.get("Campo29", ""), "need": r.get("Campo35", ""), "centro_custo": r.get("Campo31", ""), "justificativa": r.get("Campo48", ""), "observacoes": r.get("Campo49", ""), "aprovador_indicado": r.get("Campo42", "")})
  saida = []
  for pac, g in por_pac.items():
   st = str(g["status"])
   g["pode_editar"] = st in ("Aberto", "Aguardando Aprovador Indicado")
   trilha = sorted(trilha_por_pac.get(pac, []), key=lambda x: str(x.get("quando", "")))
   et = []
   indic = next((t for t in trilha if t["acao"] == "AprovadorIndicadoPendente"), None)
   aprovado = next((t for t in trilha if t["acao"] == "AprovadoPeloAprovadorIndicado"), None)
   reprovado = next((t for t in trilha if t["acao"] == "ReprovadoPeloAprovadorIndicado"), None)
   if indic or st == "Aguardando Aprovador Indicado":
    sstat = "aprovado" if aprovado else ("reprovado" if reprovado else "pendente")
    et.append({"etapa": "Aprovador indicado", "quem": (indic or {}).get("por", g["itens"][0].get("aprovador_indicado", "")), "status": sstat, "quando": (aprovado or reprovado or indic or {}).get("quando", ""), "motivo": (reprovado or {}).get("motivo", "")})
   if st == "Aberto" and not indic:
    et.append({"etapa": "Em compras", "quem": "", "status": "pendente", "quando": "", "motivo": ""})
   g["trilha"] = et
   g["valor_total"] = "%.2f" % g["valor_total"]
   saida.append(g)
  saida.sort(key=lambda x: str(x.get("data", "")), reverse=True)
  out["requisicoes_json"] = _j.dumps(saida, ensure_ascii=False)
  out["ok"] = "S"
 except Exception as e:
  out["erro"] = str(e)[:200]
 return out
resultado = logica(memoria)'''

EDITAR = '''#python,resultado!
def logica(memoria):
 import requests, json as _j, datetime
 b = memoria.get("BEGIN_init", {})
 token = memoria.get("PARSE_Authorization", {}).get("Authorization", "")
 H = {"Authorization": token, "Content-Type": "application/json"}
 out = {"ok": "N", "erro": ""}
 def _norm_data(txt):
  import re
  s = str(txt or "").strip()
  if not s:
   return {"ok": True, "data": ""}
  hoje = datetime.date.today()
  m = re.match(r"^(\\d{4})-(\\d{1,2})-(\\d{1,2})$", s)
  if m:
   try:
    d = datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
   except ValueError:
    return {"ok": False, "erro": "Data invalida. Use dd/mm/aaaa."}
   if d < hoje:
    return {"ok": False, "erro": "A data de necessidade nao pode estar no passado."}
   return {"ok": True, "data": d.strftime("%Y-%m-%d")}
  m = re.fullmatch(r"(\\d{1,2})[/\\-.](\\d{1,2})(?:[/\\-.](\\d{2,4}))?", s)
  if m:
   a = int(m.group(1)); mm = int(m.group(2)); ano_s = m.group(3)
   if not ano_s:
    if a <= 12 and mm <= 12 and a != mm:
     return {"ok": "ambigua", "erro": "Data ambigua (" + s + "). Informe no formato dd/mm/aaaa."}
    ano = hoje.year
   else:
    ano = int(ano_s); ano = ano + 2000 if ano < 100 else ano
   try:
    d = datetime.date(ano, mm, a)
   except ValueError:
    return {"ok": False, "erro": "Data invalida. Use dd/mm/aaaa."}
   if not ano_s and d < hoje:
    try:
     d = datetime.date(ano + 1, mm, a)
    except ValueError:
     pass
   if d < hoje:
    return {"ok": False, "erro": "A data de necessidade nao pode estar no passado."}
   return {"ok": True, "data": d.strftime("%Y-%m-%d")}
  return {"ok": False, "erro": "Nao entendi a data. Use dd/mm/aaaa."}
 try:
  email = str(b.get("_email", "")).strip().lower()
  if not email:
   out["erro"] = "Sessao sem e-mail; recarregue o Nexo."
   return out
  chave = str(b.get("chave", "")).strip()
  if not chave:
   out["erro"] = "chave da RC obrigatoria"
   return out
  r1 = requests.post("https://api.desk.ms/TablesMaestro1/lista", headers=H, json={"Pesquisa": "", "Ativo": "1"}, timeout=40)
  rcs = (r1.json() or {}).get("root") or []
  rows = [x for x in rcs if str(x.get("Chave", "")) == chave]
  if not rows:
   out["erro"] = "RC nao encontrada"
   return out
  row = rows[0]
  if str(row.get("Campo51", "")).strip().lower() != email:
   out["erro"] = "Voce so pode editar as suas proprias requisicoes."
   return out
  status = str(row.get("Campo33", "")).strip()
  if status not in ("Aberto", "Aguardando Aprovador Indicado"):
   out["erro"] = "Esta RC ja foi " + ("aprovada" if "provad" in status.lower() and "repr" not in status.lower() else ("reprovada" if "repr" in status.lower() else ("processada (" + status + ")"))) + " e nao pode mais ser editada."
   return out
  p = b.get("alteracoes") or {}
  if not isinstance(p, dict):
   p = {}
  antes = {"item": row.get("Campo27", ""), "qtd": row.get("Campo28", ""), "valor": row.get("Campo30", ""), "urgencia": row.get("Campo29", ""), "need": row.get("Campo35", ""), "centro_custo": row.get("Campo31", ""), "justificativa": row.get("Campo48", "")}
  novo = dict(row)
  if "item" in p and str(p["item"]).strip():
   novo["Campo27"] = str(p["item"]).strip()[:250]
  if "qtd" in p and str(p["qtd"]).strip():
   novo["Campo28"] = str(p["qtd"]).replace(",", ".").strip()[:40]
  if "valor" in p and str(p["valor"]).strip():
   novo["Campo30"] = str(p["valor"]).replace(",", ".").strip()[:40]
  if "urgencia" in p:
   u = str(p["urgencia"]).strip().lower()
   if u in ("baixa", "media", "alta", "critica"):
    novo["Campo29"] = u
  if "centro_custo" in p and str(p["centro_custo"]).strip():
   novo["Campo31"] = str(p["centro_custo"]).strip()[:100]
  if "justificativa" in p:
   novo["Campo48"] = str(p["justificativa"]).strip()[:3000]
  if "need" in p and str(p.get("need", "")).strip():
   nd = _norm_data(p["need"])
   if nd.get("ok") is not True:
    out["erro"] = nd.get("erro") or "Data de necessidade invalida."
    return out
   if nd.get("data"):
    novo["Campo35"] = nd["data"]
  nome_item = str(novo.get("Campo27", "")).strip().lower()
  try:
   cfgr = requests.post("https://api.desk.ms/TablesMaestro5/lista", headers=H, json={"Pesquisa": "", "Ativo": "1"}, timeout=30)
   cfgs = (cfgr.json() or {}).get("root") or []
   cfg_alc = next((x for x in cfgs if str(x.get("Campo70", "")).strip() == "70"), (cfgs[0] if cfgs else {}))
  except Exception:
   cfg_alc = {}
  dup_on = str(cfg_alc.get("Campo45", "")).strip().upper() in ("S", "ON", "1", "SIM")
  if dup_on and str(b.get("forcar_duplicata", "")).strip().upper() != "S":
   try:
    janela = int(str(cfg_alc.get("Campo46") or "30"))
   except Exception:
    janela = 30
   hoje = datetime.date.today()
   dups = []
   for x in rcs:
    if str(x.get("Chave", "")) == chave:
     continue
    if str(x.get("Campo51", "")).strip().lower() != email:
     continue
    if str(x.get("Campo27", "")).strip().lower() != nome_item:
     continue
    try:
     dprev = datetime.datetime.strptime(str(x.get("Campo34", ""))[:10], "%Y-%m-%d").date()
    except Exception:
     continue
    if (hoje - dprev).days <= janela:
     dups.append({"rc": x.get("Campo26", ""), "data": x.get("Campo34", ""), "status": x.get("Campo33", "")})
     break
   if dups:
    out["erro"] = "Ja existe uma RC parecida nos ultimos " + str(janela) + " dias. Reenvie com forcar_duplicata=\\"S\\" para editar mesmo assim."
    out["duplicata_detectada"] = True
    out["duplicatas_json"] = _j.dumps(dups, ensure_ascii=False)
    return out
  rr = requests.put("https://api.desk.ms/TablesMaestro1", headers=H, json={"TTableMaestro": novo}, timeout=40)
  if rr.status_code != 200:
   out["erro"] = "Falha ao salvar: " + rr.text[:160]
   return out
  depois = {"item": novo.get("Campo27", ""), "qtd": novo.get("Campo28", ""), "valor": novo.get("Campo30", ""), "urgencia": novo.get("Campo29", ""), "need": novo.get("Campo35", ""), "centro_custo": novo.get("Campo31", ""), "justificativa": novo.get("Campo48", "")}
  mudou = {k: {"de": antes[k], "para": depois[k]} for k in antes if str(antes[k]) != str(depois[k])}
  pac = str(row.get("Campo52") or row.get("Campo26") or "")
  agora = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
  requests.put("https://api.desk.ms/TablesMaestro21", headers=H, json={"TTableMaestro": {"Chave": "",
   "Campo26": pac, "Campo27": "RCEditada", "Campo28": str(b.get("_nome", "")) or email, "Campo29": agora,
   "Campo30": "", "Campo31": _j.dumps({"rc": row.get("Campo26", ""), "chave": chave, "mudancas": mudou}, ensure_ascii=False)[:4000]}}, timeout=30)
  aprovador = str(row.get("Campo42", "")).strip()
  if aprovador and status == "Aguardando Aprovador Indicado":
   requests.put("https://api.desk.ms/TablesMaestro21", headers=H, json={"TTableMaestro": {"Chave": "",
    "Campo26": pac, "Campo27": "AvisoAprovadorEdicao", "Campo28": aprovador, "Campo29": agora, "Campo30": "",
    "Campo31": _j.dumps({"rc": row.get("Campo26", ""), "editada_por": str(b.get("_nome", "")) or email, "campos": list(mudou.keys())}, ensure_ascii=False)[:2000]}}, timeout=30)
  out["ok"] = "S"
  out["mudancas_json"] = _j.dumps(mudou, ensure_ascii=False)
  out["aprovador_avisado"] = "S" if (aprovador and status == "Aguardando Aprovador Indicado") else "N"
 except Exception as e:
  out["erro"] = str(e)[:200]
 return out
resultado = logica(memoria)'''
