"""IAG-182 — Ausencia temporaria com delegacao (Maestro 8784).
Eventos Table 21: chave 'AUSENCIA:<email_do_titular>', acao 'Ausencia', Campo28=titular(nome),
Campo29=datetime, Campo31=JSON {inicio:'YYYY-MM-DD', fim:'YYYY-MM-DD', delegado:'Nome',
delegado_email:'', ativo:'S'/'N', titular_nome:'', titular_email:''}. Ultimo evento por chave vale.
A resolucao do aprovador efetivo e feita por DATA no leitor (sem cron)."""

# Guard header reused (nivel passado por acao). Mesmo _nx_guard dos demais blocos (inclui superaprovador).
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
  if nivel != "qualquer" and nivel not in perfis:
   return negar("Voce nao tem permissao para esta acao.")
  b["por"] = str(d.get("n", "")).strip()[:80]
  b["_email"] = email
  b["_nome"] = str(d.get("n", "")).strip()
  b["_alias"] = alias
  b["_perfis"] = sorted(perfis)
  return True

'''

SALVAR = GUARD + ''' r = _nx_guard(memoria, 'gestor')
 if r is not True:
  return r
 import requests, json as _j, datetime
 b = memoria.get("BEGIN_init", {})
 token = memoria.get("PARSE_Authorization", {}).get("Authorization", "")
 H = {"Authorization": token, "Content-Type": "application/json"}
 T = "https://api.desk.ms/TablesMaestro21"
 out = {"ok": "N", "erro": ""}
 try:
  titular_email = str(b.get("_email") or "").strip().lower()
  titular_nome = str(b.get("_alias") or b.get("_nome") or "").strip()
  inicio = str(b.get("inicio") or "").strip()[:10]
  fim = str(b.get("fim") or "").strip()[:10]
  delegado = str(b.get("delegado") or "").strip()
  delegado_email = str(b.get("delegado_email") or "").strip().lower()
  def vd(s):
   try:
    datetime.datetime.strptime(s, "%Y-%m-%d")
    return True
   except Exception:
    return False
  if not titular_email:
   out["erro"] = "Sessao sem e-mail."
   return out
  if not vd(inicio) or not vd(fim):
   out["erro"] = "Informe inicio e fim no formato aaaa-mm-dd."
   return out
  if fim < inicio:
   out["erro"] = "A data final nao pode ser anterior ao inicio."
   return out
  if not delegado:
   out["erro"] = "Informe o delegado."
   return out
  if delegado.strip().lower() == titular_nome.strip().lower() or (delegado_email and delegado_email == titular_email):
   out["erro"] = "O delegado nao pode ser voce mesmo."
   return out
  det = {"inicio": inicio, "fim": fim, "delegado": delegado, "delegado_email": delegado_email,
   "ativo": "S", "titular_nome": titular_nome, "titular_email": titular_email}
  rr = requests.put(T, headers=H, json={"TTableMaestro": {"Chave": "", "Campo26": "AUSENCIA:" + titular_email,
   "Campo27": "Ausencia", "Campo28": titular_nome, "Campo29": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
   "Campo30": "", "Campo31": _j.dumps(det, ensure_ascii=False)}}, timeout=30)
  if rr.status_code != 200 or "erro" in rr.text[:40]:
   out["erro"] = "Falha ao salvar: " + rr.text[:160]
   return out
  # transferir pendencias abertas: registra aviso por pacote onde o titular e aprovador efetivo
  try:
   r1 = requests.post("https://api.desk.ms/TablesMaestro1/lista", headers=H, json={"Pesquisa": "Aguardando Aprovador Indicado", "Ativo": "1"}, timeout=30)
   rcs = [x for x in ((r1.json() or {}).get("root") or []) if str(x.get("Campo33", "")) == "Aguardando Aprovador Indicado"]
   r2 = requests.post(T + "/lista", headers=H, json={"Pesquisa": "", "Ativo": "1"}, timeout=40)
   aud = sorted(((r2.json() or {}).get("root") or []), key=lambda x: str(x.get("Campo29", "")))
   efet = {}
   for a in aud:
    if str(a.get("Campo27")) not in ("AprovadorIndicadoPendente", "Delegacao"):
     continue
    pac = str(a.get("Campo26", ""))
    if str(a.get("Campo27")) == "AprovadorIndicadoPendente":
     efet[pac] = a.get("Campo28", "")
    else:
     try:
      efet[pac] = _j.loads(a.get("Campo31") or "{}").get("delegado_para", efet.get(pac, ""))
     except Exception:
      pass
   transf = 0
   for rc in rcs:
    pac = str(rc.get("Campo52") or rc.get("Campo26") or "")
    ap = str(efet.get(pac, "")).strip().lower()
    sol = str(rc.get("Campo51", "")).strip().lower()
    sol_n = str(rc.get("Campo32", "")).strip().lower()
    if ap and ap == titular_nome.strip().lower():
     if delegado.strip().lower() in (sol, sol_n) or (delegado_email and delegado_email == sol):
      continue
     requests.put(T, headers=H, json={"TTableMaestro": {"Chave": "", "Campo26": pac, "Campo27": "AvisoAusenciaTransferida",
      "Campo28": titular_nome, "Campo29": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "Campo30": "",
      "Campo31": _j.dumps({"delegado": delegado, "ate": fim}, ensure_ascii=False)}}, timeout=30)
     transf += 1
   out["transferidas"] = transf
  except Exception as e2:
   out["transferidas"] = 0
   out["aviso"] = str(e2)[:120]
  out["ok"] = "S"
 except Exception as e:
  out["erro"] = str(e)[:200]
 return out
