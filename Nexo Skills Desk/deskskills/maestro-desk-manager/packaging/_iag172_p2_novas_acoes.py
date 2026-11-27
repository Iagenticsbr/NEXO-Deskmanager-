"""IAG-172 passo 2: adiciona 3 acoes novas ao Maestro 8195 (aditivo, nenhum
bloco existente e alterado):
 - SalvarSetupRFQ: grava/atualiza o setup (cabecalho+colunas+modelo_base) no
   snapshot da RFQ (tabela 25), preservando os demais campos de config ja la.
 - SalvarTemplateSetup: cria/atualiza um template de setup reutilizavel
   (tabela 27, Nexo_RFQ_SetupTemplates).
 - ListarTemplatesSetup: lista os templates de setup ativos.

Segue o padrao ja confirmado (CASE_X + PARSE_X, filhos de TRUE_Existe_Tipo_de_Acao).

Uso: python _iag172_p2_novas_acoes.py [--apply]
"""
import json, base64, urllib.parse, datetime, os, sys, time, urllib.error, ast
from _dm_conn import login, api_post, raw_put, HOST_ENV

APPLY = "--apply" in sys.argv
CHAVE = "8195"

log = []
def L(m):
    log.append(m)
    print(m)

token = login()
raw = api_post(token, "/Maestro", {"Chave": CHAVE}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
d = json.loads(raw)
fluxo_str_orig = d["TMaestro"]["Fluxo"]
fluxo = json.loads(fluxo_str_orig)

ts = datetime.datetime.now().strftime("%Y%m%dT%H%M%S")
bkdir = os.path.join("backups", "IAG-172-P2-8195-%s" % ts)
os.makedirs(bkdir, exist_ok=True)
with open(os.path.join(bkdir, "maestro-8195-pre.json"), "w", encoding="utf-8") as f:
    json.dump(d, f, ensure_ascii=False, indent=2)
L("BACKUP salvo em %s" % bkdir)

nomes_antes = [b["name"] for b in fluxo["config"]]

BLOCOS_NOVOS = {
    "PARSE_SalvarSetupRFQ": '''#python,resultado!
def logica(memoria):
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

 import json as _j
 b = memoria.get("BEGIN_init", {})
 H = _api(memoria)
 out = {"ok": "N", "erro": ""}
 try:
  rfq = str(b.get("chaveRFQ", "")).strip()
  setup_json = str(b.get("setup", "")).strip()
  if not rfq:
   out["erro"] = "chaveRFQ obrigatoria"
   return out
  if not setup_json:
   out["erro"] = "setup obrigatorio (JSON)"
   return out
  try:
   setup_obj = _j.loads(setup_json)
  except Exception:
   out["erro"] = "setup nao e um JSON valido"
   return out
  existentes = [x for x in _rows(H, 25, rfq) if str(x.get("Campo26")) == rfq]
  if existentes:
   row = existentes[0]
   try:
    snap = _j.loads(row.get("Campo27") or "{}")
   except Exception:
    snap = {}
   snap["setup"] = setup_obj
   novo = {"Chave": row.get("Chave", ""), "Campo26": rfq, "Campo27": _j.dumps(snap, ensure_ascii=False),
    "Campo28": row.get("Campo28", "")}
  else:
   snap = {"setup": setup_obj}
   novo = {"Chave": "", "Campo26": rfq, "Campo27": _j.dumps(snap, ensure_ascii=False), "Campo28": ""}
  r = _put(H, 25, novo)
  out["ok"] = "S" if r.status_code == 200 else "N"
  if r.status_code != 200:
   out["erro"] = "Falha ao gravar setup (%d)" % r.status_code
 except Exception as e:
  out["erro"] = str(e)[:200]
 return out
resultado = logica(memoria)
''',
    "PARSE_SalvarTemplateSetup": '''#python,resultado!
def logica(memoria):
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

 import json as _j, datetime
 b = memoria.get("BEGIN_init", {})
 H = _api(memoria)
 out = {"ok": "N", "erro": ""}
 try:
  nome = str(b.get("nomeTemplate", "")).strip()
  categoria = str(b.get("categoriaTemplate", "")).strip()
  setup_json = str(b.get("setup", "")).strip()
  chave_edicao = str(b.get("chaveTemplate", "")).strip()
  if not nome:
   out["erro"] = "nomeTemplate obrigatorio"
   return out
  if not setup_json:
   out["erro"] = "setup obrigatorio (JSON)"
   return out
  try:
   _j.loads(setup_json)
  except Exception:
   out["erro"] = "setup nao e um JSON valido"
   return out
  agora = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
  row = {"Chave": chave_edicao, "Campo26": nome, "Campo27": categoria, "Campo28": setup_json, "Campo29": "S"}
  if not chave_edicao:
   row["Campo30"] = agora
  r = _put(H, 27, row)
  out["ok"] = "S" if r.status_code == 200 else "N"
  if r.status_code == 200 and not chave_edicao:
   out["chave"] = r.text.strip().strip(\'"\')
  if r.status_code != 200:
   out["erro"] = "Falha ao gravar template (%d)" % r.status_code
 except Exception as e:
  out["erro"] = str(e)[:200]
 return out
resultado = logica(memoria)
''',
    "PARSE_ListarTemplatesSetup": '''#python,resultado!
def logica(memoria):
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

 import json as _j
 H = _api(memoria)
 out = {"ok": "N", "erro": "", "templates_json": "[]"}
 try:
  rows = _rows(H, 27)
  templates = []
  for x in rows:
   if str(x.get("Campo29", "")).upper() == "S":
    templates.append({"chave": str(x.get("Chave", "")), "nome": x.get("Campo26", ""),
     "categoria": x.get("Campo27", ""), "setup": x.get("Campo28", ""), "criadoEm": x.get("Campo30", "")})
  out["ok"] = "S"
  out["templates_json"] = _j.dumps(templates, ensure_ascii=False)
 except Exception as e:
  out["erro"] = str(e)[:200]
 return out
resultado = logica(memoria)
''',
}

for nome, jsonata in BLOCOS_NOVOS.items():
    if nome in nomes_antes:
        L("Bloco '%s' ja existe -- pulando" % nome)
        continue
    fluxo["config"].append({"name": nome, "jsonata": jsonata})
    L("Bloco '%s' adicionado" % nome)
    ast.parse(jsonata.split("#python,resultado!\n", 1)[1])
    L("  sintaxe OK")

tree_itens = fluxo["tree"].split(";")
caminho_true = next((x for x in tree_itens if x.endswith(".TRUE_Existe_Tipo_de_Acao")), None)
assert caminho_true, "nao encontrei o caminho de TRUE_Existe_Tipo_de_Acao"

ACOES_MAP = {
    "SalvarSetupRFQ": "PARSE_SalvarSetupRFQ",
    "SalvarTemplateSetup": "PARSE_SalvarTemplateSetup",
    "ListarTemplatesSetup": "PARSE_ListarTemplatesSetup",
}
novos_trechos = []
for acao, parse_nome in ACOES_MAP.items():
    case_nome = "CASE_" + acao
    if case_nome not in nomes_antes:
        fluxo["config"].append({"name": case_nome, "statement": '{{BEGIN_init.acao}}="%s"' % acao})
        L("Bloco '%s' adicionado (statement)" % case_nome)
    caminho_case = caminho_true + "." + case_nome
    caminho_parse = caminho_case + "." + parse_nome
    if caminho_case not in tree_itens:
        novos_trechos.append(caminho_case)
    if caminho_parse not in tree_itens:
        novos_trechos.append(caminho_parse)

if novos_trechos:
    fluxo["tree"] = fluxo["tree"] + ";" + ";".join(novos_trechos)
    L("Tree estendida com %d caminhos novos" % len(novos_trechos))

# BEGIN_init.response_model ganha os campos novos usados pelas 3 acoes (aditivo)
bi = next(b for b in fluxo["config"] if b["name"] == "BEGIN_init")
for campo in ["setup", "nomeTemplate", "categoriaTemplate", "chaveTemplate"]:
    if campo not in bi["response_model"]:
        bi["response_model"][campo] = ""
L("BEGIN_init.response_model atualizado (%d campos)" % len(bi["response_model"]))

# ---------------------------------------------------------------------------
# TRAVAS
# ---------------------------------------------------------------------------
orig = json.loads(fluxo_str_orig)
by_name_orig = {b["name"]: b for b in orig["config"]}
for b in fluxo["config"]:
    if b["name"] in by_name_orig and b["name"] != "BEGIN_init":
        assert b == by_name_orig[b["name"]], "bloco existente '%s' foi modificado!" % b["name"]
L("TRAVA_OK: nenhum bloco pre-existente foi alterado (exceto BEGIN_init, aditivo)")
assert fluxo["tree"].startswith(orig["tree"]), "tree original foi alterada, nao so estendida!"
L("TRAVA_OK: tree original preservada, so estendida no final")
nomes_novo = set(b["name"] for b in fluxo["config"])
assert set(nomes_antes) <= nomes_novo, "algum bloco original desapareceu!"
L("TRAVA_OK: todos os %d blocos originais continuam presentes (total agora: %d)" % (len(nomes_antes), len(nomes_novo)))

fjson = json.dumps(fluxo, ensure_ascii=False)
json.loads(fjson)
fu = urllib.parse.quote(fjson, safe="")
fb64 = base64.b64encode(fu.encode()).decode()
rt = json.loads(urllib.parse.unquote(base64.b64decode(fb64).decode()))
assert rt == fluxo, "round-trip do base64 divergiu!"
L("TRAVA_OK: round-trip base64(urlencode(json)) confere. len_b64=%d" % len(fb64))

if not APPLY:
    L("\nDRY-RUN concluido. Nenhuma gravacao feita.")
    open("_iag172_p2.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(0)

dados = json.dumps({"TMaestro": {"Chave": CHAVE, "Fluxo": fb64, "Panel": "FluxoMConstrutor"}}, ensure_ascii=False)
body = "Dados=" + urllib.parse.quote(dados) + "&Menu=FluxoMConstrutor&App=Ticket"

sucesso = False
for tent in range(1, 26):
    try:
        resp = raw_put(token, "/Maestro", body, host=HOST_ENV)
        L("TENTATIVA %d -> 200 (resp=%s)" % (tent, resp[:60]))
        sucesso = True
        break
    except urllib.error.HTTPError as e:
        L("TENTATIVA %d -> HTTP-%d" % (tent, e.code))
        time.sleep(1 + tent * 0.4)

if not sucesso:
    L("FALHOU apos 25 tentativas. Nada foi corrompido.")
    open("_iag172_p2.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(1)

time.sleep(2)
raw2 = api_post(token, "/Maestro", {"Chave": CHAVE}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
f2 = json.loads(json.loads(raw2)["TMaestro"]["Fluxo"])
nomes2 = set(b["name"] for b in f2["config"])
faltando = [n for n in list(BLOCOS_NOVOS.keys()) + ["CASE_" + a for a in ACOES_MAP] if n not in nomes2]
L("VERIFICACAO: blocos_novos_presentes=%s total_blocos=%d" % (not faltando, len(nomes2)))
if faltando:
    L("FALTANDO: %s" % faltando)
open("_iag172_p2.txt", "w", encoding="utf-8").write("\n".join(log))
