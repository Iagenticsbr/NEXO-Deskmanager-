"""IAG-38 - Parte 2: adiciona as acoes de negocio ao Maestro 'Nexo - Central
de Compradores' (chave 008784).

Acoes (CASE_/PARSE_, filhas de TRUE_Existe_Tipo_de_Acao, mesmo padrao do
resto do sistema):
  ListarCompradoresConfig -> le Nexo_Compradores_Config (tabela 28) + enriquece
    com nome/email atuais de /Operadores/lista (nao so o cache) + lista de
    categorias distintas ja usadas em RC/RFQ (Table 1, Campo37) + lista de
    Grupos reais do Desk (/Grupos/lista) -- junta tudo que a UI precisa num
    unico payload.
  SalvarComprador -> upsert por chave_operador (busca a linha existente pelo
    ChaveOperador; se achar, atualiza; se nao, cria). Recebe categorias
    (array de {categoria, padrao}) e times (array de nomes).
  RemoverComprador -> marca Ativo=N (soft delete, nao exclui o registro).

Garante tambem a REGRA "so 1 comprador padrao por categoria": ao salvar um
comprador com padrao=true numa categoria, desmarca o padrao=true de QUALQUER
outro comprador na mesma categoria (evita ambiguidade na roteirização,
2o Pronto-quando da spec: "define o comprador padrao por categoria quando
houver mais de um").

Uso:
  python _iag38_p2_acoes.py            -> dry-run (nao grava)
  python _iag38_p2_acoes.py --apply    -> aplica de fato
"""
import json, base64, urllib.parse, datetime, os, sys, time, urllib.error, http.client, ast
from _dm_conn import login, api_post, raw_put, HOST_ENV

APPLY = "--apply" in sys.argv
CHAVE = "008784"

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
bkdir = os.path.join("backups", "IAG-38-P2-008784-%s" % ts)
os.makedirs(bkdir, exist_ok=True)
with open(os.path.join(bkdir, "maestro-008784-pre.json"), "w", encoding="utf-8") as f:
    json.dump(d, f, ensure_ascii=False, indent=2)
L("BACKUP salvo em %s" % bkdir)

sig_blocos_antes = [b.get("name") for b in fluxo["config"]]
orig = json.loads(fluxo_str_orig)

tree_itens = fluxo["tree"].split(";")
caminho_true = next((x for x in tree_itens if x.endswith(".TRUE_Existe_Tipo_de_Acao")), None)
assert caminho_true, "nao encontrei TRUE_Existe_Tipo_de_Acao na tree"

def add_acao(nome_acao, nome_case, nome_parse, jsonata, response_model):
    global fluxo
    blocos_locais = {b["name"]: b for b in fluxo["config"]}
    if nome_parse not in blocos_locais:
        fluxo["config"].append({"name": nome_case, "statement": '{{BEGIN_init.acao}}="%s"' % nome_acao})
        fluxo["config"].append({"name": nome_parse, "jsonata": jsonata, "response_model": response_model})
        L("Blocos '%s'/'%s' adicionados" % (nome_case, nome_parse))
    else:
        L("Bloco '%s' ja existe -- pulando" % nome_parse)
    tree_atual = fluxo["tree"].split(";")
    caminho_case = caminho_true + "." + nome_case
    caminho_parse = caminho_case + "." + nome_parse
    if caminho_case not in tree_atual:
        fluxo["tree"] += ";" + caminho_case
    if caminho_parse not in fluxo["tree"].split(";"):
        fluxo["tree"] += ";" + caminho_parse

