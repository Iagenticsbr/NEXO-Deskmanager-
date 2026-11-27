"""IAG-171 passo 1: PARSE_Dossie (8195) passa a expor as 3 pessoas do
cabecalho: requisitante (Campo34), aprovador_gestor (Campo51, nunca
sobrescrito), aprovador_compras (Campo43, populado apos AprovarCotacao).

Uso: python _iag171_p1_dossie_pessoas.py [--apply]
"""
import json, base64, urllib.parse, datetime, os, sys, time, urllib.error, ast
from _dm_conn import login, api_post, raw_put, HOST_ENV

APPLY = "--apply" in sys.argv
CHAVE = "8195"
BLOCO = "PARSE_Dossie"
MARK = "IAG-171: 3 pessoas do cabecalho"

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
bkdir = os.path.join("backups", "IAG171-P1-8195-%s" % ts)
os.makedirs(bkdir, exist_ok=True)
with open(os.path.join(bkdir, "maestro-8195-pre.json"), "w", encoding="utf-8") as f:
    json.dump(d, f, ensure_ascii=False, indent=2)
L("BACKUP salvo em %s" % bkdir)

sig_blocos_antes = [b.get("name") for b in fluxo["config"]]
sig_tree_antes = fluxo.get("tree")
orig = json.loads(fluxo_str_orig)
blocos = {b["name"]: b for b in fluxo["config"]}

b = blocos[BLOCO]
src = b["jsonata"]
if MARK in src:
    L("JA CONTEM a correcao -- nada a fazer.")
    open("_iag171_p1.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(0)

ANCORA = '''  out["dossie_json"] = json.dumps({"rfq": {"chave": str(q.get("Chave")), "rfq": rfq, "rc": q.get("Campo26", ""),
   "item": q.get("Campo28", ""), "qtd": q.get("Campo29", ""), "valor": q.get("Campo31", ""),
   "status": q.get("Campo33", ""), "solicitante": q.get("Campo34", ""), "urgencia": q.get("Campo30", ""),
   "data_necessidade": q.get("Campo36", ""), "aprovador": q.get("Campo51", "")},
   "fornecedores": convs, "propostas": propostas, "oc": oc, "timeline": timeline}, ensure_ascii=False)'''

NOVO = '''  # IAG-171: 3 pessoas do cabecalho
  out["dossie_json"] = json.dumps({"rfq": {"chave": str(q.get("Chave")), "rfq": rfq, "rc": q.get("Campo26", ""),
   "item": q.get("Campo28", ""), "qtd": q.get("Campo29", ""), "valor": q.get("Campo31", ""),
   "status": q.get("Campo33", ""), "solicitante": q.get("Campo34", ""), "urgencia": q.get("Campo30", ""),
   "data_necessidade": q.get("Campo36", ""), "aprovador": q.get("Campo51", ""),
   "requisitante": q.get("Campo34", ""), "aprovador_gestor": q.get("Campo51", ""), "aprovador_compras": q.get("Campo43", ""),
   "centro_custo": q.get("Campo32", ""), "codigo_item": q.get("Campo37", ""), "categoria": q.get("Campo38", ""),
   "unidade": q.get("Campo39", ""), "moeda": q.get("Campo41", ""), "justificativa": q.get("Campo48", ""),
   "observacoes": q.get("Campo50", ""), "condicao_pagamento": q.get("Campo46", ""), "prazo_entrega": q.get("Campo47", ""),
   "num_cotacoes": q.get("Campo48", ""), "data_solicitacao": q.get("Campo35", "")},
   "fornecedores": convs, "propostas": propostas, "oc": oc, "timeline": timeline}, ensure_ascii=False)'''

n = src.count(ANCORA)
assert n == 1, "ancora nao encontrada (achado %d)" % n
src = src.replace(ANCORA, NOVO)
b["jsonata"] = src

corpo = src.split("#python,resultado!\n", 1)[1]
ast.parse(corpo)
L("TRAVA_OK: sintaxe Python valida")

assert [x.get("name") for x in fluxo["config"]] == sig_blocos_antes, "blocos mudaram"
assert fluxo.get("tree") == sig_tree_antes, "tree mudou"
difs = [x["name"] for x, y in zip(orig["config"], fluxo["config"]) if x != y]
assert difs == [BLOCO], "blocos alterados inesperados: %s" % difs
L("TRAVA_OK: apenas %s mudou" % BLOCO)

fj = json.dumps(fluxo, ensure_ascii=False)
fu = urllib.parse.quote(fj, safe="")
fb = base64.b64encode(fu.encode()).decode()
rt = json.loads(urllib.parse.unquote(base64.b64decode(fb).decode()))
assert rt == fluxo, "round-trip divergiu"
L("FLUXO_B64 %d ROUNDTRIP_OK" % len(fb))

if not APPLY:
    L("\nDRY-RUN concluido. Nenhuma gravacao feita.")
    open("_iag171_p1.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(0)

dados = json.dumps({"TMaestro": {"Chave": CHAVE, "Fluxo": fb, "Panel": "FluxoMConstrutor"}}, ensure_ascii=False)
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
    L("FALHOU apos 25 tentativas.")
    open("_iag171_p1.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(1)

time.sleep(2)
raw2 = api_post(token, "/Maestro", {"Chave": CHAVE}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
f2 = json.loads(json.loads(raw2)["TMaestro"]["Fluxo"])
b2 = next(x for x in f2["config"] if x["name"] == BLOCO)
L("VERIFICACAO: marcador_presente=%s" % (MARK in b2["jsonata"]))
open("_iag171_p1.txt", "w", encoding="utf-8").write("\n".join(log))
