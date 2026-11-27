"""Acoes do portal master no 8784: configuracao do Nexo (flags) e base de fornecedores. Todas protegidas por guard 'master'."""

HDR = '''#python,resultado!
def logica(memoria):
 import requests, json as _j, datetime, re
 b = memoria.get("BEGIN_init", {})
 token = memoria.get("PARSE_Authorization", {}).get("Authorization", "")
 H = {"Authorization": token, "Content-Type": "application/json"}
 T = "https://api.desk.ms/TablesMaestro21"
 CLI = "https://api.desk.ms/Clientes"
 PERMITIDAS = ("aprovacao_gestor",)
 def cat_de(obs):
  m = re.search(r"Categoria:\\s*([^\\n\\r]+)", str(obs or ""), re.IGNORECASE)
  return m.group(1).strip() if m else ""
 def ler_cfg():
  r = requests.post(T + "/lista", headers=H, json={"Pesquisa": "CFG:", "Ativo": "1"}, timeout=40)
  ev = [x for x in ((r.json() or {}).get("root") or []) if x.get("Campo27") == "ConfigNexo" and str(x.get("Campo26", "")).startswith("CFG:")]
  ev.sort(key=lambda x: (str(x.get("Campo29", "")), int(x.get("Chave") or 0)))
  cfg = {}
  for x in ev:
   try:
    cfg[str(x.get("Campo26", ""))[4:]] = _j.loads(x.get("Campo31") or "{}")
   except Exception:
    pass
  return cfg
 def fornecedores():
  r = requests.post(CLI + "/lista", headers=H, json={"Pesquisa": "", "Ativo": "1", "Colunas": {"Chave": "on", "Fornecedor": "on", "Fantasia": "on", "RazaoSocial": "on", "Email": "on", "Cnpj": "on", "Observacoes": "on"}}, timeout=60)
  res = []
  for c in ((r.json() or {}).get("root") or []):
   if str(c.get("Fornecedor", "")).upper() != "S":
    continue
   res.append({"chave": str(c.get("Chave")), "nome": c.get("Fantasia", ""), "razao": c.get("RazaoSocial", ""), "email": c.get("Email", ""),
    "cnpj": c.get("Cnpj", ""), "categoria": cat_de(c.get("Observacoes"))})
  return res
'''

LER = HDR + '''
 out = {"ok": "N", "erro": "", "config_json": "{}"}
 try:
  out["config_json"] = _j.dumps(ler_cfg(), ensure_ascii=False)
  out["ok"] = "S"
 except Exception as e:
  out["erro"] = str(e)[:200]
 return out
resultado = logica(memoria)'''

SALVAR = HDR + '''
 out = {"ok": "N", "erro": ""}
 try:
  chave = str(b.get("chave", "")).strip()
  if chave not in PERMITIDAS:
   out["erro"] = "Configuracao desconhecida."
   return out
  ativo = "S" if str(b.get("ativo", "N")).upper() in ("S", "1", "TRUE", "ON") else "N"
  agora = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
  rr = requests.put(T, headers=H, json={"TTableMaestro": {"Chave": "", "Campo26": "CFG:" + chave, "Campo27": "ConfigNexo",
   "Campo28": str(b.get("por", ""))[:80], "Campo29": agora, "Campo30": "", "Campo31": _j.dumps({"ativo": ativo}, ensure_ascii=False)}}, timeout=30)
  if rr.status_code != 200 or "erro" in rr.text[:40]:
   out["erro"] = "Falha ao salvar: " + rr.text[:160]
   return out
  out["ok"] = "S"
 except Exception as e:
  out["erro"] = str(e)[:200]
 return out
resultado = logica(memoria)'''

LISTAR_FORN = HDR + '''
 out = {"ok": "N", "erro": "", "fornecedores_json": "[]"}
 try:
  out["fornecedores_json"] = _j.dumps(fornecedores(), ensure_ascii=False)
  out["ok"] = "S"
 except Exception as e:
  out["erro"] = str(e)[:200]
 return out
resultado = logica(memoria)'''

