"""IAG-34 - correcao URGENTE (prioridade sobre a IAG-34 em si): a Table 28
ficou com /lista bloqueado apos a tentativa de editar seu schema (mesmo
padrao de bloqueio documentado no INCIDENTE-000004.md). Isso quebra as
entregas JA FEITAS da IAG-38/IAG-37/IAG-31 (que leem a Table 28 via /lista).

Solucao: substituir TODAS as leituras de /TablesMaestro28/lista por um
INDICE DE CHAVES mantido numa CONSTANTE do proprio Maestro 008784
(CST_INDICE_CHAVES_28, JSON array de chaves), + leitura via rota SINGULAR
(nao bloqueada) para cada chave do indice. O indice e atualizado a cada
SalvarComprador (adiciona a chave nova se ainda nao estiver lá).

Uso: python _iag34_p5_fix_indice_tabela28.py [--apply]
"""
import json, base64, urllib.parse, datetime, os, sys, time, urllib.error, http.client, ast
from _dm_conn import login, api_post, raw_put, HOST_ENV

APPLY = "--apply" in sys.argv
CHAVE = "008784"
CHAVES_CONHECIDAS_INICIAIS = [1365]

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
bkdir = os.path.join("backups", "IAG-34-P5-008784-%s" % ts)
os.makedirs(bkdir, exist_ok=True)
with open(os.path.join(bkdir, "maestro-008784-pre.json"), "w", encoding="utf-8") as f:
    json.dump(d, f, ensure_ascii=False, indent=2)
L("BACKUP salvo em %s" % bkdir)

sig_blocos_antes = [b.get("name") for b in fluxo["config"]]
orig = json.loads(fluxo_str_orig)
blocos = {b["name"]: b for b in fluxo["config"]}

# ---------------------------------------------------------------------------
# PASSO 0: constante nova com o indice de chaves + bloco que a expoe
# ---------------------------------------------------------------------------
consts = fluxo.setdefault("constants", [])
nomes_consts = [c["key"] for c in consts]
if "CST_INDICE_CHAVES_28" not in nomes_consts:
    consts.append({"key": "CST_INDICE_CHAVES_28", "value": json.dumps(CHAVES_CONHECIDAS_INICIAIS)})
    L("PASSO 0 OK: constante CST_INDICE_CHAVES_28 criada com %s" % CHAVES_CONHECIDAS_INICIAIS)
else:
    L("PASSO 0: constante ja existe")

if "PARSE_Config28" not in blocos:
    fluxo["config"].insert(1, {"name": "PARSE_Config28", "jsonata": '{\n  "indice_chaves_28": {{CST_INDICE_CHAVES_28}}\n}',
        "response_model": {"indice_chaves_28": ""}})
    L("PASSO 0b OK: bloco PARSE_Config28 adicionado")
    tree_antiga = fluxo["tree"]
    tree_antiga = tree_antiga.replace("BEGIN_init.PARSE_Authorization", "BEGIN_init.PARSE_Config28.PARSE_Authorization")
    if not tree_antiga.startswith("BEGIN_init;BEGIN_init.PARSE_Config28;"):
        tree_antiga = tree_antiga.replace("BEGIN_init;", "BEGIN_init;BEGIN_init.PARSE_Config28;", 1)
    fluxo["tree"] = tree_antiga
    L("Tree atualizada: PARSE_Config28 inserido entre BEGIN_init e PARSE_Authorization")
else:
    L("PASSO 0b: bloco PARSE_Config28 ja existe")

blocos = {b["name"]: b for b in fluxo["config"]}

# ---------------------------------------------------------------------------
# PASSO 1: PARSE_ListarCompradoresConfig -- troca /lista por indice+singular
# ---------------------------------------------------------------------------
pl = blocos["PARSE_ListarCompradoresConfig"]
jz = pl["jsonata"]
len_antes = len(jz)

ANCORA_LISTA28 = (
    ' try:\n'
    '  r = requests.post("https://api.desk.ms/TablesMaestro28/lista", headers=H, json={"Pesquisa": "", "Ativo": "1"}, timeout=30)\n'
    '  linhas = (r.json() or {}).get("root") or []\n'
)
assert jz.count(ANCORA_LISTA28) == 1, "ancora de /lista no PARSE_ListarCompradoresConfig nao encontrada"
NOVO_LISTA28 = (
    ' try:\n'
    '  indice = memoria.get("PARSE_Config28", {}).get("indice_chaves_28", []) or []\n'
    '  linhas = []\n'
    '  for ch in indice:\n'
    '   try:\n'
    '    rr = requests.post("https://api.desk.ms/TablesMaestro28", headers=H, json={"Chave": ch}, timeout=15)\n'
    '    row = (rr.json() or {}).get("TTableMaestro") or {}\n'
    '    if row.get("Campo26"):\n'
    '     linhas.append(row)\n'
    '   except Exception:\n'
    '    pass\n'
)
assert jz.count(NOVO_LISTA28) == 0
jz2 = jz.replace(ANCORA_LISTA28, NOVO_LISTA28, 1)
assert jz2 != jz
jz = jz2
L("PASSO 1 OK: PARSE_ListarCompradoresConfig usa indice+rota singular")

pl["jsonata"] = jz
L("Tamanho PARSE_ListarCompradoresConfig: antes=%d depois=%d" % (len_antes, len(jz)))

fjson_check = json.dumps(fluxo, ensure_ascii=False)
json.loads(fjson_check)
print("JSON valido ate aqui.")

import pickle
with open("_iag34_fluxo_parcial.pkl", "wb") as f:
    pickle.dump(fluxo, f)
with open("_iag34_fluxo_parcial_orig.pkl", "wb") as f:
    pickle.dump(orig, f)
print("Estado salvo para continuar")
open("_iag34_p5_fix_indice_tabela28.txt", "w", encoding="utf-8").write("\n".join(log))