# ---------------------------------------------------------------------------
# ListarCompradoresConfig
# ---------------------------------------------------------------------------
JS_LISTAR = '''#python,resultado!
def logica(memoria):
 import requests, json as _j
 token = memoria.get("PARSE_Authorization", {}).get("Authorization", "")
 H = {"Authorization": token, "Content-Type": "application/json"}
 out = {"ok": "N", "erro": "", "compradores_json": "[]", "categorias_json": "[]", "grupos_json": "[]"}
 try:
  r = requests.post("https://api.desk.ms/TablesMaestro28/lista", headers=H, json={"Pesquisa": "", "Ativo": "1"}, timeout=30)
  linhas = (r.json() or {}).get("root") or []
  compradores = []
  for x in linhas:
   if str(x.get("Campo31", "S")).upper() == "N":
    continue
   try:
    cats = _j.loads(x.get("Campo29") or "[]")
   except Exception:
    cats = []
   try:
    tms = _j.loads(x.get("Campo30") or "[]")
   except Exception:
    tms = []
   compradores.append({"chave": str(x.get("Chave")), "chave_operador": x.get("Campo26", ""),
    "nome": x.get("Campo27", ""), "email": x.get("Campo28", ""), "categorias": cats, "times": tms,
    "atualizado_em": x.get("Campo32", "")})
  out["compradores_json"] = _j.dumps(compradores, ensure_ascii=False)

  # categorias distintas ja usadas em RC (Table 1, Campo37) -- popula o seletor
  r2 = requests.post("https://api.desk.ms/TablesMaestro1/lista", headers=H, json={"Pesquisa": "", "Ativo": "1"}, timeout=30)
  rcs = (r2.json() or {}).get("root") or []
  cats_rc = sorted(set(str(x.get("Campo37") or "").strip() for x in rcs if str(x.get("Campo37") or "").strip()))
  out["categorias_json"] = _j.dumps(cats_rc, ensure_ascii=False)

  # grupos (times) reais do Desk
  r3 = requests.post("https://api.desk.ms/Grupos/lista", headers=H, json={"Pesquisa": "", "Ativo": "1"}, timeout=30)
  grupos = [{"chave": str(g.get("Chave")), "nome": g.get("Nome", "")} for g in ((r3.json() or {}).get("root") or [])]
  out["grupos_json"] = _j.dumps(grupos, ensure_ascii=False)

  # categorias sem comprador (alerta -- 3o Pronto-quando da spec: "mostrar
  # como alerta as categorias sem comprador")
  cats_com_comprador = set()
  for c in compradores:
   for cc in c.get("categorias", []):
    if isinstance(cc, dict) and cc.get("categoria"):
     cats_com_comprador.add(str(cc["categoria"]).strip())
  sem_comprador = [c for c in cats_rc if c not in cats_com_comprador]
  out["categorias_sem_comprador_json"] = _j.dumps(sem_comprador, ensure_ascii=False)

  out["ok"] = "S"
 except Exception as e:
  out["erro"] = str(e)[:200]
 return out
resultado = logica(memoria)
'''
add_acao("ListarCompradoresConfig", "CASE_ListarCompradoresConfig", "PARSE_ListarCompradoresConfig", JS_LISTAR,
    {"ok": "", "erro": "", "compradores_json": "", "categorias_json": "", "grupos_json": "", "categorias_sem_comprador_json": ""})

# ---------------------------------------------------------------------------
# ListarOperadoresDisponiveis
# ---------------------------------------------------------------------------
JS_OPERADORES = '''#python,resultado!
def logica(memoria):
 import requests, json as _j
 token = memoria.get("PARSE_Authorization", {}).get("Authorization", "")
 H = {"Authorization": token, "Content-Type": "application/json"}
 out = {"ok": "N", "erro": "", "operadores_json": "[]"}
 try:
  r = requests.post("https://api.desk.ms/Operadores/lista", headers=H, json={
   "Pesquisa": "", "Ativo": "S",
   "Colunas": {"Chave": "on", "Nome": "on", "Sobrenome": "on", "Email": "on", "GrupoPrincipal": "on"}}, timeout=30)
  linhas = (r.json() or {}).get("root") or []
  ops = [{"chave": str(x.get("Chave")), "nome": (str(x.get("Nome", "")) + " " + str(x.get("Sobrenome", ""))).strip(),
   "email": x.get("Email", ""), "grupo_principal": x.get("GrupoPrincipal", "")} for x in linhas]
  out["operadores_json"] = _j.dumps(ops, ensure_ascii=False)
  out["ok"] = "S"
 except Exception as e:
  out["erro"] = str(e)[:200]
 return out
resultado = logica(memoria)
'''
add_acao("ListarOperadoresDisponiveis", "CASE_ListarOperadoresDisponiveis", "PARSE_ListarOperadoresDisponiveis", JS_OPERADORES,
    {"ok": "", "erro": "", "operadores_json": ""})

