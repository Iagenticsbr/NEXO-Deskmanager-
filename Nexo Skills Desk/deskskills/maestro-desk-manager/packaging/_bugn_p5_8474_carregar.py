"""BUG CRITICO N-itens - Correcao do PARSE_Carregar (8474, Portal do
Fornecedor): passa a listar TODOS os itens do pacote de RFQ (nao so 1),
usando o token do convite (que agora e por pacote, graças a correcao do
8451). Adiciona 'itens_pacote' (array JSON) na resposta, mantendo os
campos antigos (item/qtd/urgencia/data_necessidade) com os dados do
PRIMEIRO item, por retrocompatibilidade com qualquer front antigo.

Uso: python _bugn_p5_8474_carregar.py [--apply]
"""
import json, base64, urllib.parse, datetime, os, sys, time, urllib.error, ast
from _dm_conn import login, api_post, raw_put, HOST_ENV

APPLY = "--apply" in sys.argv
CHAVE = "8474"
BLOCO = "PARSE_Carregar"
MARK = "BUGN: itens_pacote"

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
bkdir = os.path.join("backups", "BUGN-P5-8474-%s" % ts)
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
if MARK in src:
    L("JA CONTEM a correcao -- nada a fazer.")
    open("_bugn_p5_8474.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(0)

ANCORA_OUT = '"p_preco_net": "", "p_moeda": "", "p_unidade": "", "campos_extras_config": "[]", "p_campos_extras": "{}", "setup_rfq": "{}"}'
NOVO_OUT = '"p_preco_net": "", "p_moeda": "", "p_unidade": "", "campos_extras_config": "[]", "p_campos_extras": "{}", "setup_rfq": "{}", "itens_pacote": "[]"}'
assert src.count(ANCORA_OUT) == 1, "ancora out nao encontrada"
src = src.replace(ANCORA_OUT, NOVO_OUT)

ANCORA_BUSCA = '''  r2 = requests.post("https://api.desk.ms/TablesMaestro26/lista", headers=H, json={"Pesquisa": out["rfq"], "Ativo": "1"}, timeout=30)
  rfqs = [x for x in ((r2.json() or {}).get("root") or []) if str(x.get("Campo27", "")) == out["rfq"]]
  if rfqs:
   q = rfqs[0]
   out.update({"item": q.get("Campo28", ""), "qtd": q.get("Campo29", ""), "urgencia": q.get("Campo30", ""), "data_necessidade": q.get("Campo36", "")})'''

NOVO_BUSCA = '''  # BUGN: itens_pacote -- lista TODOS os itens do pacote (out["rfq"] e o
  # codigo do pacote desde a correcao do 8451, ex: "RFQ-XXXX" sem sufixo).
  r2 = requests.post("https://api.desk.ms/TablesMaestro26/lista", headers=H, json={"Pesquisa": out["rfq"], "Ativo": "1"}, timeout=30)
  rows26 = (r2.json() or {}).get("root") or []
  rfqs = [x for x in rows26 if str(x.get("Campo27", "")) == out["rfq"] or str(x.get("Campo27", "")).startswith(out["rfq"] + "-")]
  rfqs = sorted(rfqs, key=lambda x: str(x.get("Campo27", "")))
  if rfqs:
   q = rfqs[0]
   out.update({"item": q.get("Campo28", ""), "qtd": q.get("Campo29", ""), "urgencia": q.get("Campo30", ""), "data_necessidade": q.get("Campo36", "")})
   out["itens_pacote"] = json.dumps([{
    "chaveRFQItem": str(x.get("Campo27", "")), "item": x.get("Campo28", ""), "qtd": x.get("Campo29", ""),
    "unidade": x.get("Campo39", ""), "codigoItem": x.get("Campo37", ""), "dataNecessidade": x.get("Campo36", "")
   } for x in rfqs], ensure_ascii=False)'''

assert src.count(ANCORA_BUSCA) == 1, "ancora busca nao encontrada"
src = src.replace(ANCORA_BUSCA, NOVO_BUSCA)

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
    open("_bugn_p5_8474.txt", "w", encoding="utf-8").write("\n".join(log))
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
    open("_bugn_p5_8474.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(1)

time.sleep(2)
raw2 = api_post(token, "/Maestro", {"Chave": CHAVE}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
f2 = json.loads(json.loads(raw2)["TMaestro"]["Fluxo"])
b2 = next(x for x in f2["config"] if x["name"] == BLOCO)
L("VERIFICACAO: marcador_presente=%s" % (MARK in b2["jsonata"]))
open("_bugn_p5_8474.txt", "w", encoding="utf-8").write("\n".join(log))
