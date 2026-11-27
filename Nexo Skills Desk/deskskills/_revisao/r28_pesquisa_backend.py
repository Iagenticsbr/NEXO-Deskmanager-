#python,resultado!
def logica(memoria):
__NX_GUARD__
 # =====================================================================
 # R28 Pesquisa de satisfacao do Nexo (acao PesquisaSatisfacao no 8784)
 # op: estado | responder | adiar | dispensar
 # Grava na Table 21 (eventos): Campo26 = "SATISF:<email>",
 #   Campo27 = "PesquisaSatisfacao" (resposta) ou "PesquisaSatisfacaoFlag" (adiar/nunca),
 #   Campo28 = nome, Campo29 = data/hora, Campo30 = ciclo (trimestre), Campo31 = json.
 # Qualquer usuario do Nexo (sessao assinada); so grava os proprios dados.
 # =====================================================================
 r = _nx_guard(memoria, 'qualquer')
 if r is not True:
  return r
 import requests, json as _j, datetime, re
 b = memoria.get("BEGIN_init", {}) or {}
 token = memoria.get("PARSE_Authorization", {}).get("Authorization", "")
 H = {"Authorization": token, "Content-Type": "application/json"}
 T = "https://api.desk.ms/TablesMaestro21"
 out = {"ok": "N", "erro": "", "pesquisa_json": ""}
 VERSAO = "1"
 ADIAR_HORAS = 24
 MODULOS = (
  ("rc", "Abertura de RC (formulário e MIA)", "solicitante"),
  ("minhas", "Minhas requisições", "solicitante"),
  ("mia", "MIA (assistente e comandos /)", "solicitante"),
  ("apr", "Minhas aprovações e ausência", "gestor"),
  ("alc", "Fila de RCs e alçada", "comprador"),
  ("rfq", "Cotações, propostas e OC", "comprador"),
  ("spend", "Spend (gastos)", "comprador"),
  ("torre", "Sala de comando (dashboards)", "master"),
  ("adm", "Administração e configurações", "master"),
 )
 try:
  email = str(b.get("_email") or "").strip().lower()
  nome = str(b.get("_alias") or b.get("_nome") or "").strip()[:160]
  perfis = set(b.get("_perfis") or []) | set(["solicitante"])
  if not email:
   out["erro"] = "Sessao sem e-mail."
   return out
  agora = datetime.datetime.now()
  ciclo = "%d-T%d" % (agora.year, (agora.month - 1) // 3 + 1)
  chave = "SATISF:" + email
  def meus_modulos():
   return [{"id": i, "nome": n} for i, n, p in MODULOS if p in perfis or "master" in perfis]
  def linhas():
   rr = requests.post(T + "/lista", headers=H, json={"Pesquisa": chave, "Ativo": "1"}, timeout=40)
   rs = [x for x in ((rr.json() or {}).get("root") or []) if str(x.get("Campo26", "")) == chave and str(x.get("Campo27", "")).startswith("PesquisaSatisfacao")]
   rs.sort(key=lambda x: (str(x.get("Campo29", "")), int(x.get("Chave") or 0)))
   return rs
  def gravar(tipo, det):
   det = dict(det); det.update({"perfis": sorted(perfis), "versao": VERSAO})
   rr = requests.put(T, headers=H, json={"TTableMaestro": {"Chave": "", "Campo26": chave, "Campo27": tipo, "Campo28": nome,
    "Campo29": agora.strftime("%Y-%m-%d %H:%M:%S"), "Campo30": ciclo, "Campo31": _j.dumps(det, ensure_ascii=False)[:3900]}}, timeout=30)
   if rr.status_code != 200 or "erro" in rr.text[:40]:
    raise RuntimeError("Falha ao salvar: " + rr.text[:160])
  def nota(v, lo, hi):
   try:
    n = int(str(v).strip())
   except Exception:
    return None
   return n if lo <= n <= hi else None
  op = str(b.get("op") or "estado").strip().lower()
  if op == "estado":
   rs = linhas()
   mostrar, motivo = "S", "pendente"
   for x in rs:
    tipo = str(x.get("Campo27"))
    try:
     dd = _j.loads(x.get("Campo31") or "{}")
    except Exception:
     dd = {}
    if tipo == "PesquisaSatisfacaoFlag" and dd.get("tipo") == "nunca":
     mostrar, motivo = "N", "nao_mostrar_novamente"
    elif tipo == "PesquisaSatisfacaoFlag" and dd.get("tipo") == "reativar":
     mostrar, motivo = "S", "pendente"
   if mostrar == "S" and any(str(x.get("Campo27")) == "PesquisaSatisfacao" and str(x.get("Campo30")) == ciclo for x in rs):
    mostrar, motivo = "N", "respondida_neste_ciclo"
   if mostrar == "S":
    for x in rs:
     if str(x.get("Campo27")) == "PesquisaSatisfacaoFlag":
      try:
       dd = _j.loads(x.get("Campo31") or "{}")
       quando = datetime.datetime.strptime(str(x.get("Campo29"))[:19], "%Y-%m-%d %H:%M:%S")
      except Exception:
       continue
      if dd.get("tipo") == "adiar" and (agora - quando).total_seconds() < ADIAR_HORAS * 3600:
       mostrar, motivo = "N", "adiada"
   out["pesquisa_json"] = _j.dumps({"mostrar": mostrar, "motivo": motivo, "ciclo": ciclo, "modulos": meus_modulos(), "nome": nome.split(" ")[0] if nome else ""}, ensure_ascii=False)
   out["ok"] = "S"
   return out
  if op in ("adiar", "dispensar"):
   gravar("PesquisaSatisfacaoFlag", {"tipo": "adiar" if op == "adiar" else "nunca", "ciclo": ciclo, "tela": str(b.get("tela") or "")[:40]})
   out["ok"] = "S"
   return out
  if op == "responder":
   rsp = b.get("respostas") or {}
   if isinstance(rsp, str):
    try:
     rsp = _j.loads(rsp)
    except Exception:
     rsp = {}
   if not isinstance(rsp, dict):
    rsp = {}
   geral = nota(rsp.get("geral"), 1, 5)
   nav = nota(rsp.get("navegacao"), 1, 5)
   if geral is None or nav is None:
    out["erro"] = "Responda pelo menos a satisfacao geral e a navegacao."
    return out
   permitidos = set(m["id"] for m in meus_modulos())
   mods = {}
   for k, v in (rsp.get("modulos") or {}).items() if isinstance(rsp.get("modulos"), dict) else []:
    k = str(k)[:20]
    if k in permitidos:
     n = nota(v, 0, 5)
     if n is not None:
      mods[k] = n
   coment = re.sub(r"[<>]", "", str(rsp.get("comentario") or "")).strip()[:1000]
   det = {"geral": geral, "navegacao": nav, "velocidade": nota(rsp.get("velocidade"), 1, 5), "nps": nota(rsp.get("nps"), 0, 10),
          "modulos": mods, "comentario": coment, "ciclo": ciclo}
   gravar("PesquisaSatisfacao", det)
   out["ok"] = "S"
   out["pesquisa_json"] = _j.dumps({"mostrar": "N", "motivo": "respondida_neste_ciclo", "ciclo": ciclo}, ensure_ascii=False)
   return out
  out["erro"] = "Operacao desconhecida."
 except Exception as e:
  out["erro"] = str(e)[:200]
 return out
resultado = logica(memoria)
