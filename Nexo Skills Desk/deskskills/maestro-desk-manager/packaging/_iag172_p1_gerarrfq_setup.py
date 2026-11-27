"""IAG-172 passo 1: PARSE_GerarRFQ (8195) passa a inicializar um 'setup'
default (vazio) dentro do MESMO snapshot que ja grava (Nexo_RFQ_ConfigSnapshot,
tabela 25), sob uma chave nova 'setup', sem tocar nos campos de config
existentes (prazo/pesos/regras/etc) que ja sao lidos por 8495/8451/8474.

Setup default = {} (vazio) -- o comprador preenche na etapa de Setup depois,
via a nova acao SalvarSetupRFQ (adicionada em outro script). Fallback: se
Config_RFQ (global) tiver Campo33 (campos extras do portal, Fase 4 10/09)
preenchido, usa como colunas iniciais sugeridas -- assim quem ja configurou
campos extras globais nao perde esse trabalho ao abrir a 1a RFQ com Setup novo.

Uso: python _iag172_p1_gerarrfq_setup.py [--apply]
"""
import json, urllib.parse, base64, datetime, os, time, sys, urllib.error
from _dm_conn import login, api_post, raw_put, HOST_ENV

APPLY = "--apply" in sys.argv
CHAVE = "8195"
BLOCO = "PARSE_GerarRFQ"
MARK = "IAG-172: setup default"

ANCORA = '''    _put(H, 25, {"Chave": "", "Campo26": rfq_code, "Campo27": json.dumps(snap, ensure_ascii=False),
     "Campo28": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")})
    out["snapshot"] = "S"'''

NOVO = '''    # IAG-172: setup default (fallback nos campos extras globais do Portal, Fase 4)
    setup_default = {"modelo_base": "", "cabecalho": [], "colunas": [], "variar_por_fornecedor": False}
    try:
     extras_globais = json.loads(cfg8.get("Campo33") or "[]")
     if isinstance(extras_globais, list) and extras_globais:
      setup_default["colunas"] = [
       {"campo": ("extra_%d" % i), "label": str(x.get("label", "")), "tipo": str(x.get("tipo", "texto")),
        "obrigatorio": bool(x.get("obrigatorio", False))}
       for i, x in enumerate(extras_globais) if isinstance(x, dict)]
    except Exception:
     pass
    snap["setup"] = setup_default
    _put(H, 25, {"Chave": "", "Campo26": rfq_code, "Campo27": json.dumps(snap, ensure_ascii=False),
     "Campo28": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")})
    out["snapshot"] = "S"'''

token = login()
log = []
def L(m): log.append(m); print(m)

raw = api_post(token, "/Maestro", {"Chave": CHAVE}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
d = json.loads(raw)
fluxo_str = d["TMaestro"]["Fluxo"]
fluxo = json.loads(fluxo_str)

ts = datetime.datetime.now().strftime("%Y%m%dT%H%M%S")
bkdir = os.path.join("backups", "IAG-172-P1-8195-%s" % ts); os.makedirs(bkdir, exist_ok=True)
json.dump(d, open(os.path.join(bkdir, "maestro-8195.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
L("BACKUP %s" % os.path.join(bkdir, "maestro-8195.json"))

sig_blocos = [b.get("name") for b in fluxo.get("config", [])]
sig_tree = fluxo.get("tree")
b = next(x for x in fluxo["config"] if x["name"] == BLOCO)
src = b.get("jsonata", "")
if MARK in src:
    L("JA CONTEM o setup default - nada a fazer.")
    open("_iag172_p1.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(0)
n = src.count(ANCORA)
assert n == 1, "ancora encontrada %d vez(es) (esperado 1)" % n
b["jsonata"] = src.replace(ANCORA, NOVO)
assert MARK in b["jsonata"], "substituicao nao aplicou o marcador"

assert [x.get("name") for x in fluxo["config"]] == sig_blocos, "blocos mudaram"
assert fluxo.get("tree") == sig_tree, "tree mudou"
orig = json.loads(fluxo_str)
difs = [x["name"] for x, y in zip(orig["config"], fluxo["config"]) if x != y]
assert difs == [BLOCO], "blocos alterados inesperados: %s" % difs
L("TRAVAS_OK: so %s mudou" % BLOCO)

import ast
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
    open("_iag172_p1.txt", "w", encoding="utf-8").write("\n".join(log))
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
    open("_iag172_p1.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(1)

raw2 = api_post(token, "/Maestro", {"Chave": CHAVE}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
b2 = next(x for x in json.loads(json.loads(raw2)["TMaestro"]["Fluxo"])["config"] if x["name"] == BLOCO)
L("VERIFICACAO marcador_presente=%s" % (MARK in b2.get("jsonata", "")))
open("_iag172_p1.txt", "w", encoding="utf-8").write("\n".join(log))
