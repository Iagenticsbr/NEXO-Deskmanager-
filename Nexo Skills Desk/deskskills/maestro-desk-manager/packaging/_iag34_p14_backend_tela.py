"""IAG-34 - Parte 2: backend da tela do aprovador indicado, no Maestro
008784 (Central de Compradores -- reaproveitado). NAO cria nenhuma tabela
nova; usa Table 1 (RC_Compras) e Table 21 (auditoria), ambas ja funcionais.

Uso: python _iag34_p14_backend_tela.py [--apply]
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
bkdir = os.path.join("backups", "IAG-34-P14-008784-%s" % ts)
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

JS_LISTAR = """#python,resultado!
def logica(memoria):
 import requests, json as _j
 b = memoria.get("BEGIN_init", {})
 token = memoria.get("PARSE_Authorization", {}).get("Authorization", "")
 H = {"Authorization": token, "Content-Type": "application/json"}
 out = {"ok": "N", "erro": "", "pendentes_json": "[]", "equipe_json": "[]"}
 try:
  nome_aprovador = str(b.get("nome_aprovador", "")).strip()
  if not nome_aprovador:
   out["erro"] = "nome_aprovador obrigatorio"
   return out
  r1 = requests.post("https://api.desk.ms/TablesMaestro1/lista", headers=H, json={"Pesquisa": "", "Ativo": "1"}, timeout=30)
  rcs = (r1.json() or {}).get("root") or []
  r2 = requests.post("https://api.desk.ms/TablesMaestro21/lista", headers=H, json={"Pesquisa": "", "Ativo": "1"}, timeout=30)
  auditoria = (r2.json() or {}).get("root") or []
  por_pacote = {}
  for a in auditoria:
   pac = str(a.get("Campo26", ""))
   acao = str(a.get("Campo27", ""))
   if acao not in ("AprovadorIndicadoPendente", "Delegacao"):
    continue
   entry = por_pacote.setdefault(pac, {"indicado": "", "efetivo": "", "data_indicado": ""})
   if acao == "AprovadorIndicadoPendente":
    entry["indicado"] = a.get("Campo28", "")
    entry["efetivo"] = a.get("Campo28", "")
    entry["data_indicado"] = a.get("Campo29", "")
   elif acao == "Delegacao":
    try:
     det = _j.loads(a.get("Campo31") or "{}")
    except Exception:
     det = {}
    entry["efetivo"] = det.get("delegado_para", entry["efetivo"])
  pendentes = []
  equipe = []
  for r in rcs:
   if str(r.get("Campo33", "")) != "Aguardando Aprovador Indicado":
    continue
   pac = str(r.get("Campo52") or r.get("Campo26") or "")
   info = por_pacote.get(pac) or por_pacote.get(str(r.get("Campo26", ""))) or {}
   aprovador_efetivo = info.get("efetivo", "")
   if not aprovador_efetivo:
    continue
   item = {"chave": str(r.get("Chave")), "rc": r.get("Campo26", ""), "pacote": pac,
    "item": r.get("Campo27", ""), "solicitante": r.get("Campo32", ""), "valor": r.get("Campo30", ""),
    "centro_custo": r.get("Campo31", ""), "data_solicitacao": r.get("Campo34", ""),
    "aprovador_indicado": info.get("indicado", ""), "aprovador_efetivo": aprovador_efetivo,
    "solicitante_email": r.get("Campo51", "")}
   if aprovador_efetivo.strip().lower() == nome_aprovador.strip().lower():
    pendentes.append(item)
   else:
    equipe.append(item)
  out["pendentes_json"] = _j.dumps(pendentes, ensure_ascii=False)
  out["equipe_json"] = _j.dumps(equipe[:50], ensure_ascii=False)
  out["ok"] = "S"
 except Exception as e:
  out["erro"] = str(e)[:200]
 return out
