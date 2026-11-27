"""BUG CRITICO N-itens - Correcao do PARSE_AprovarCotacao (8495): ao aprovar
a cotacao de 1 item da RFQ, propaga o status 'Cotacao Aprovada' para TODAS
as linhas de RFQ do mesmo pacote (nao so a que foi passada em chaveRFQ).
A proposta vencedora (tabela 7) e por CONVITE (Campo27 = chave do convite,
que hoje representa o pacote inteiro apos a correcao do 8451), entao ela
ja e compartilhada entre os itens -- so a tabela 26 (RFQ por item) ficava
com status divergente entre itens do mesmo pacote.

Uso: python _bugn_p6_8495_aprovarcotacao.py [--apply]
"""
import json, base64, urllib.parse, datetime, os, sys, time, urllib.error, ast
from _dm_conn import login, api_post, raw_put, HOST_ENV

APPLY = "--apply" in sys.argv
CHAVE = "8495"
BLOCO = "PARSE_AprovarCotacao"
MARK = "BUGN: propagar status para o pacote"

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
bkdir = os.path.join("backups", "BUGN-P6-8495-%s" % ts)
os.makedirs(bkdir, exist_ok=True)
with open(os.path.join(bkdir, "maestro-8495-pre.json"), "w", encoding="utf-8") as f:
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
    open("_bugn_p6_8495.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(0)

ANCORA = '''  rfqs = [x for x in _rows(H, 26, rfq) if str(x.get("Campo27")) == rfq]
  if rfqs:
   q = rfqs[0]
   row = _full(q, 26, 53)
   row["Chave"] = q.get("Chave")
   row["Campo33"] = "Cotacao Aprovada"
   row["Campo43"] = aprovador
   _put(H, 26, row)'''

NOVO = '''  # BUGN: propagar status para o pacote -- todas as linhas de RFQ que
  # comecem com o mesmo prefixo (RFQ-{bc}-NN) ganham "Cotacao Aprovada",
  # nao so a linha do item recebido em chaveRFQ.
  import re as _re
  _m_pac = _re.match(r"^(RFQ-.+)-(\\d{2})$", rfq)
  _pacote_rfq = _m_pac.group(1) if _m_pac else rfq
  rfqs = [x for x in _rows(H, 26, _pacote_rfq) if str(x.get("Campo27")) == rfq or str(x.get("Campo27", "")).startswith(_pacote_rfq + "-")]
  for q in rfqs:
   row = _full(q, 26, 53)
   row["Chave"] = q.get("Chave")
   row["Campo33"] = "Cotacao Aprovada"
   row["Campo43"] = aprovador
   _put(H, 26, row)
  q = rfqs[0] if rfqs else None'''

n = src.count(ANCORA)
assert n == 1, "ancora encontrada %d vez(es) (esperado 1)" % n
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
    open("_bugn_p6_8495.txt", "w", encoding="utf-8").write("\n".join(log))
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
    open("_bugn_p6_8495.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(1)

time.sleep(2)
raw2 = api_post(token, "/Maestro", {"Chave": CHAVE}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
f2 = json.loads(json.loads(raw2)["TMaestro"]["Fluxo"])
b2 = next(x for x in f2["config"] if x["name"] == BLOCO)
L("VERIFICACAO: marcador_presente=%s" % (MARK in b2["jsonata"]))
open("_bugn_p6_8495.txt", "w", encoding="utf-8").write("\n".join(log))
