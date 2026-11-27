"""IAG-34 - correcao final (ajuste de ancora): reverte o scan paralelo
REAL em produção (max_workers=40, range(1,1600)) para leitura via indice de
constante, nos 3 blocos do Maestro 008784.
"""
import json, base64, urllib.parse, datetime, os, sys, time, urllib.error, http.client, ast
from _dm_conn import login, api_post, raw_put, HOST_ENV

APPLY = "--apply" in sys.argv
token = login()

raw = api_post(token, "/Maestro", {"Chave": "008784"}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
d = json.loads(raw)
fluxo_str_orig = d["TMaestro"]["Fluxo"]
fluxo = json.loads(fluxo_str_orig)
ts = datetime.datetime.now().strftime("%Y%m%dT%H%M%S")
bkdir = os.path.join("backups", "IAG-34-P11-008784-%s" % ts)
os.makedirs(bkdir, exist_ok=True)
with open(os.path.join(bkdir, "maestro-008784-pre.json"), "w", encoding="utf-8") as f:
    json.dump(d, f, ensure_ascii=False, indent=2)
print("BACKUP salvo em", bkdir)

blocos = {b["name"]: b for b in fluxo["config"]}
sig_blocos_antes = [b.get("name") for b in fluxo["config"]]
orig = json.loads(fluxo_str_orig)

SCAN_LINHAS_REAL = (
    '  from concurrent.futures import ThreadPoolExecutor\n'
    '  def _busca_ch(ch):\n'
    '   try:\n'
    '    rr = requests.post("https://api.desk.ms/TablesMaestro28", headers=H, json={"Chave": ch}, timeout=8)\n'
    '    row = (rr.json() or {}).get("TTableMaestro") or {}\n'
    '    return row if row.get("Campo26") else None\n'
    '   except Exception:\n'
    '    return None\n'
    '  linhas = []\n'
    '  with ThreadPoolExecutor(max_workers=40) as ex:\n'
    '   for row in ex.map(_busca_ch, range(1, 1600)):\n'
    '    if row:\n'
    '     linhas.append(row)\n'
)
INDICE_LINHAS = (
    '  indice = memoria.get("PARSE_Config28", {}).get("indice_chaves_28", []) or []\n'
    '  linhas = []\n'
    '  for ch in indice:\n'
    '   try:\n'
    '    rr = requests.post("https://api.desk.ms/TablesMaestro28", headers=H, json={"Chave": ch}, timeout=10)\n'
    '    row = (rr.json() or {}).get("TTableMaestro") or {}\n'
    '    if row.get("Campo26"):\n'
    '     linhas.append(row)\n'
    '   except Exception:\n'
    '    pass\n'
)
SCAN_TODAS_REAL = SCAN_LINHAS_REAL.replace("linhas", "todas")
INDICE_TODAS = INDICE_LINHAS.replace("linhas", "todas")

alterados = []
for nome_bloco in ("PARSE_ListarCompradoresConfig", "PARSE_SalvarComprador", "PARSE_RemoverComprador"):
    bloco = blocos[nome_bloco]
    jz = bloco["jsonata"]
    mudou = False
    if SCAN_LINHAS_REAL in jz:
        jz = jz.replace(SCAN_LINHAS_REAL, INDICE_LINHAS, 1)
        mudou = True
    if SCAN_TODAS_REAL in jz:
        jz = jz.replace(SCAN_TODAS_REAL, INDICE_TODAS, 1)
        mudou = True
    if mudou:
        bloco["jsonata"] = jz
        alterados.append(nome_bloco)
        print("'%s': scan revertido para indice" % nome_bloco)
    else:
        print("AVISO: nenhum padrao de scan encontrado em '%s'" % nome_bloco)

nomes_depois = [b.get("name") for b in fluxo["config"]]
assert set(sig_blocos_antes) <= set(nomes_depois)
for nome_bloco in alterados:
    ast.parse(blocos[nome_bloco]["jsonata"].split("#python,resultado!\n", 1)[1])
print("TRAVA_OK: sintaxe valida para", alterados)

fjson = json.dumps(fluxo, ensure_ascii=False)
json.loads(fjson)
fu = urllib.parse.quote(fjson, safe="")
fb64 = base64.b64encode(fu.encode()).decode()
rt = json.loads(urllib.parse.unquote(base64.b64decode(fb64).decode()))
assert rt == fluxo
print("TRAVA_OK: round-trip confere. len_b64=%d" % len(fb64))

if not APPLY:
    print("\nDRY-RUN concluido.")
    raise SystemExit(0)

dados = json.dumps({"TMaestro": {"Chave": "008784", "Fluxo": fb64, "Panel": "FluxoMConstrutor"}}, ensure_ascii=False)
body = "Dados=" + urllib.parse.quote(dados) + "&Menu=FluxoMConstrutor&App=Ticket"
sucesso = False
for tent in range(1, 60):
    try:
        raw_put(token, "/Maestro", body, host=HOST_ENV)
        print("TENTATIVA %d -> 200" % tent)
        sucesso = True
        break
    except urllib.error.HTTPError as e:
        print("TENTATIVA %d -> HTTP-%d" % (tent, e.code))
        time.sleep(1 + tent * 0.5)
    except (http.client.RemoteDisconnected, ConnectionResetError, urllib.error.URLError):
        print("TENTATIVA %d -> ERRO CONEXAO" % tent)
        time.sleep(1 + tent * 0.5)
if not sucesso:
    print("FALHOU")
    raise SystemExit(1)

time.sleep(2)
raw2 = api_post(token, "/Maestro", {"Chave": "008784"}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
f2 = json.loads(json.loads(raw2)["TMaestro"]["Fluxo"])
b2 = {b["name"]: b for b in f2["config"]}
ok1 = "indice_chaves_28" in b2["PARSE_ListarCompradoresConfig"]["jsonata"]
ok2 = "indice_chaves_28" in b2["PARSE_RemoverComprador"]["jsonata"]
print("VERIFICACAO: listar_usa_indice=%s remover_usa_indice=%s" % (ok1, ok2))
