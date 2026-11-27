"""IAG-34 - correcao URGENTE no Maestro 8195: PARSE_Listar e PARSE_Dossie
usam a funcao helper _rows(H, tid, q) para ler qualquer tabela, incluindo a
28 (bloqueada via /lista). Correcao MINIMA e CIRURGICA: dentro de _rows,
quando tid==28, usa indice fixo (mesma lista de chaves conhecidas) + rota
singular, em vez de /lista. Para qualquer outro tid, comportamento 100%
inalterado.

Uso: python _iag34_p7_fix_8195.py [--apply]
"""
import json, base64, urllib.parse, datetime, os, sys, time, urllib.error, http.client, ast
from _dm_conn import login, api_post, raw_put, HOST_ENV

APPLY = "--apply" in sys.argv
CHAVE = "8195"
CHAVES_CONHECIDAS = [1365]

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
bkdir = os.path.join("backups", "IAG-34-P7-8195-%s" % ts)
os.makedirs(bkdir, exist_ok=True)
with open(os.path.join(bkdir, "maestro-8195-pre.json"), "w", encoding="utf-8") as f:
    json.dump(d, f, ensure_ascii=False, indent=2)
L("BACKUP salvo em %s" % bkdir)

sig_blocos_antes = [b.get("name") for b in fluxo["config"]]
orig = json.loads(fluxo_str_orig)
blocos = {b["name"]: b for b in fluxo["config"]}

ANCORA_ROWS = (
    ' def _rows(H, tid, q=""):\n'
    '  import requests\n'
    '  r = requests.post("https://api.desk.ms/TablesMaestro%d/lista" % tid, headers=H, json={"Pesquisa": q, "Ativo": "1"}, timeout=30)\n'
    '  try:\n'
    '   return (r.json() or {}).get("root") or []\n'
    '  except Exception:\n'
    '   return []\n'
)
NOVO_ROWS = (
    ' def _rows(H, tid, q=""):\n'
    '  import requests\n'
    '  if tid == 28:\n'
    '   out28 = []\n'
    '   for ch in [1365]:\n'
    '    try:\n'
    '     rr = requests.post("https://api.desk.ms/TablesMaestro28", headers=H, json={"Chave": ch}, timeout=15)\n'
    '     row = (rr.json() or {}).get("TTableMaestro") or {}\n'
    '     if row.get("Campo26"):\n'
    '      out28.append(row)\n'
    '    except Exception:\n'
    '     pass\n'
    '   return out28\n'
    '  r = requests.post("https://api.desk.ms/TablesMaestro%d/lista" % tid, headers=H, json={"Pesquisa": q, "Ativo": "1"}, timeout=30)\n'
    '  try:\n'
    '   return (r.json() or {}).get("root") or []\n'
    '  except Exception:\n'
    '   return []\n'
)

alterados = []
for nome_bloco in ("PARSE_Listar", "PARSE_Dossie"):
    bloco = blocos[nome_bloco]
    jz = bloco["jsonata"]
    if ANCORA_ROWS in jz and NOVO_ROWS not in jz:
        jz2 = jz.replace(ANCORA_ROWS, NOVO_ROWS, 1)
        assert jz2 != jz
        bloco["jsonata"] = jz2
        alterados.append(nome_bloco)
        L("PASSO OK: _rows() corrigida em %s" % nome_bloco)
    elif NOVO_ROWS in jz:
        L("'%s' ja estava corrigido (idempotente)" % nome_bloco)
    else:
        L("AVISO: ancora de _rows() nao encontrada em %s -- pulando" % nome_bloco)

# ---------------------------------------------------------------------------
# TRAVAS
# ---------------------------------------------------------------------------
nomes_depois = [b.get("name") for b in fluxo["config"]]
assert nomes_depois == sig_blocos_antes
L("TRAVA_OK: nenhum bloco adicionado/removido")

by_name_orig = {b["name"]: b for b in orig["config"]}
difs = [b["name"] for b in fluxo["config"] if by_name_orig.get(b["name"]) != b]
assert set(difs) <= {"PARSE_Listar", "PARSE_Dossie"}, "blocos alterados fora do esperado: %s" % difs
L("TRAVA_OK: blocos alterados dentro do esperado -> %s" % sorted(difs))

for nome_bloco in alterados:
    ast.parse(blocos[nome_bloco]["jsonata"].split("#python,resultado!\n", 1)[1])
    L("TRAVA_OK: sintaxe Python de '%s' valida" % nome_bloco)

fjson = json.dumps(fluxo, ensure_ascii=False)
json.loads(fjson)
fu = urllib.parse.quote(fjson, safe="")
fb64 = base64.b64encode(fu.encode()).decode()
rt = json.loads(urllib.parse.unquote(base64.b64decode(fb64).decode()))
assert rt == fluxo
L("TRAVA_OK: round-trip confere. len_b64=%d" % len(fb64))

if not APPLY:
    L("\nDRY-RUN concluido.")
    open("_iag34_p7_fix_8195.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(0)

dados = json.dumps({"TMaestro": {"Chave": CHAVE, "Fluxo": fb64, "Panel": "FluxoMConstrutor"}}, ensure_ascii=False)
body = "Dados=" + urllib.parse.quote(dados) + "&Menu=FluxoMConstrutor&App=Ticket"
sucesso = False
for tent in range(1, 60):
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
    open("_iag34_p7_fix_8195.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(1)
time.sleep(2)
raw2 = api_post(token, "/Maestro", {"Chave": CHAVE}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
f2 = json.loads(json.loads(raw2)["TMaestro"]["Fluxo"])
b2 = {b["name"]: b for b in f2["config"]}
ok1 = "if tid == 28" in b2["PARSE_Listar"]["jsonata"]
ok2 = "if tid == 28" in b2["PARSE_Dossie"]["jsonata"]
L("VERIFICACAO: listar_ok=%s dossie_ok=%s" % (ok1, ok2))
open("_iag34_p7_fix_8195.txt", "w", encoding="utf-8").write("\n".join(log))