IMPORTAR_FORN = HDR + '''
 out = {"ok": "N", "erro": "", "criados": 0, "existentes": 0, "invalidos_json": "[]"}
 try:
  rows = b.get("linhas") or []
  if not isinstance(rows, list) or not rows:
   out["erro"] = "Nenhuma linha para importar."
   return out
  rows = rows[:40]
  ex = fornecedores()
  dig = lambda s: re.sub(r"\\D", "", str(s or ""))
  por_cnpj = set(dig(x["cnpj"]) for x in ex if dig(x["cnpj"]))
  por_mail = set(str(x["email"]).strip().lower() for x in ex if x["email"])
  por_nome = set(str(x["nome"]).strip().lower() for x in ex)
  inval = []
  for i, ln in enumerate(rows):
   if not isinstance(ln, dict):
    continue
   nome = str(ln.get("nome", "")).strip()[:120]
   email = str(ln.get("email", "")).strip()[:120]
   cnpj = dig(ln.get("cnpj"))
   cat = str(ln.get("categoria", "")).strip()[:80]
   if not nome:
    inval.append({"linha": ln.get("n", i + 1), "motivo": "Nome vazio"})
    continue
   if cnpj and len(cnpj) != 14:
    inval.append({"linha": ln.get("n", i + 1), "motivo": "CNPJ invalido: " + str(ln.get("cnpj"))[:20]})
    continue
   if email and "@" not in email:
    inval.append({"linha": ln.get("n", i + 1), "motivo": "E-mail invalido"})
    continue
   if (cnpj and cnpj in por_cnpj) or (email and email.lower() in por_mail) or nome.lower() in por_nome:
    out["existentes"] += 1
    continue
   mask = ("%s.%s.%s/%s-%s" % (cnpj[0:2], cnpj[2:5], cnpj[5:8], cnpj[8:12], cnpj[12:14])) if cnpj else ""
   tc = {"Chave": "", "Juridico": "S", "Fornecedor": "on", "Fantasia": nome, "RazaoSocial": nome, "Email": email, "Cnpj": mask}
   if cat:
    tc["Observacoes"] = "Categoria: " + cat
   rr = requests.put(CLI, headers=H, json={"TCliente": tc}, timeout=30)
   if rr.status_code == 200 and "erro" not in rr.text[:40].lower():
    out["criados"] += 1
    if cnpj:
     por_cnpj.add(cnpj)
    if email:
     por_mail.add(email.lower())
    por_nome.add(nome.lower())
   else:
    inval.append({"linha": ln.get("n", i + 1), "motivo": "Falha ao gravar: " + rr.text[:60]})
  out["invalidos_json"] = _j.dumps(inval, ensure_ascii=False)
  out["ok"] = "S"
 except Exception as e:
  out["erro"] = str(e)[:200]
 return out
resultado = logica(memoria)'''

CASES = [
    ("LerConfigNexo", LER, {"ok": "", "erro": "", "config_json": ""}),
    ("SalvarConfigNexo", SALVAR, {"ok": "", "erro": ""}),
    ("ListarFornecedores", LISTAR_FORN, {"ok": "", "erro": "", "fornecedores_json": ""}),
    ("ImportarFornecedores", IMPORTAR_FORN, {"ok": "", "erro": "", "criados": "", "existentes": "", "invalidos_json": ""}),
]


def add_cases(fluxo):
    import guard
    base = "BEGIN_init.PARSE_Config28.PARSE_Authorization.IF_Existe_Tipo_de_Acao.TRUE_Existe_Tipo_de_Acao"
    paths = fluxo["tree"].split(";")
    names = {b["name"]: b for b in fluxo["config"]}
    for acao, code, rm in CASES:
        code = guard.proteger(code, "master")
        if "PARSE_" + acao in names:
            names["PARSE_" + acao]["jsonata"] = code
            continue
        fluxo["config"].append({"name": "CASE_" + acao, "statement": '{{BEGIN_init.acao}}="%s"' % acao})
        fluxo["config"].append({"name": "PARSE_" + acao, "response_model": rm, "jsonata": code})
        paths.append(base + ".CASE_" + acao)
        paths.append(base + ".CASE_" + acao + ".PARSE_" + acao)
    fluxo["tree"] = ";".join(paths)
    return fluxo
