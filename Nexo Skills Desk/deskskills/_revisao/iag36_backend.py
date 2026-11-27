"""IAG-36 — acao CadeiaAprovacaoRC no 8784 (guard 'qualquer', escopo verificado dentro:
solicitante da RC, aprovador efetivo/original, comprador ou master).
Monta a cadeia de aprovacao de uma RC/pacote a partir dos eventos da Table 21
(AprovadorIndicadoPendente / Delegacao / AprovadoPeloAprovadorIndicado /
ReprovadoPeloAprovadorIndicado / RCDestravada) e dos niveis seguintes de alcada
(Table 5 chave 70: Campo27 categoria, Campo29 equipe, Campo32 responsaveis)."""

CADEIA = '''#python,resultado!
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
  if nivel != "qualquer" and nivel not in perfis:
   return negar("Voce nao tem permissao para esta acao.")
  b["por"] = str(d.get("n", "")).strip()[:80]
  b["_email"] = email
  b["_nome"] = str(d.get("n", "")).strip()
  b["_alias"] = alias
  b["_perfis"] = sorted(perfis)
  return True

 r = _nx_guard(memoria, 'qualquer')
 if r is not True:
  return r
 import requests, json as _j, datetime
 b = memoria.get("BEGIN_init", {})
 token = memoria.get("PARSE_Authorization", {}).get("Authorization", "")
 H = {"Authorization": token, "Content-Type": "application/json"}
 out = {"ok": "N", "erro": "", "cadeia_json": "[]", "rc": "", "pacote": "", "status_rc": "", "etapa_atual": -1}
 def norm(s):
  return str(s or "").strip().lower()
 def agora():
  return datetime.datetime.now()
 def parse_dt(s):
  try:
   return datetime.datetime.strptime(str(s)[:19], "%Y-%m-%d %H:%M:%S")
  except Exception:
   return None
 def humano(delta):
  if delta is None:
   return ""
  seg = int(delta.total_seconds())
  if seg < 0:
   seg = 0
  dias = seg // 86400
  horas = (seg % 86400) // 3600
  mins = (seg % 3600) // 60
  if dias >= 1:
   return "%d dia%s" % (dias, "s" if dias != 1 else "") + (" e %dh" % horas if horas else "")
  if horas >= 1:
   return "%dh%02dmin" % (horas, mins)
  return "%d min" % mins
 try:
  alvo = str(b.get("rc_pacote") or b.get("rc") or b.get("chave") or "").strip()
  if not alvo:
   out["erro"] = "Informe a RC ou o pacote."
   return out
  r1 = requests.post("https://api.desk.ms/TablesMaestro1/lista", headers=H, json={"Pesquisa": alvo, "Ativo": "1"}, timeout=30)
  todos = (r1.json() or {}).get("root") or []
  rows = [x for x in todos if str(x.get("Campo52") or "") == alvo or str(x.get("Campo26") or "") == alvo]
  if not rows and alvo:
   rows = [x for x in todos if str(x.get("Chave")) == alvo]
  if not rows:
   out["erro"] = "RC/pacote nao encontrado."
   return out
  base = rows[0]
  pacote = str(base.get("Campo52") or base.get("Campo26") or "").strip()
  out["pacote"] = pacote
  out["rc"] = str(base.get("Campo26") or "")
  out["status_rc"] = str(base.get("Campo33") or "")
  categoria = str(base.get("Campo37") or "")
  valor_total = 0.0
  for x in rows:
   try:
    valor_total += float(str(x.get("Campo30") or "0").replace(",", "."))
   except Exception:
    pass
  email_sol = norm(base.get("Campo51"))
  nome_sol = norm(base.get("Campo32"))
  # eventos do pacote (e da RC avulsa)
  r2 = requests.post("https://api.desk.ms/TablesMaestro21/lista", headers=H, json={"Pesquisa": pacote, "Ativo": "1"}, timeout=30)
  ev_all = (r2.json() or {}).get("root") or []
  chaves_ev = set([pacote, str(base.get("Campo26") or "")])
  evs = [x for x in ev_all if str(x.get("Campo26") or "") in chaves_ev]
  evs.sort(key=lambda x: (str(x.get("Campo29", "")), int(x.get("Chave") or 0)))
  indicado = ""
  data_indicado = ""
  efetivo = ""
  delegado_por = ""
  decisao = ""
  decisao_quem = ""
  decisao_quando = ""
  decisao_motivo = ""
  destravado = None
  for a in evs:
   acao = str(a.get("Campo27") or "")
   if acao == "AprovadorIndicadoPendente":
    indicado = a.get("Campo28", "") or indicado
    data_indicado = a.get("Campo29", "") or data_indicado
    if not efetivo:
     efetivo = indicado
   elif acao == "Delegacao":
    try:
     det = _j.loads(a.get("Campo31") or "{}")
    except Exception:
     det = {}
    novo = det.get("delegado_para", "")
    if novo:
     delegado_por = a.get("Campo28", "") or efetivo or indicado
     efetivo = novo
   elif acao == "AprovadoPeloAprovadorIndicado":
    decisao = "aprovado"
    decisao_quem = a.get("Campo28", "")
    decisao_quando = a.get("Campo29", "")
   elif acao == "ReprovadoPeloAprovadorIndicado":
    decisao = "reprovado"
    decisao_quem = a.get("Campo28", "")
    decisao_quando = a.get("Campo29", "")
    decisao_motivo = a.get("Campo30", "")
   elif acao == "RCDestravada":
    try:
     det = _j.loads(a.get("Campo31") or "{}")
    except Exception:
     det = {}
    destravado = {"por": a.get("Campo28", ""), "quando": a.get("Campo29", ""), "motivo": a.get("Campo30", ""), "decisao": det.get("decisao", ""), "reatribuido": det.get("reatribuido", "")}
  # ESCOPO: solicitante, aprovador (indicado/efetivo/delegador), comprador, master
  _email = norm(b.get("_email"))
  _nome = norm(b.get("_nome"))
  _alias = norm(b.get("_alias"))
  _perfis = b.get("_perfis") or []
  env = set([x for x in [norm(indicado), norm(efetivo), norm(delegado_por)] if x])
  sol_set = set([x for x in [email_sol, nome_sol] if x])
  eu = set([x for x in [_email, _nome, _alias] if x])
  pode = ("master" in _perfis or "comprador" in _perfis or "superaprovador" in _perfis
          or bool(eu & sol_set) or bool(eu & env))
  if not pode:
   out["erro"] = "Voce nao tem acesso a cadeia desta RC."
   return out
  cadeia = []
  # etapa 1: aprovador indicado
  st = "pendente"
  quem = efetivo or indicado
  quando = ""
  motivo = ""
  nota = ""
  if delegado_por:
   nota = "delegado por " + delegado_por
   if decisao != "reprovado" and decisao != "aprovado":
    st = "delegado"
  if decisao == "aprovado":
   st = "aprovado"
   quem = decisao_quem or quem
   quando = decisao_quando
  elif decisao == "reprovado":
   st = "reprovado"
   quem = decisao_quem or quem
   quando = decisao_quando
   motivo = decisao_motivo
  if destravado:
   st = destravado.get("decisao") or "aprovado"
   quem = destravado.get("por") or quem
   quando = destravado.get("quando") or quando
   motivo = destravado.get("motivo") or motivo
   nota = ("aprovado por superaprovador" if (destravado.get("decisao") in ("aprovado", "")) else ("reatribuido por superaprovador" if destravado.get("reatribuido") else "reprovado por superaprovador"))
  cadeia.append({"etapa": "Aprovador indicado", "aprovador": quem or indicado or "(nao definido)", "status": st,
   "quando": quando, "motivo": motivo, "nota": nota, "data_inicio": data_indicado})
  # niveis seguintes de alcada (Table 5 chave 70)
  try:
   r5 = requests.post("https://api.desk.ms/TablesMaestro5/lista", headers=H, json={"Pesquisa": "", "Ativo": "1"}, timeout=30)
   t5 = (r5.json() or {}).get("root") or []
   cfg5 = t5[0] if t5 else {}
  except Exception:
   cfg5 = {}
  def sj(v, d):
   try:
    return _j.loads(v) if v else d
   except Exception:
    return d
  niveis = []
  for r in sj(cfg5.get("Campo27"), []):
   try:
    if norm(r.get("categoria")) == norm(categoria) and r.get("aprovador"):
     niveis.append({"etapa": "Alcada por categoria", "aprovador": r.get("aprovador"), "limite": r.get("limite", "")})
   except Exception:
    pass
  for r in sj(cfg5.get("Campo29"), []):
   try:
    if r.get("aprovador"):
     niveis.append({"etapa": "Alcada por equipe", "aprovador": r.get("aprovador"), "limite": r.get("limite", "")})
   except Exception:
    pass
  for r in sj(cfg5.get("Campo32"), []):
   try:
    nm = r.get("responsavel") or r.get("nome") or r.get("aprovador")
    if nm:
     niveis.append({"etapa": "Responsavel de alcada", "aprovador": nm, "limite": r.get("alcada", r.get("limite", "")), "escalar": r.get("escalar", "")})
   except Exception:
    pass
  rc_decidida = (decisao in ("aprovado", "reprovado")) or bool(destravado)
  for nv in niveis:
   # so entra na cadeia se o valor exceder o limite do nivel (quando houver)
   lim = nv.get("limite")
   incluir = True
   try:
    if lim not in (None, "", "0"):
     incluir = valor_total > float(str(lim).replace(",", "."))
   except Exception:
    incluir = True
   if not incluir:
    continue
   est = "pendente" if (rc_decidida and decisao != "reprovado") else ("aguardando" if not rc_decidida else "cancelado")
   cadeia.append({"etapa": nv["etapa"], "aprovador": nv["aprovador"], "status": est, "quando": "", "motivo": "", "nota": ("escalar" if nv.get("escalar") else ""), "data_inicio": ""})
  # etapa atual + tempo parado
  atual = -1
  for i, et in enumerate(cadeia):
   if et["status"] in ("pendente", "delegado", "aguardando"):
    atual = i
    break
  if atual >= 0:
   et = cadeia[atual]
   ini = parse_dt(et.get("data_inicio")) or parse_dt(data_indicado) or parse_dt(base.get("Campo34"))
   et["parado_ha"] = humano(agora() - ini) if ini else ""
   et["atual"] = True
  out["etapa_atual"] = atual
  out["valor_total"] = ("%.2f" % valor_total)
  out["cadeia_json"] = _j.dumps(cadeia, ensure_ascii=False)
  out["ok"] = "S"
 except Exception as e:
  out["erro"] = str(e)[:200]
 return out
resultado = logica(memoria)'''
