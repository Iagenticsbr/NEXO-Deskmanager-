"""IAG-31 - corrige PARSE_ListarCompradoresConfig (Maestro 008784) para
excluir a linha marcadora de config (__CONFIG_APROVADOR_OBRIGATORIO__) da
lista de compradores reais.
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
bkdir = os.path.join("backups", "IAG-31-P13-008784-%s" % ts)
os.makedirs(bkdir, exist_ok=True)
with open(os.path.join(bkdir, "maestro-008784-pre.json"), "w", encoding="utf-8") as f:
    json.dump(d, f, ensure_ascii=False, indent=2)
L("BACKUP salvo em %s" % bkdir)

sig_blocos_antes = [b.get("name") for b in fluxo["config"]]
orig = json.loads(fluxo_str_orig)
blocos = {b["name"]: b for b in fluxo["config"]}
pl = blocos["PARSE_ListarCompradoresConfig"]
jz = pl["jsonata"]
len_antes = len(jz)

ANCORA = (
    '  linhas = (r.json() or {}).get("root") or []\n'
    '  compradores = []\n'
    '  for x in linhas:\n'
    '   if str(x.get("Campo31", "S")).upper() == "N":\n'
    '    continue\n'
)
assert jz.count(ANCORA) == 1, "ancora nao encontrada (ou nao e unica)"
NOVO = (
    '  linhas = (r.json() or {}).get("root") or []\n'
    '  compradores = []\n'
    '  for x in linhas:\n'
    '   if str(x.get("Campo26", "")).startswith("__CONFIG_"):\n'
    '    continue\n'
    '   if str(x.get("Campo31", "S")).upper() == "N":\n'
    '    continue\n'
)
assert jz.count(NOVO) == 0
jz2 = jz.replace(ANCORA, NOVO, 1)
assert jz2 != jz
jz = jz2
L("PASSO OK: linhas de config (__CONFIG_*) excluidas da lista de compradores")

pl["jsonata"] = jz
L("Tamanho: antes=%d depois=%d" % (len_antes, len(jz)))

nomes_depois = [b.get("name") for b in fluxo["config"]]
assert nomes_depois == sig_blocos_antes
L("TRAVA_OK: nenhum bloco adicionado/removido")

by_name_orig = {b["name"]: b for b in orig["config"]}
difs = [b["name"] for b in fluxo["config"] if by_name_orig.get(b["name"]) != b]
assert difs == ["PARSE_ListarCompradoresConfig"], "blocos alterados fora do esperado: %s" % difs
L("TRAVA_OK: unico bloco alterado foi PARSE_ListarCompradoresConfig")

ast.parse(jz.split("#python,resultado!\n", 1)[1])
L("TRAVA_OK: sintaxe Python valida")

fjson = json.dumps(fluxo, ensure_ascii=False)
json.loads(fjson)
fu = urllib.parse.quote(fjson, safe="")
fb64 = base64.b64encode(fu.encode()).decode()
rt = json.loads(urllib.parse.unquote(base64.b64decode(fb64).decode()))
assert rt == fluxo
L("TRAVA_OK: round-trip confere. len_b64=%d" % len(fb64))

if not APPLY:
    L("\nDRY-RUN concluido.")
    open("_iag31_p13_filtrar_config.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(0)

dados = json.dumps({"TMaestro": {"Chave": CHAVE, "Fluxo": fb64, "Panel": "FluxoMConstrutor"}}, ensure_ascii=False)
body = "Dados=" + urllib.parse.quote(dados) + "&Menu=FluxoMConstrutor&App=Ticket"
sucesso = False
for tent in range(1, 40):
    try:
        resp = raw_put(token, "/Maestro", body, host=HOST_ENV)
        L("TENTATIVA %d -> 200" % tent)
        sucesso = True
        break
    except urllib.error.HTTPError as e:
        L("TENTATIVA %d -> HTTP-%d" % (tent, e.code))
        time.sleep(1 + tent * 0.5)
    except (http.client.RemoteDisconnected, ConnectionResetError, urllib.error.URLError) as e:
        L("TENTATIVA %d -> ERRO CONEXAO" % tent)
        time.sleep(1 + tent * 0.5)
if not sucesso:
    L("FALHOU")
    open("_iag31_p13_filtrar_config.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(1)
time.sleep(2)
raw2 = api_post(token, "/Maestro", {"Chave": CHAVE}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
f2 = json.loads(json.loads(raw2)["TMaestro"]["Fluxo"])
b2 = {b["name"]: b for b in f2["config"]}
ok1 = "__CONFIG_" in b2["PARSE_ListarCompradoresConfig"]["jsonata"]
L("VERIFICACAO: filtro_ok=%s" % ok1)
open("_iag31_p13_filtrar_config.txt", "w", encoding="utf-8").write("\n".join(log))