resultado = logica(memoria)
"""
add_acao("ListarPendenciasAprovadorIndicado", "CASE_ListarPendenciasAprovadorIndicado", "PARSE_ListarPendenciasAprovadorIndicado", JS_LISTAR,
    {"ok": "", "erro": "", "pendentes_json": "", "equipe_json": ""})

JS_APROVAR = """#python,resultado!
def logica(memoria):
 import requests, json as _j, datetime
 b = memoria.get("BEGIN_init", {})
 token = memoria.get("PARSE_Authorization", {}).get("Authorization", "")
 H = {"Authorization": token, "Content-Type": "application/json"}
 out = {"ok": "N", "erro": ""}
 try:
  pacote = str(b.get("rc_pacote", "")).strip()
  aprovador = str(b.get("aprovador", "")).strip()
  if not pacote or not aprovador:
   out["erro"] = "rc_pacote e aprovador sao obrigatorios"
   return out
  r1 = requests.post("https://api.desk.ms/TablesMaestro1/lista", headers=H, json={"Pesquisa": pacote, "Ativo": "1"}, timeout=30)
  rows = [x for x in (r1.json() or {}).get("root") or [] if str(x.get("Campo52") or x.get("Campo26")) == pacote]
  if not rows:
   out["erro"] = "RC/pacote nao encontrado"
   return out
  email_solicitante = str(rows[0].get("Campo51", "")).strip().lower()
  nome_solicitante = str(rows[0].get("Campo32", "")).strip().lower()
  if aprovador.strip().lower() in (email_solicitante, nome_solicitante):
   out["erro"] = "O aprovador nao pode aprovar a propria demanda"
   return out
  for row in rows:
   upd = dict(row)
   upd["Campo33"] = "Aberto"
   requests.put("https://api.desk.ms/TablesMaestro1", headers=H, json={"TTableMaestro": upd}, timeout=30)
  requests.put("https://api.desk.ms/TablesMaestro21", headers=H, json={"TTableMaestro": {"Chave": "",
   "Campo26": pacote, "Campo27": "AprovadoPeloAprovadorIndicado", "Campo28": aprovador,
   "Campo29": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "Campo30": "",
   "Campo31": _j.dumps({"itens": len(rows)}, ensure_ascii=False)}}, timeout=30)
  out["ok"] = "S"
 except Exception as e:
  out["erro"] = str(e)[:200]
 return out
resultado = logica(memoria)
"""
add_acao("AprovarRCIndicada", "CASE_AprovarRCIndicada", "PARSE_AprovarRCIndicada", JS_APROVAR, {"ok": "", "erro": ""})

JS_REPROVAR = """#python,resultado!
def logica(memoria):
 import requests, json as _j, datetime
 b = memoria.get("BEGIN_init", {})
 token = memoria.get("PARSE_Authorization", {}).get("Authorization", "")
 H = {"Authorization": token, "Content-Type": "application/json"}
 out = {"ok": "N", "erro": ""}
 try:
  pacote = str(b.get("rc_pacote", "")).strip()
  aprovador = str(b.get("aprovador", "")).strip()
  motivo = str(b.get("motivo", "")).strip()
  if not pacote or not aprovador:
   out["erro"] = "rc_pacote e aprovador sao obrigatorios"
   return out
  if not motivo:
   out["erro"] = "motivo e obrigatorio ao reprovar"
   return out
  r1 = requests.post("https://api.desk.ms/TablesMaestro1/lista", headers=H, json={"Pesquisa": pacote, "Ativo": "1"}, timeout=30)
  rows = [x for x in (r1.json() or {}).get("root") or [] if str(x.get("Campo52") or x.get("Campo26")) == pacote]
  if not rows:
   out["erro"] = "RC/pacote nao encontrado"
   return out
  for row in rows:
   upd = dict(row)
   upd["Campo33"] = "Reprovado pelo Aprovador Indicado"
   upd["Campo49"] = (("Motivo da reprovacao: " + motivo + " | ") + str(row.get("Campo49") or ""))[:2000]
   requests.put("https://api.desk.ms/TablesMaestro1", headers=H, json={"TTableMaestro": upd}, timeout=30)
  requests.put("https://api.desk.ms/TablesMaestro21", headers=H, json={"TTableMaestro": {"Chave": "",
   "Campo26": pacote, "Campo27": "ReprovadoPeloAprovadorIndicado", "Campo28": aprovador,
   "Campo29": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "Campo30": motivo,
   "Campo31": _j.dumps({"itens": len(rows)}, ensure_ascii=False)}}, timeout=30)
  out["ok"] = "S"
 except Exception as e:
  out["erro"] = str(e)[:200]
 return out
