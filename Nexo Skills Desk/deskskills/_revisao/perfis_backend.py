"""Acoes de perfis no Maestro 8784. Persistencia: Table 21 (auditoria), log de eventos acao='PerfilAcesso'
(o ultimo evento por e-mail vale; o historico e a trilha de auditoria de quem liberou o que)."""

PERFIS_HDR = '''#python,resultado!
def logica(memoria):
 import requests, json as _j, datetime
 b = memoria.get("BEGIN_init", {})
 token = memoria.get("PARSE_Authorization", {}).get("Authorization", "")
 H = {"Authorization": token, "Content-Type": "application/json"}
 T = "https://api.desk.ms/TablesMaestro21"
 VALIDOS = ("master", "comprador", "gestor")
 def ler():
  r = requests.post(T + "/lista", headers=H, json={"Pesquisa": "", "Ativo": "1"}, timeout=40)
  linhas = [x for x in ((r.json() or {}).get("root") or []) if str(x.get("Campo27", "")) == "PerfilAcesso" and str(x.get("Campo26", "")).startswith("PERFIL:")]
  linhas.sort(key=lambda x: (str(x.get("Campo29", "")), int(x.get("Chave") or 0)))
  por_email = {}
  for x in linhas:
   try:
    d = _j.loads(x.get("Campo31") or "{}")
   except Exception:
    d = {}
   em = str(x.get("Campo26", ""))[7:].strip().lower()
   por_email[em] = {"email": em, "nome": d.get("nome", ""), "chave_operador": str(d.get("chave_operador", "")),
    "perfis": [p for p in (d.get("perfis") or []) if p in VALIDOS], "ativo": d.get("ativo", "S") != "N", "alias": d.get("alias", ""),
    "atualizado_em": x.get("Campo29", ""), "atualizado_por": x.get("Campo28", "")}
  return list(por_email.values())
'''

LISTAR = PERFIS_HDR + '''
 out = {"ok": "N", "erro": "", "perfis_json": "[]"}
 try:
  out["perfis_json"] = _j.dumps(ler(), ensure_ascii=False)
  out["ok"] = "S"
 except Exception as e:
  out["erro"] = str(e)[:200]
 return out
resultado = logica(memoria)'''

SALVAR = PERFIS_HDR + '''
 out = {"ok": "N", "erro": "", "chave": ""}
 try:
  email = str(b.get("email", "")).strip().lower()
  nome = str(b.get("nome", "")).strip()
  op = str(b.get("chave_operador", "")).strip()
  perfis = [p for p in (b.get("perfis") or []) if p in VALIDOS]
  por = str(b.get("por", "")).strip()[:80]
  ativo = "N" if str(b.get("ativo", "S")).upper() == "N" else "S"
  if "@" not in email:
   out["erro"] = "Informe um e-mail valido."
   return out
  todos = ler()
  atual = next((x for x in todos if x["email"] == email), None)
  masters_depois = [x for x in todos if x["ativo"] and "master" in x["perfis"] and x["email"] != email]
  if ativo == "S" and "master" in perfis:
   masters_depois.append({"email": email})
  if not masters_depois:
   out["erro"] = "Precisa existir ao menos um responsavel com acesso a Torre de Controle (master)."
   return out
  agora = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
  det = {"nome": nome or (atual or {}).get("nome", ""), "chave_operador": op or (atual or {}).get("chave_operador", ""), "perfis": perfis, "ativo": ativo,
   "alias": str(b.get("alias", (atual or {}).get("alias", ""))).strip()[:80]}
  rr = requests.put(T, headers=H, json={"TTableMaestro": {"Chave": "", "Campo26": "PERFIL:" + email, "Campo27": "PerfilAcesso",
   "Campo28": por, "Campo29": agora, "Campo30": "", "Campo31": _j.dumps(det, ensure_ascii=False)}}, timeout=30)
  if rr.status_code != 200 or "erro" in rr.text[:40]:
   out["erro"] = "Falha ao salvar: " + rr.text[:160]
   return out
  out["ok"] = "S"
  out["chave"] = rr.text.strip().strip(chr(34))
 except Exception as e:
  out["erro"] = str(e)[:200]
 return out
resultado = logica(memoria)'''

CASES = [
    ("ListarPerfis", LISTAR, {"ok": "", "erro": "", "perfis_json": ""}),
    ("SalvarPerfil", SALVAR, {"ok": "", "erro": "", "chave": ""}),
]

def add_cases(fluxo):
    base = "BEGIN_init.PARSE_Config28.PARSE_Authorization.IF_Existe_Tipo_de_Acao.TRUE_Existe_Tipo_de_Acao"
    paths = fluxo["tree"].split(";")
    names = {b["name"]: b for b in fluxo["config"]}
    for acao, code, rm in CASES:
        if "PARSE_" + acao in names:
            names["PARSE_" + acao]["jsonata"] = code
            continue
        fluxo["config"].append({"name": "CASE_" + acao, "statement": '{{BEGIN_init.acao}}="%s"' % acao})
        fluxo["config"].append({"name": "PARSE_" + acao, "response_model": rm, "jsonata": code})
        paths.append(base + ".CASE_" + acao)
        paths.append(base + ".CASE_" + acao + ".PARSE_" + acao)
    fluxo["tree"] = ";".join(paths)
    return fluxo
