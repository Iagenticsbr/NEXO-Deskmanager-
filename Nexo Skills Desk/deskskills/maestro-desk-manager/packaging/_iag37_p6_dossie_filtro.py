"""IAG-37 - Parte 3: PARSE_Dossie (Maestro 8195) tambem respeita o filtro de
categoria -- requisito explicito da spec "O comprador A nao ve NEM ACESSA
POR URL uma RC da categoria do comprador B". Como o Dossie e chamado
diretamente com chaveRFQ (equivalente a "acessar por URL"), aplicamos a
MESMA verificacao usada no Listar: se o operador tem vinculo de categoria e
a categoria da RFQ nao esta nesse vinculo, nega o acesso (erro "RFQ nao
encontrada" -- nao revela que a RFQ existe, so nega, por seguranca).

Retrocompatibilidade total: chamadas sem chaveOperador (ja existentes em
toda a sessao) continuam funcionando exatamente como antes.

Uso:
  python _iag37_p6_dossie_filtro.py            -> dry-run (nao grava)
  python _iag37_p6_dossie_filtro.py --apply    -> aplica de fato
"""
import json, base64, urllib.parse, datetime, os, sys, time, urllib.error, http.client, ast
from _dm_conn import login, api_post, raw_put, HOST_ENV

APPLY = "--apply" in sys.argv
CHAVE = "8195"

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
bkdir = os.path.join("backups", "IAG-37-P6-8195-%s" % ts)
os.makedirs(bkdir, exist_ok=True)
with open(os.path.join(bkdir, "maestro-8195-pre.json"), "w", encoding="utf-8") as f:
    json.dump(d, f, ensure_ascii=False, indent=2)
L("BACKUP salvo em %s" % bkdir)

sig_blocos_antes = [b.get("name") for b in fluxo["config"]]
orig = json.loads(fluxo_str_orig)
blocos = {b["name"]: b for b in fluxo["config"]}
pd = blocos["PARSE_Dossie"]
jz = pd["jsonata"]
len_antes = len(jz)

ANCORA = (
    '  q = rfqs[0]\n'
    '  fups = [f for f in _rows(H, 10, rfq) if str(f.get("Campo26")) == rfq]\n'
)
assert jz.count(ANCORA) == 1, "ancora nao encontrada (ou nao e unica)"
NOVO = (
    '  q = rfqs[0]\n'
    '\n'
    '  # IAG-37: comprador nao acessa por chaveRFQ direta uma RFQ fora das suas categorias\n'
    '  chave_op = str(b.get("chaveOperador", "")).strip()\n'
    '  papel = str(b.get("papel", "")).strip().lower()\n'
    '  if chave_op and papel != "gestor":\n'
    '   try:\n'
    '    linhas28 = _rows(H, 28)\n'
    '    vinculo = next((x for x in linhas28 if str(x.get("Campo26")) == chave_op and str(x.get("Campo31", "S")).upper() != "N"), None)\n'
    '    if vinculo:\n'
    '     cats_json = json.loads(vinculo.get("Campo29") or "[]")\n'
    '     categorias_comprador = set(str(c.get("categoria", "")).strip().lower() for c in cats_json if isinstance(c, dict) and c.get("categoria"))\n'
    '     cat_rfq = str(q.get("Campo38") or "").strip().lower()\n'
    '     if cat_rfq and cat_rfq not in categorias_comprador:\n'
    '      out["erro"] = "RFQ nao encontrada"\n'
    '      return out\n'
    '   except Exception:\n'
    '    pass\n'
    '\n'
    '  fups = [f for f in _rows(H, 10, rfq) if str(f.get("Campo26")) == rfq]\n'
)
assert jz.count(NOVO) == 0
jz2 = jz.replace(ANCORA, NOVO, 1)
assert jz2 != jz
jz = jz2
L("PASSO OK: verificacao de acesso por categoria inserida em PARSE_Dossie")

pd["jsonata"] = jz
L("Tamanho do PARSE_Dossie: antes=%d depois=%d (delta=%d)" % (len_antes, len(jz), len(jz) - len_antes))

# ---------------------------------------------------------------------------
# TRAVAS
# ---------------------------------------------------------------------------
nomes_depois = [b.get("name") for b in fluxo["config"]]
assert nomes_depois == sig_blocos_antes, "a lista/ordem de blocos nao deveria mudar"
L("TRAVA_OK: nenhum bloco adicionado/removido")

by_name_orig = {b["name"]: b for b in orig["config"]}
difs = [b["name"] for b in fluxo["config"] if by_name_orig.get(b["name"]) != b]
assert difs == ["PARSE_Dossie"], "blocos alterados fora do esperado: %s" % difs
L("TRAVA_OK: unico bloco alterado foi PARSE_Dossie")

ast.parse(jz.split("#python,resultado!\n", 1)[1])
L("TRAVA_OK: sintaxe Python valida (ast.parse)")

fjson = json.dumps(fluxo, ensure_ascii=False)
json.loads(fjson)
fu = urllib.parse.quote(fjson, safe="")
fb64 = base64.b64encode(fu.encode()).decode()
rt = json.loads(urllib.parse.unquote(base64.b64decode(fb64).decode()))
assert rt == fluxo, "round-trip do base64 divergiu!"
L("TRAVA_OK: round-trip base64(urlencode(json)) confere. len_b64=%d" % len(fb64))

if not APPLY:
    L("\nDRY-RUN concluido. Nenhuma gravacao feita.")
    open("_iag37_p6_dossie_filtro.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(0)

dados = json.dumps({"TMaestro": {"Chave": CHAVE, "Fluxo": fb64, "Panel": "FluxoMConstrutor"}}, ensure_ascii=False)
body = "Dados=" + urllib.parse.quote(dados) + "&Menu=FluxoMConstrutor&App=Ticket"

sucesso = False
MAX_TENTATIVAS = 40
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
    open("_iag37_p6_dossie_filtro.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(1)

time.sleep(2)
raw2 = api_post(token, "/Maestro", {"Chave": CHAVE}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
f2 = json.loads(json.loads(raw2)["TMaestro"]["Fluxo"])
b2 = {b["name"]: b for b in f2["config"]}
ok1 = "chaveOperador" in b2["PARSE_Dossie"]["jsonata"]
L("VERIFICACAO: dossie_filtro_ok=%s" % ok1)
open("_iag37_p6_dossie_filtro.txt", "w", encoding="utf-8").write("\n".join(log))
