"""IAG-46 FIX: o limite de Campo45 = [:4000] (herdado do formato antigo,
objeto plano pequeno) trunca e CORROMPE o JSON quando ha muitos itens
(confirmado no teste explicito com 100 itens: truncava no meio de uma
string, invalidando o JSON inteiro). Teste isolado confirmou que a Tables
API aceita ATE 100.000 caracteres num campo texto sem problema (testado
4000/10000/30000/50000/100000, todos integros). Aumenta o limite para
120000 (margem confortavel acima dos ~23KB medidos com 100 itens reais).

Uso: python _iag46_p2_fix_limite_campo45.py [--apply]
"""
import json, base64, urllib.parse, datetime, os, sys, time, urllib.error, ast
from _dm_conn import login, api_post, raw_put, HOST_ENV

APPLY = "--apply" in sys.argv
CHAVE = "8474"
BLOCO = "PARSE_Enviar"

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
bkdir = os.path.join("backups", "IAG46-P2-8474-%s" % ts)
os.makedirs(bkdir, exist_ok=True)
with open(os.path.join(bkdir, "maestro-8474-pre.json"), "w", encoding="utf-8") as f:
    json.dump(d, f, ensure_ascii=False, indent=2)
L("BACKUP salvo em %s" % bkdir)

sig_blocos_antes = [b.get("name") for b in fluxo["config"]]
sig_tree_antes = fluxo.get("tree")
orig = json.loads(fluxo_str_orig)
blocos = {b["name"]: b for b in fluxo["config"]}

b = blocos[BLOCO]
src = b["jsonata"]

ANCORA = '''   "Campo45": (json.dumps({"itens": itens_dict, "itens_cotados": itens_cotados_keys, "itens_nao_cotados": itens_nao_cotados_keys, "cabecalho": campos_extras_out}, ensure_ascii=False)[:4000]
    if itens_por_item is not None else
    (json.dumps(campos_extras_out, ensure_ascii=False)[:4000] if campos_extras_out else (prop_anterior.get("Campo45", "") if prop_anterior else ""))),'''
NOVO = '''   "Campo45": (json.dumps({"itens": itens_dict, "itens_cotados": itens_cotados_keys, "itens_nao_cotados": itens_nao_cotados_keys, "cabecalho": campos_extras_out}, ensure_ascii=False)[:120000]
    if itens_por_item is not None else
    (json.dumps(campos_extras_out, ensure_ascii=False)[:4000] if campos_extras_out else (prop_anterior.get("Campo45", "") if prop_anterior else ""))),'''

n = src.count(ANCORA)
if n == 0:
    L("ANCORA nao encontrada -- talvez ja corrigida ou o codigo mudou. Abortando por seguranca.")
    open("_iag46_p2.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(1)
assert n == 1, "ancora encontrada %d vezes" % n
src = src.replace(ANCORA, NOVO)
b["jsonata"] = src

corpo = src.split("#python,resultado!\n", 1)[1]
if corpo.startswith("# IAG-46"):
    corpo = corpo.split("\n", 1)[1]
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
    open("_iag46_p2.txt", "w", encoding="utf-8").write("\n".join(log))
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
    open("_iag46_p2.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(1)

time.sleep(2)
raw2 = api_post(token, "/Maestro", {"Chave": CHAVE}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
f2 = json.loads(json.loads(raw2)["TMaestro"]["Fluxo"])
b2 = next(x for x in f2["config"] if x["name"] == BLOCO)
L("VERIFICACAO: limite_120000_presente=%s" % ("[:120000]" in b2["jsonata"]))
open("_iag46_p2.txt", "w", encoding="utf-8").write("\n".join(log))