# ---------------------------------------------------------------------------
# SalvarComprador (upsert + regra de padrao unico por categoria)
# ---------------------------------------------------------------------------
JS_SALVAR = '''#python,resultado!
def logica(memoria):
 import requests, json as _j, datetime
 b = memoria.get("BEGIN_init", {})
 token = memoria.get("PARSE_Authorization", {}).get("Authorization", "")
 H = {"Authorization": token, "Content-Type": "application/json"}
 out = {"ok": "N", "erro": ""}
 try:
  chave_operador = str(b.get("chave_operador", "")).strip()
  nome = str(b.get("nome", "")).strip()
  email = str(b.get("email", "")).strip()
  categorias_in = b.get("categorias", [])
  times_in = b.get("times", [])
  if not chave_operador or not nome:
   out["erro"] = "chave_operador e nome sao obrigatorios"
   return out
  if not isinstance(categorias_in, list):
   categorias_in = []
  if not isinstance(times_in, list):
   times_in = []
  categorias_norm = []
  for c in categorias_in:
   if isinstance(c, dict) and c.get("categoria"):
    categorias_norm.append({"categoria": str(c["categoria"]).strip(), "padrao": bool(c.get("padrao", False))})
  agora = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

  r = requests.post("https://api.desk.ms/TablesMaestro28/lista", headers=H, json={"Pesquisa": "", "Ativo": "1"}, timeout=30)
  todas = (r.json() or {}).get("root") or []

  # REGRA: so 1 comprador padrao por categoria -- desmarca padrao=true de
  # outros compradores nas categorias que este comprador esta marcando como padrao
  cats_marcadas_padrao = set(c["categoria"] for c in categorias_norm if c["padrao"])
  if cats_marcadas_padrao:
   for outro in todas:
    if str(outro.get("Campo26")) == chave_operador:
     continue
    try:
     cats_outro = _j.loads(outro.get("Campo29") or "[]")
    except Exception:
     cats_outro = []
    mudou = False
    for co in cats_outro:
     if isinstance(co, dict) and co.get("categoria") in cats_marcadas_padrao and co.get("padrao"):
      co["padrao"] = False
      mudou = True
    if mudou:
     upd = dict(outro)
     upd["Campo29"] = _j.dumps(cats_outro, ensure_ascii=False)
     upd["Campo32"] = agora
     requests.put("https://api.desk.ms/TablesMaestro28", headers=H, json={"TTableMaestro": upd}, timeout=30)

  existente = next((x for x in todas if str(x.get("Campo26")) == chave_operador), None)
  row = {
   "Chave": existente.get("Chave") if existente else "",
   "Campo26": chave_operador, "Campo27": nome, "Campo28": email,
   "Campo29": _j.dumps(categorias_norm, ensure_ascii=False),
   "Campo30": _j.dumps([str(t) for t in times_in if str(t).strip()], ensure_ascii=False),
   "Campo31": "S", "Campo32": agora,
  }
  rr = requests.put("https://api.desk.ms/TablesMaestro28", headers=H, json={"TTableMaestro": row}, timeout=30)
  out["ok"] = "S" if rr.status_code == 200 else "N"
  if rr.status_code != 200:
   out["erro"] = "Falha ao salvar (%d)" % rr.status_code
  else:
   out["chave"] = row["Chave"] or rr.text.strip().strip('"')
 except Exception as e:
  out["erro"] = str(e)[:200]
 return out
resultado = logica(memoria)
'''
add_acao("SalvarComprador", "CASE_SalvarComprador", "PARSE_SalvarComprador", JS_SALVAR, {"ok": "", "erro": "", "chave": ""})

