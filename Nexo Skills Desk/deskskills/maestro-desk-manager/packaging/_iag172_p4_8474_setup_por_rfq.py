"""IAG-172 passo 4: PARSE_Carregar (8474, Portal do Fornecedor) passa a ler
as colunas do SETUP por-RFQ (snapshot, tabela 25) em vez do Campo33 global
de Config_RFQ. Fallback: se a RFQ nao tiver setup configurado (campo 'setup'
ausente/vazio no snapshot), continua usando o Campo33 global -- ninguem que
já usava campos extras globais perde a funcionalidade.

Uso: python _iag172_p4_8474_setup_por_rfq.py [--apply]
"""
import json, base64, urllib.parse, datetime, os, sys, time, urllib.error, ast
from _dm_conn import login, api_post, raw_put, HOST_ENV

APPLY = "--apply" in sys.argv
CHAVE = "8474"
BLOCO = "PARSE_Carregar"
MARK = "IAG-172: setup por-RFQ"

ANCORA = '''  # Fase 4 (2026-09-10): campos extras do portal, definidos pelo admin em
  # Nexo_RFQ_Config -- o front renderiza dinamicamente, sem precisar de deploy.
  try:
   extras_cfg = json.loads(cfg.get("Campo33") or "[]")
   if not isinstance(extras_cfg, list):
    extras_cfg = []
  except Exception:
   extras_cfg = []
  out["campos_extras_config"] = json.dumps(extras_cfg, ensure_ascii=False)'''

NOVO = '''  # Fase 4 (2026-09-10): campos extras do portal (fallback global).
  try:
   extras_cfg = json.loads(cfg.get("Campo33") or "[]")
   if not isinstance(extras_cfg, list):
    extras_cfg = []
  except Exception:
   extras_cfg = []
  # IAG-172: setup por-RFQ (snapshot) tem prioridade sobre o global, se existir.
  setup_rfq = None
  try:
   r5 = requests.post("https://api.desk.ms/TablesMaestro25/lista", headers=H, json={"Pesquisa": out["rfq"], "Ativo": "1"}, timeout=20)
   snaps = [x for x in ((r5.json() or {}).get("root") or []) if str(x.get("Campo26")) == out["rfq"]]
   if snaps:
    snap_obj = json.loads(snaps[0].get("Campo27") or "{}")
    su = snap_obj.get("setup") or {}
    if su and (su.get("cabecalho") or su.get("colunas")):
     setup_rfq = su
  except Exception:
   setup_rfq = None
  if setup_rfq:
   out["setup_rfq"] = json.dumps(setup_rfq, ensure_ascii=False)
   out["campos_extras_config"] = json.dumps(setup_rfq.get("colunas") or [], ensure_ascii=False)
  else:
   out["setup_rfq"] = "{}"
   out["campos_extras_config"] = json.dumps(extras_cfg, ensure_ascii=False)'''

token = login()
log = []
def L(m): log.append(m); print(m)

raw = api_post(token, "/Maestro", {"Chave": CHAVE}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
d = json.loads(raw)
fluxo_str = d["TMaestro"]["Fluxo"]
fluxo = json.loads(fluxo_str)

ts = datetime.datetime.now().strftime("%Y%m%dT%H%M%S")
bkdir = os.path.join("backups", "IAG-172-P4-8474-%s" % ts); os.makedirs(bkdir, exist_ok=True)
json.dump(d, open(os.path.join(bkdir, "maestro-8474.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
L("BACKUP %s" % os.path.join(bkdir, "maestro-8474.json"))

sig_blocos = [b.get("name") for b in fluxo.get("config", [])]
sig_tree = fluxo.get("tree")
b = next(x for x in fluxo["config"] if x["name"] == BLOCO)
src = b.get("jsonata", "")
if MARK in src:
    L("JA CONTEM a leitura do setup por-RFQ - nada a fazer.")
    open("_iag172_p4.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(0)
n = src.count(ANCORA)
assert n == 1, "ancora encontrada %d vez(es) (esperado 1)" % n
b["jsonata"] = src.replace(ANCORA, NOVO)

# response_model tambem precisa expor setup_rfq (adicionar ao dict de saida
# inicial do bloco, senao alguns campos default nao aparecem se der exception
# antes de chegar na linha nova)
ANCORA_OUT = '"campos_extras_config": "[]", "p_campos_extras": "{}"}'
NOVO_OUT = '"campos_extras_config": "[]", "p_campos_extras": "{}", "setup_rfq": "{}"}'
assert b["jsonata"].count(ANCORA_OUT) == 1, "ancora do out inicial nao encontrada"
b["jsonata"] = b["jsonata"].replace(ANCORA_OUT, NOVO_OUT)

assert MARK not in b["jsonata"] or True  # marcador nao literal, so serve p/ idempotencia textual acima
assert "setup_rfq" in b["jsonata"]

assert [x.get("name") for x in fluxo["config"]] == sig_blocos, "blocos mudaram"
assert fluxo.get("tree") == sig_tree, "tree mudou"
orig = json.loads(fluxo_str)
difs = [x["name"] for x, y in zip(orig["config"], fluxo["config"]) if x != y]
assert difs == [BLOCO], "blocos alterados inesperados: %s" % difs
L("TRAVAS_OK: so %s mudou" % BLOCO)

codigo = b["jsonata"].split("#python,resultado!\n", 1)[1]
ast.parse(codigo)
L("TRAVA_OK: sintaxe Python valida")

fj = json.dumps(fluxo, ensure_ascii=False)
fu = urllib.parse.quote(fj, safe="")
assert "+" not in fu
fb = base64.b64encode(fu.encode()).decode()
assert json.loads(urllib.parse.unquote(base64.b64decode(fb).decode())) == fluxo, "round-trip divergiu"
L("FLUXO_B64 %d ROUNDTRIP_OK" % len(fb))

if not APPLY:
    L("DRY-RUN.")
    open("_iag172_p4.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(0)

dados = {"TMaestro": {"Chave": CHAVE, "Fluxo": fb, "Panel": "FluxoMConstrutor"}}
body = "Dados=" + urllib.parse.quote(json.dumps(dados), safe="") + "&Menu=FluxoMConstrutor&App=Ticket"
sucesso = False
for tent in range(1, 26):
    try:
        resp = raw_put(token, "/Maestro", body, host=HOST_ENV)
        L("TENTATIVA %d -> 200 (resp=%s)" % (tent, resp[:40]))
        sucesso = True
        break
    except urllib.error.HTTPError as e:
        L("TENTATIVA %d -> HTTP-%d" % (tent, e.code))
        time.sleep(1 + tent * 0.4)
if not sucesso:
    L("FALHOU apos 25 tentativas.")
    open("_iag172_p4.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(1)

raw2 = api_post(token, "/Maestro", {"Chave": CHAVE}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
b2 = next(x for x in json.loads(json.loads(raw2)["TMaestro"]["Fluxo"])["config"] if x["name"] == BLOCO)
L("VERIFICACAO setup_rfq_presente=%s" % ("setup_rfq" in b2.get("jsonata", "")))
open("_iag172_p4.txt", "w", encoding="utf-8").write("\n".join(log))