resultado = logica(memoria)
"""
add_acao("ReprovarRCIndicada", "CASE_ReprovarRCIndicada", "PARSE_ReprovarRCIndicada", JS_REPROVAR, {"ok": "", "erro": ""})

JS_DELEGAR = """#python,resultado!
def logica(memoria):
 import requests, json as _j, datetime
 b = memoria.get("BEGIN_init", {})
 token = memoria.get("PARSE_Authorization", {}).get("Authorization", "")
 H = {"Authorization": token, "Content-Type": "application/json"}
 out = {"ok": "N", "erro": ""}
 try:
  pacote = str(b.get("rc_pacote", "")).strip()
  aprovador_original = str(b.get("aprovador_original", "")).strip()
  delegado_para = str(b.get("delegado_para", "")).strip()
  if not pacote or not aprovador_original or not delegado_para:
   out["erro"] = "rc_pacote, aprovador_original e delegado_para sao obrigatorios"
   return out
  requests.put("https://api.desk.ms/TablesMaestro21", headers=H, json={"TTableMaestro": {"Chave": "",
   "Campo26": pacote, "Campo27": "Delegacao", "Campo28": aprovador_original,
   "Campo29": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "Campo30": "",
   "Campo31": _j.dumps({"delegado_para": delegado_para}, ensure_ascii=False)}}, timeout=30)
  out["ok"] = "S"
 except Exception as e:
  out["erro"] = str(e)[:200]
 return out
resultado = logica(memoria)
"""
add_acao("DelegarAprovacaoIndicada", "CASE_DelegarAprovacaoIndicada", "PARSE_DelegarAprovacaoIndicada", JS_DELEGAR, {"ok": "", "erro": ""})

nomes_depois = [b.get("name") for b in fluxo["config"]]
assert set(sig_blocos_antes) <= set(nomes_depois)
L("TRAVA_OK: todos os blocos originais continuam presentes (total agora: %d)" % len(nomes_depois))

for nome_bloco in ("PARSE_ListarPendenciasAprovadorIndicado", "PARSE_AprovarRCIndicada", "PARSE_ReprovarRCIndicada", "PARSE_DelegarAprovacaoIndicada"):
    bloco = next(b for b in fluxo["config"] if b["name"] == nome_bloco)
    ast.parse(bloco["jsonata"].split("#python,resultado!\n", 1)[1])
    L("TRAVA_OK: sintaxe Python de '%s' valida" % nome_bloco)

fjson = json.dumps(fluxo, ensure_ascii=False)
json.loads(fjson)
fu = urllib.parse.quote(fjson, safe="")
fb64 = base64.b64encode(fu.encode()).decode()
rt = json.loads(urllib.parse.unquote(base64.b64decode(fb64).decode()))
assert rt == fluxo
L("TRAVA_OK: round-trip confere. len_b64=%d" % len(fb64))

if not APPLY:
    L("\nDRY-RUN concluido.")
    open("_iag34_p14_backend_tela.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(0)

dados = json.dumps({"TMaestro": {"Chave": CHAVE, "Fluxo": fb64, "Panel": "FluxoMConstrutor"}}, ensure_ascii=False)
body = "Dados=" + urllib.parse.quote(dados) + "&Menu=FluxoMConstrutor&App=Ticket"
sucesso = False
for tent in range(1, 60):
    try:
        raw_put(token, "/Maestro", body, host=HOST_ENV)
        L("TENTATIVA %d -> 200" % tent)
        sucesso = True
        break
    except urllib.error.HTTPError as e:
        L("TENTATIVA %d -> HTTP-%d" % (tent, e.code))
        time.sleep(1 + tent * 0.5)
    except (http.client.RemoteDisconnected, ConnectionResetError, urllib.error.URLError):
        L("TENTATIVA %d -> ERRO CONEXAO" % tent)
        time.sleep(1 + tent * 0.5)
if not sucesso:
    L("FALHOU")
    open("_iag34_p14_backend_tela.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(1)
time.sleep(2)
raw2 = api_post(token, "/Maestro", {"Chave": CHAVE}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
f2 = json.loads(json.loads(raw2)["TMaestro"]["Fluxo"])
b2 = {b["name"]: b for b in f2["config"]}
ok1 = "PARSE_ListarPendenciasAprovadorIndicado" in b2
ok2 = "PARSE_AprovarRCIndicada" in b2
ok3 = "PARSE_ReprovarRCIndicada" in b2
ok4 = "PARSE_DelegarAprovacaoIndicada" in b2
L("VERIFICACAO: listar=%s aprovar=%s reprovar=%s delegar=%s | blocos totais=%d" % (ok1, ok2, ok3, ok4, len(f2["config"])))
open("_iag34_p14_backend_tela.txt", "w", encoding="utf-8").write("\n".join(log))
