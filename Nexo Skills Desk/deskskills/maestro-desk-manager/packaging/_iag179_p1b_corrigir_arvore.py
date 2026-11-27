"""IAG-179 - CORRECAO: o deploy anterior colocou CASE_ListarRegistros/
PARSE_ListarRegistros como filhos de TRUE_Existe_Tipo_de_Acao, mas TODOS os
outros CASE_ (Classificar, Aprovar, Reprovar, SLAEscalonar) sao filhos de
HTTP_Registros_RC (que por sua vez e filho de TRUE_). Por isso a acao nunca
era alcancada (o fluxo testava os CASE_ dentro de HTTP_Registros_RC, nao
achava, e so sobrava o 500-FALSE).

Corrige MOVENDO os 2 caminhos errados da tree para o lugar certo (filho de
HTTP_Registros_RC), sem duplicar os blocos de config (eles continuam os
mesmos, so a arvore de execucao muda).

Uso:
  python _iag179_p1b_corrigir_arvore.py            -> dry-run
  python _iag179_p1b_corrigir_arvore.py --apply    -> aplica
"""
import json, base64, urllib.parse, datetime, os, sys, time, urllib.error, http.client
from _dm_conn import login, api_post, raw_put, HOST_ENV

APPLY = "--apply" in sys.argv
CHAVE = "8162"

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
bkdir = os.path.join("backups", "IAG-179-P1b-8162-%s" % ts)
os.makedirs(bkdir, exist_ok=True)
with open(os.path.join(bkdir, "maestro-8162-pre.json"), "w", encoding="utf-8") as f:
    json.dump(d, f, ensure_ascii=False, indent=2)
L("BACKUP salvo em %s" % bkdir)

sig_blocos_antes = [b.get("name") for b in fluxo["config"]]
orig = json.loads(fluxo_str_orig)

tree_itens = fluxo["tree"].split(";")
ERRADO_CASE = "BEGIN_init.PARSE_Authorization.IF_Existe_Tipo_de_Acao.TRUE_Existe_Tipo_de_Acao.CASE_ListarRegistros"
ERRADO_PARSE = ERRADO_CASE + ".PARSE_ListarRegistros"
assert ERRADO_CASE in tree_itens, "caminho errado nao encontrado -- ja foi corrigido?"
assert ERRADO_PARSE in tree_itens, "caminho errado (parse) nao encontrado"

caminho_http_registros = next((x for x in tree_itens if x.endswith(".HTTP_Registros_RC")), None)
assert caminho_http_registros, "nao encontrei HTTP_Registros_RC na tree"
CERTO_CASE = caminho_http_registros + ".CASE_ListarRegistros"
CERTO_PARSE = CERTO_CASE + ".PARSE_ListarRegistros"

novos_itens = [x for x in tree_itens if x not in (ERRADO_CASE, ERRADO_PARSE)]
if CERTO_CASE not in novos_itens:
    novos_itens.append(CERTO_CASE)
if CERTO_PARSE not in novos_itens:
    novos_itens.append(CERTO_PARSE)
fluxo["tree"] = ";".join(novos_itens)
L("Tree corrigida: removido %s e %s; adicionado %s e %s" % (ERRADO_CASE, ERRADO_PARSE, CERTO_CASE, CERTO_PARSE))

# ---------------------------------------------------------------------------
# TRAVAS
# ---------------------------------------------------------------------------
nomes_depois = [b.get("name") for b in fluxo["config"]]
assert nomes_depois == sig_blocos_antes, "esta correcao NAO deveria alterar a lista de blocos de config"
L("TRAVA_OK: lista de blocos de config inalterada (so a tree mudou)")

by_name_orig = {b["name"]: b for b in orig["config"]}
difs = [b["name"] for b in fluxo["config"] if by_name_orig.get(b["name"]) != b]
assert difs == [], "nenhum bloco de config deveria ter mudado: %s" % difs
L("TRAVA_OK: nenhum bloco de config foi alterado (apenas a arvore de execucao)")

assert CERTO_CASE in fluxo["tree"]
assert CERTO_PARSE in fluxo["tree"]
assert ERRADO_CASE not in fluxo["tree"].split(";")
L("TRAVA_OK: tree final confere com o esperado")

fjson = json.dumps(fluxo, ensure_ascii=False)
json.loads(fjson)
fu = urllib.parse.quote(fjson, safe="")
fb64 = base64.b64encode(fu.encode()).decode()
rt = json.loads(urllib.parse.unquote(base64.b64decode(fb64).decode()))
assert rt == fluxo, "round-trip do base64 divergiu!"
L("TRAVA_OK: round-trip base64(urlencode(json)) confere. len_b64=%d" % len(fb64))

if not APPLY:
    L("\nDRY-RUN concluido. Nenhuma gravacao feita.")
    open("_iag179_p1b_corrigir_arvore.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(0)

dados = json.dumps({"TMaestro": {"Chave": CHAVE, "Fluxo": fb64, "Panel": "FluxoMConstrutor"}}, ensure_ascii=False)
body = "Dados=" + urllib.parse.quote(dados) + "&Menu=FluxoMConstrutor&App=Ticket"

sucesso = False
MAX_TENTATIVAS = 60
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
    open("_iag179_p1b_corrigir_arvore.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(1)

time.sleep(2)
raw2 = api_post(token, "/Maestro", {"Chave": CHAVE}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
f2 = json.loads(json.loads(raw2)["TMaestro"]["Fluxo"])
ok1 = CERTO_CASE in f2["tree"]
ok2 = CERTO_PARSE in f2["tree"]
ok3 = ERRADO_CASE not in f2["tree"].split(";")
L("VERIFICACAO: caminho_certo_presente=%s/%s caminho_errado_removido=%s" % (ok1, ok2, ok3))
open("_iag179_p1b_corrigir_arvore.txt", "w", encoding="utf-8").write("\n".join(log))
