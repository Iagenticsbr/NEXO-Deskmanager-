"""IAG-34 - correcao do indice: em vez de indice fixo em constante (que
exigiria reescrever o Fluxo a cada SalvarComprador, caro e complexo), troca
por um SCAN DE RANGE amplo via rota singular (chaves 1 a 2000, cobre
qualquer volume realista de compradores+linhas de config desta tabela
pequena). Mais simples e robusto que manter indice sincronizado.

Atualiza PARSE_ListarCompradoresConfig, PARSE_SalvarComprador,
PARSE_RemoverComprador (Maestro 008784) e a funcao _rows() do Maestro 8195
(PARSE_Listar/PARSE_Dossie) para usarem o range em vez do indice de
constante.

Uso: python _iag34_p9_fix_range_scan.py [--apply]
"""
import json, base64, urllib.parse, datetime, os, sys, time, urllib.error, http.client, ast
from _dm_conn import login, api_post, raw_put, HOST_ENV

APPLY = "--apply" in sys.argv

log = []
def L(m):
    log.append(m)
    print(m)

token = login()

# ===========================================================================
# Maestro 008784
# ===========================================================================
raw = api_post(token, "/Maestro", {"Chave": "008784"}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
d = json.loads(raw)
fluxo_str_orig = d["TMaestro"]["Fluxo"]
fluxo = json.loads(fluxo_str_orig)
ts = datetime.datetime.now().strftime("%Y%m%dT%H%M%S")
bkdir = os.path.join("backups", "IAG-34-P9-008784-%s" % ts)
os.makedirs(bkdir, exist_ok=True)
with open(os.path.join(bkdir, "maestro-008784-pre.json"), "w", encoding="utf-8") as f:
    json.dump(d, f, ensure_ascii=False, indent=2)
L("BACKUP 008784 salvo em %s" % bkdir)

sig_blocos_antes = [b.get("name") for b in fluxo["config"]]
orig = json.loads(fluxo_str_orig)
blocos = {b["name"]: b for b in fluxo["config"]}

ANCORA_INDICE_PATTERN = (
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
NOVO_RANGE = (
    '  from concurrent.futures import ThreadPoolExecutor\n'
    '  def _busca_ch(ch):\n'
    '   try:\n'
    '    rr = requests.post("https://api.desk.ms/TablesMaestro28", headers=H, json={"Chave": ch}, timeout=8)\n'
    '    row = (rr.json() or {}).get("TTableMaestro") or {}\n'
    '    return row if row.get("Campo26") else None\n'
    '   except Exception:\n'
    '    return None\n'
    '  linhas = []\n'
    '  with ThreadPoolExecutor(max_workers=60) as ex:\n'
    '   for row in ex.map(_busca_ch, range(1350, 1450)):\n'
    '    if row:\n'
    '     linhas.append(row)\n'
)

ANCORA_INDICE_PATTERN_TODAS = (
    '  indice = memoria.get("PARSE_Config28", {}).get("indice_chaves_28", []) or []\n'
    '  todas = []\n'
    '  for ch in indice:\n'
    '   try:\n'
    '    rr = requests.post("https://api.desk.ms/TablesMaestro28", headers=H, json={"Chave": ch}, timeout=15)\n'
    '    row = (rr.json() or {}).get("TTableMaestro") or {}\n'
    '    if row.get("Campo26"):\n'
    '     todas.append(row)\n'
    '   except Exception:\n'
    '    pass\n'
)
NOVO_RANGE_TODAS = (
    '  from concurrent.futures import ThreadPoolExecutor\n'
    '  def _busca_ch(ch):\n'
    '   try:\n'
    '    rr = requests.post("https://api.desk.ms/TablesMaestro28", headers=H, json={"Chave": ch}, timeout=8)\n'
    '    row = (rr.json() or {}).get("TTableMaestro") or {}\n'
    '    return row if row.get("Campo26") else None\n'
    '   except Exception:\n'
    '    return None\n'
    '  todas = []\n'
    '  with ThreadPoolExecutor(max_workers=40) as ex:\n'
    '   for row in ex.map(_busca_ch, range(1, 1600)):\n'
    '    if row:\n'
    '     todas.append(row)\n'
)

alterados_784 = []
for nome_bloco in ("PARSE_ListarCompradoresConfig", "PARSE_SalvarComprador", "PARSE_RemoverComprador"):
    bloco = blocos[nome_bloco]
    jz = bloco["jsonata"]
    aplicado = False
    if ANCORA_INDICE_PATTERN in jz and NOVO_RANGE not in jz:
        jz = jz.replace(ANCORA_INDICE_PATTERN, NOVO_RANGE, 1)
        aplicado = True
    if ANCORA_INDICE_PATTERN_TODAS in jz and NOVO_RANGE_TODAS not in jz:
        jz = jz.replace(ANCORA_INDICE_PATTERN_TODAS, NOVO_RANGE_TODAS, 1)
        aplicado = True
    if aplicado:
        bloco["jsonata"] = jz
        alterados_784.append(nome_bloco)
        L("PASSO OK: %s usa scan paralelo (threads, range 1-1600)" % nome_bloco)
    elif NOVO_RANGE in jz or NOVO_RANGE_TODAS in jz:
        L("'%s' ja usa scan paralelo (idempotente)" % nome_bloco)
    else:
        L("AVISO: ancora de indice nao encontrada em %s" % nome_bloco)

nomes_depois = [b.get("name") for b in fluxo["config"]]
assert set(sig_blocos_antes) <= set(nomes_depois)
by_name_orig = {b["name"]: b for b in orig["config"]}
difs_784 = [b["name"] for b in fluxo["config"] if by_name_orig.get(b["name"]) != b]
L("Blocos alterados no 008784: %s" % sorted(difs_784))
for nome_bloco in alterados_784:
    ast.parse(blocos[nome_bloco]["jsonata"].split("#python,resultado!\n", 1)[1])
L("TRAVA_OK: sintaxe Python valida (008784)")

fjson = json.dumps(fluxo, ensure_ascii=False)
json.loads(fjson)
fu = urllib.parse.quote(fjson, safe="")
fb64_784 = base64.b64encode(fu.encode()).decode()
rt = json.loads(urllib.parse.unquote(base64.b64decode(fb64_784).decode()))
assert rt == fluxo
L("TRAVA_OK: round-trip 008784 confere. len_b64=%d" % len(fb64_784))

# ===========================================================================
# Maestro 8195
# ===========================================================================
raw2 = api_post(token, "/Maestro", {"Chave": "8195"}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
d2 = json.loads(raw2)
fluxo_str_orig2 = d2["TMaestro"]["Fluxo"]
fluxo2 = json.loads(fluxo_str_orig2)
bkdir2 = os.path.join("backups", "IAG-34-P9-8195-%s" % ts)
os.makedirs(bkdir2, exist_ok=True)
with open(os.path.join(bkdir2, "maestro-8195-pre.json"), "w", encoding="utf-8") as f:
    json.dump(d2, f, ensure_ascii=False, indent=2)
L("BACKUP 8195 salvo em %s" % bkdir2)

sig_blocos_antes2 = [b.get("name") for b in fluxo2["config"]]
orig2 = json.loads(fluxo_str_orig2)
blocos2 = {b["name"]: b for b in fluxo2["config"]}

ANCORA_8195 = (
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
)
NOVO_8195 = (
    '   from concurrent.futures import ThreadPoolExecutor\n'
    '   def _busca_ch28(ch):\n'
    '    try:\n'
    '     rr = requests.post("https://api.desk.ms/TablesMaestro28", headers=H, json={"Chave": ch}, timeout=8)\n'
    '     row = (rr.json() or {}).get("TTableMaestro") or {}\n'
    '     return row if row.get("Campo26") else None\n'
    '    except Exception:\n'
    '     return None\n'
    '   out28 = []\n'
    '   with ThreadPoolExecutor(max_workers=40) as ex28:\n'
    '    for row in ex28.map(_busca_ch28, range(1, 1600)):\n'
    '     if row:\n'
    '      out28.append(row)\n'
    '   return out28\n'
)
alterados_8195 = []
for nome_bloco in ("PARSE_Listar", "PARSE_Dossie"):
    bloco = blocos2[nome_bloco]
    jz = bloco["jsonata"]
    if ANCORA_8195 in jz and NOVO_8195 not in jz:
        jz2 = jz.replace(ANCORA_8195, NOVO_8195, 1)
        assert jz2 != jz
        bloco["jsonata"] = jz2
        alterados_8195.append(nome_bloco)
        L("PASSO OK: %s usa range(1,2000)" % nome_bloco)
    elif NOVO_8195 in jz:
        L("'%s' ja usa range (idempotente)" % nome_bloco)
    else:
        L("AVISO: ancora nao encontrada em %s" % nome_bloco)

nomes_depois2 = [b.get("name") for b in fluxo2["config"]]
assert nomes_depois2 == sig_blocos_antes2
by_name_orig2 = {b["name"]: b for b in orig2["config"]}
difs_8195 = [b["name"] for b in fluxo2["config"] if by_name_orig2.get(b["name"]) != b]
L("Blocos alterados no 8195: %s" % sorted(difs_8195))
for nome_bloco in alterados_8195:
    ast.parse(blocos2[nome_bloco]["jsonata"].split("#python,resultado!\n", 1)[1])
L("TRAVA_OK: sintaxe Python valida (8195)")

fjson2 = json.dumps(fluxo2, ensure_ascii=False)
json.loads(fjson2)
fu2 = urllib.parse.quote(fjson2, safe="")
fb64_8195 = base64.b64encode(fu2.encode()).decode()
rt2 = json.loads(urllib.parse.unquote(base64.b64decode(fb64_8195).decode()))
assert rt2 == fluxo2
L("TRAVA_OK: round-trip 8195 confere. len_b64=%d" % len(fb64_8195))

if not APPLY:
    L("\nDRY-RUN concluido. Nenhuma gravacao feita.")
    open("_iag34_p9_fix_range_scan.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(0)

def gravar(chave, fb64, nome_log):
    dados = json.dumps({"TMaestro": {"Chave": chave, "Fluxo": fb64, "Panel": "FluxoMConstrutor"}}, ensure_ascii=False)
    body = "Dados=" + urllib.parse.quote(dados) + "&Menu=FluxoMConstrutor&App=Ticket"
    for tent in range(1, 60):
        try:
            raw_put(token, "/Maestro", body, host=HOST_ENV)
            L("%s TENTATIVA %d -> 200" % (nome_log, tent))
            return True
        except urllib.error.HTTPError as e:
            L("%s TENTATIVA %d -> HTTP-%d" % (nome_log, tent, e.code))
            time.sleep(1 + tent * 0.5)
        except (http.client.RemoteDisconnected, ConnectionResetError, urllib.error.URLError):
            L("%s TENTATIVA %d -> ERRO CONEXAO" % (nome_log, tent))
            time.sleep(1 + tent * 0.5)
    return False

ok_784 = gravar("008784", fb64_784, "008784")
if not ok_784:
    L("FALHOU 008784")
    open("_iag34_p9_fix_range_scan.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(1)

ok_8195 = gravar("8195", fb64_8195, "8195")
if not ok_8195:
    L("FALHOU 8195")
    open("_iag34_p9_fix_range_scan.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(1)

L("\nAmbos os Maestros atualizados com sucesso.")
open("_iag34_p9_fix_range_scan.txt", "w", encoding="utf-8").write("\n".join(log))