# ---------------------------------------------------------------------------
# RemoverComprador (soft delete)
# ---------------------------------------------------------------------------
JS_REMOVER = '''#python,resultado!
def logica(memoria):
 import requests, datetime
 b = memoria.get("BEGIN_init", {})
 token = memoria.get("PARSE_Authorization", {}).get("Authorization", "")
 H = {"Authorization": token, "Content-Type": "application/json"}
 out = {"ok": "N", "erro": ""}
 try:
  chave = str(b.get("chave", "")).strip()
  if not chave:
   out["erro"] = "chave obrigatoria"
   return out
  r = requests.post("https://api.desk.ms/TablesMaestro28/lista", headers=H, json={"Pesquisa": "", "Ativo": "1"}, timeout=30)
  linhas = (r.json() or {}).get("root") or []
  row = next((x for x in linhas if str(x.get("Chave")) == chave), None)
  if not row:
   out["erro"] = "comprador nao encontrado"
   return out
  upd = dict(row)
  upd["Campo31"] = "N"
  upd["Campo32"] = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
  rr = requests.put("https://api.desk.ms/TablesMaestro28", headers=H, json={"TTableMaestro": upd}, timeout=30)
  out["ok"] = "S" if rr.status_code == 200 else "N"
 except Exception as e:
  out["erro"] = str(e)[:200]
 return out
resultado = logica(memoria)
'''
add_acao("RemoverComprador", "CASE_RemoverComprador", "PARSE_RemoverComprador", JS_REMOVER, {"ok": "", "erro": ""})

# ---------------------------------------------------------------------------
# TRAVAS
# ---------------------------------------------------------------------------
nomes_depois = [b.get("name") for b in fluxo["config"]]
assert set(sig_blocos_antes) <= set(nomes_depois), "algum bloco original desapareceu!"
L("TRAVA_OK: todos os %d blocos originais continuam presentes (total agora: %d)" % (len(sig_blocos_antes), len(nomes_depois)))

for nome_bloco in ("PARSE_ListarCompradoresConfig", "PARSE_ListarOperadoresDisponiveis", "PARSE_SalvarComprador", "PARSE_RemoverComprador"):
    bloco = next(b for b in fluxo["config"] if b["name"] == nome_bloco)
    ast.parse(bloco["jsonata"].split("#python,resultado!\n", 1)[1])
    L("TRAVA_OK: sintaxe Python de '%s' valida" % nome_bloco)

fjson = json.dumps(fluxo, ensure_ascii=False)
json.loads(fjson)
fu = urllib.parse.quote(fjson, safe="")
fb64 = base64.b64encode(fu.encode()).decode()
rt = json.loads(urllib.parse.unquote(base64.b64decode(fb64).decode()))
assert rt == fluxo, "round-trip do base64 divergiu!"
L("TRAVA_OK: round-trip base64(urlencode(json)) confere. len_b64=%d" % len(fb64))

if not APPLY:
    L("\nDRY-RUN concluido. Nenhuma gravacao feita.")
    open("_iag38_p2_acoes.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(0)

dados = json.dumps({"TMaestro": {"Chave": CHAVE, "Fluxo": fb64, "Panel": "FluxoMConstrutor"}}, ensure_ascii=False)
body = "Dados=" + urllib.parse.quote(dados) + "&Menu=FluxoMConstrutor&App=Ticket"

sucesso = False
MAX_TENTATIVAS = 40
for tent in range(1, MAX_TENTATIVAS + 1):
    try:
        resp = raw_put(token, "/Maestro", body, host=HOST_ENV)
        L("TENTATIVA %d -> 200 (resp=%s)" % (tent, resp[:60]))
        sucesso = True
        break
    except urllib.error.HTTPError as e:
        L("TENTATIVA %d -> HTTP-%d" % (tent, e.code))
        time.sleep(1 + tent * 0.5)
    except (http.client.RemoteDisconnected, ConnectionResetError, urllib.error.URLError) as e:
        L("TENTATIVA %d -> ERRO CONEXAO %s" % (tent, str(e)[:80]))
        time.sleep(1 + tent * 0.5)

if not sucesso:
    L("FALHOU apos %d tentativas." % MAX_TENTATIVAS)
    open("_iag38_p2_acoes.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(1)

time.sleep(2)
raw2 = api_post(token, "/Maestro", {"Chave": CHAVE}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
f2 = json.loads(json.loads(raw2)["TMaestro"]["Fluxo"])
b2 = {b["name"]: b for b in f2["config"]}
ok1 = "PARSE_ListarCompradoresConfig" in b2
ok2 = "PARSE_SalvarComprador" in b2
ok3 = "PARSE_ListarOperadoresDisponiveis" in b2
ok4 = "PARSE_RemoverComprador" in b2
L("VERIFICACAO: listar=%s salvar=%s operadores=%s remover=%s | blocos totais=%d" % (ok1, ok2, ok3, ok4, len(f2["config"])))
open("_iag38_p2_acoes.txt", "w", encoding="utf-8").write("\n".join(log))