resultado = logica(memoria)'''

LISTAR = GUARD + ''' r = _nx_guard(memoria, 'gestor')
 if r is not True:
  return r
 import requests, json as _j, datetime
 b = memoria.get("BEGIN_init", {})
 token = memoria.get("PARSE_Authorization", {}).get("Authorization", "")
 H = {"Authorization": token, "Content-Type": "application/json"}
 T = "https://api.desk.ms/TablesMaestro21"
 out = {"ok": "N", "erro": "", "ausencia_json": "{}", "ativa": "N"}
 try:
  titular_email = str(b.get("_email") or "").strip().lower()
  r = requests.post(T + "/lista", headers=H, json={"Pesquisa": "AUSENCIA:" + titular_email, "Ativo": "1"}, timeout=30)
  linhas = [x for x in ((r.json() or {}).get("root") or []) if str(x.get("Campo27")) == "Ausencia" and str(x.get("Campo26", "")) == "AUSENCIA:" + titular_email]
  linhas.sort(key=lambda x: (str(x.get("Campo29", "")), int(x.get("Chave") or 0)))
  hoje = datetime.date.today().strftime("%Y-%m-%d")
  cur = {}
  if linhas:
   try:
    cur = _j.loads(linhas[-1].get("Campo31") or "{}")
   except Exception:
    cur = {}
  ativa = "N"
  if cur and str(cur.get("ativo", "S")).upper() != "N" and str(cur.get("inicio", "")) <= hoje <= str(cur.get("fim", "")):
   ativa = "S"
  out["ausencia_json"] = _j.dumps(cur, ensure_ascii=False)
  out["ativa"] = ativa
  out["hoje"] = hoje
  out["ok"] = "S"
 except Exception as e:
  out["erro"] = str(e)[:200]
 return out
resultado = logica(memoria)'''

CANCELAR = GUARD + ''' r = _nx_guard(memoria, 'gestor')
 if r is not True:
  return r
 import requests, json as _j, datetime
 b = memoria.get("BEGIN_init", {})
 token = memoria.get("PARSE_Authorization", {}).get("Authorization", "")
 H = {"Authorization": token, "Content-Type": "application/json"}
 T = "https://api.desk.ms/TablesMaestro21"
 out = {"ok": "N", "erro": ""}
 try:
  titular_email = str(b.get("_email") or "").strip().lower()
  titular_nome = str(b.get("_alias") or b.get("_nome") or "").strip()
  r = requests.post(T + "/lista", headers=H, json={"Pesquisa": "AUSENCIA:" + titular_email, "Ativo": "1"}, timeout=30)
  linhas = [x for x in ((r.json() or {}).get("root") or []) if str(x.get("Campo27")) == "Ausencia" and str(x.get("Campo26", "")) == "AUSENCIA:" + titular_email]
  linhas.sort(key=lambda x: (str(x.get("Campo29", "")), int(x.get("Chave") or 0)))
  cur = {}
  if linhas:
   try:
    cur = _j.loads(linhas[-1].get("Campo31") or "{}")
   except Exception:
    cur = {}
  cur["ativo"] = "N"
  requests.put(T, headers=H, json={"TTableMaestro": {"Chave": "", "Campo26": "AUSENCIA:" + titular_email,
   "Campo27": "Ausencia", "Campo28": titular_nome, "Campo29": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
   "Campo30": "cancelada", "Campo31": _j.dumps(cur, ensure_ascii=False)}}, timeout=30)
  out["ok"] = "S"
 except Exception as e:
  out["erro"] = str(e)[:200]
 return out
resultado = logica(memoria)'''
