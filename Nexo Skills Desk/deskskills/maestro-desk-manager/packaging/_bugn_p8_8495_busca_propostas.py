"""BUG CRITICO N-itens - CORRECAO da busca de propostas em 5 blocos do 8495
(PARSE_Mapa, PARSE_AprovarCotacao, PARSE_EmpacotarOC,
PARSE_AvancarRodadaNegociacao, PARSE_InsightsNegociacao).

Causa raiz encontrada durante o teste E2E final: a proposta do fornecedor
(tabela 7) e gravada com Campo26 = CODIGO DO PACOTE (herdado do convite,
apos a correcao do 8451 -- 1 convite/token por pacote), mas esses 5 blocos
buscavam propostas com Campo26 == chaveRFQ EXATA (o item individual
recebido no payload), que nunca bate mais.

Correcao: extrair o pacote de 'rfq' (mesmo regex usado nos outros blocos
ja corrigidos) e comparar Campo26 contra o PACOTE, nao o item exato.

Uso: python _bugn_p8_8495_busca_propostas.py [--apply]
"""
import json, base64, urllib.parse, datetime, os, sys, time, urllib.error, ast
from _dm_conn import login, api_post, raw_put, HOST_ENV

APPLY = "--apply" in sys.argv
CHAVE = "8495"
BLOCOS_ALVO = ["PARSE_Mapa", "PARSE_AprovarCotacao", "PARSE_EmpacotarOC", "PARSE_AvancarRodadaNegociacao", "PARSE_InsightsNegociacao"]
MARK = "BUGN: propostas por pacote"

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
bkdir = os.path.join("backups", "BUGN-P8-8495-%s" % ts)
os.makedirs(bkdir, exist_ok=True)
with open(os.path.join(bkdir, "maestro-8495-pre.json"), "w", encoding="utf-8") as f:
    json.dump(d, f, ensure_ascii=False, indent=2)
L("BACKUP salvo em %s" % bkdir)

sig_blocos_antes = [b.get("name") for b in fluxo["config"]]
sig_tree_antes = fluxo.get("tree")
orig = json.loads(fluxo_str_orig)

ANCORA = '_rows(H, 7, rfq) if str(x.get("Campo26")) == rfq'
NOVO = '_rows(H, 7, _pacote_rfq_bugn) if str(x.get("Campo26")) == rfq or str(x.get("Campo26")) == _pacote_rfq_bugn'
PREFIXO_HELPER = '''import re as _re_bugn
  _m_pac_bugn = _re_bugn.match(r"^(RFQ-.+)-(\\d{2})$", rfq)
  _pacote_rfq_bugn = _m_pac_bugn.group(1) if _m_pac_bugn else rfq
'''

alterados = []
for b in fluxo["config"]:
    if b["name"] not in BLOCOS_ALVO:
        continue
    src = b.get("jsonata") or ""
    if MARK in src:
        L("Bloco '%s' ja tem a correcao -- pulando" % b["name"])
        continue
    n = src.count(ANCORA)
    if n == 0:
        L("Bloco '%s': ancora nao encontrada, pulando" % b["name"])
        continue
    assert n == 1, "ancora encontrada %d vezes em %s (esperado 1)" % (n, b["name"])
    # insere o helper logo depois da linha "rfq = str(b.get(\"chaveRFQ\", \"\")).strip()"
    ancora_rfq_decl = None
    for cand in ['rfq = str(b.get("chaveRFQ", "")).strip()\n', 'rfq = str(begin.get("chaveRFQ", "")).strip()\n']:
        if cand in src:
            ancora_rfq_decl = cand
            break
    if not ancora_rfq_decl:
        L("Bloco '%s': nao achei a declaracao de 'rfq' para inserir o helper -- pulando" % b["name"])
        continue
    src = src.replace(ancora_rfq_decl, ancora_rfq_decl + "  " + PREFIXO_HELPER.strip() + "\n", 1)
    src = src.replace(ANCORA, NOVO, 1)
    src = "#%s\n" % MARK + src if not src.startswith("#python") else src.replace("#python,resultado!\n", "#python,resultado!\n# %s\n" % MARK, 1)
    b["jsonata"] = src
    alterados.append(b["name"])
    L("Bloco '%s' corrigido" % b["name"])

if not alterados:
    L("Nada a corrigir.")
    open("_bugn_p8_8495.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(0)

for nome in alterados:
    b = next(x for x in fluxo["config"] if x["name"] == nome)
    corpo = b["jsonata"].split("#python,resultado!\n", 1)[1]
    ast.parse(corpo)
L("TRAVA_OK: sintaxe Python valida em todos os blocos alterados")

assert [x.get("name") for x in fluxo["config"]] == sig_blocos_antes, "blocos mudaram"
assert fluxo.get("tree") == sig_tree_antes, "tree mudou"
by_name_orig = {b["name"]: b for b in orig["config"]}
difs = [b["name"] for b in fluxo["config"] if b != by_name_orig.get(b["name"])]
assert set(difs) == set(alterados), "blocos alterados inesperados: %s (esperado %s)" % (difs, alterados)
L("TRAVA_OK: apenas os blocos esperados mudaram -> %s" % sorted(difs))

fj = json.dumps(fluxo, ensure_ascii=False)
fu = urllib.parse.quote(fj, safe="")
fb = base64.b64encode(fu.encode()).decode()
rt = json.loads(urllib.parse.unquote(base64.b64decode(fb).decode()))
assert rt == fluxo, "round-trip divergiu"
L("FLUXO_B64 %d ROUNDTRIP_OK" % len(fb))

if not APPLY:
    L("\nDRY-RUN concluido. Nenhuma gravacao feita.")
    open("_bugn_p8_8495.txt", "w", encoding="utf-8").write("\n".join(log))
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
    open("_bugn_p8_8495.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(1)

time.sleep(2)
raw2 = api_post(token, "/Maestro", {"Chave": CHAVE}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
f2 = json.loads(json.loads(raw2)["TMaestro"]["Fluxo"])
b2 = {b["name"]: b for b in f2["config"]}
ok = all(MARK in b2[n]["jsonata"] for n in alterados)
L("VERIFICACAO: todos_com_marcador=%s" % ok)
open("_bugn_p8_8495.txt", "w", encoding="utf-8").write("\n".join(log))
