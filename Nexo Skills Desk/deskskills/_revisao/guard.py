"""Guard de contexto assinado (HMAC) para acoes sensiveis do 8784. O runtime do Maestro nao enxerga funcoes
de nivel de modulo dentro de logica(): tudo precisa ficar ANINHADO em logica()."""

GUARD = '''def _nx_guard(memoria, nivel):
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
    perfis.update([p for p in (dd.get("perfis") or []) if p in ("master", "comprador", "gestor")])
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
 if nivel == "gestor":
  nome = alias or str(d.get("n", "")).strip()
  for k in ("nome_aprovador", "aprovador", "aprovador_original"):
   if k in b:
    b[k] = nome
 return True
'''

NIVEIS = {
    "PARSE_SalvarComprador": "master", "PARSE_RemoverComprador": "master",
    "PARSE_ListarPerfis": "master", "PARSE_SalvarPerfil": "master",
    "PARSE_ListarPendenciasAprovadorIndicado": "gestor", "PARSE_AprovarRCIndicada": "gestor",
    "PARSE_ReprovarRCIndicada": "gestor", "PARSE_DelegarAprovacaoIndicada": "gestor",
}

def proteger(code, nivel):
    assert "_nx_guard" not in code
    head, rest = code.split("\n", 1)
    assert head.startswith("#python"), head
    marca = "def logica(memoria):\n"
    assert rest.count(marca) == 1
    nested = "\n".join((" " + ln if ln else ln) for ln in GUARD.split("\n"))
    chamada = " r = _nx_guard(memoria, %r)\n if r is not True:\n  return r\n" % nivel
    return head + "\n" + rest.replace(marca, marca + nested + "\n" + chamada, 1)

def aplicar(fluxo, base_fluxo, secret, masters):
    by = {b["name"]: b for b in fluxo["config"]}
    base = {b["name"]: b for b in base_fluxo["config"]}
    import perfis_backend
    perfis_backend.add_cases(fluxo)
    by = {b["name"]: b for b in fluxo["config"]}
    for nome, nivel in NIVEIS.items():
        src = by[nome]["jsonata"] if nome in ("PARSE_ListarPerfis", "PARSE_SalvarPerfil") else base[nome]["jsonata"]
        by[nome]["jsonata"] = proteger(src, nivel)
    pc = by["PARSE_Config28"]
    pc["jsonata"] = '{\n  "indice_chaves_28": {{CST_INDICE_CHAVES_28}},\n  "nx_secret": {{CST_NX_SECRET}},\n  "nx_masters": {{CST_NX_MASTERS}}\n}'
    pc["response_model"] = {"indice_chaves_28": "", "nx_secret": "", "nx_masters": ""}
    keys = {c["key"]: c for c in fluxo["constants"]}
    for k, v in (("CST_NX_SECRET", secret), ("CST_NX_MASTERS", masters)):
        if k in keys:
            keys[k]["value"] = v
        else:
            fluxo["constants"].append({"key": k, "value": v})
    return fluxo
