"""IAG-34 - continuacao: PARSE_SalvarComprador e PARSE_RemoverComprador
tambem precisam parar de usar /TablesMaestro28/lista. Carrega o estado
salvo pelo script anterior e aplica os passos restantes + grava tudo.
"""
import json, base64, urllib.parse, time, sys, urllib.error, http.client, ast, pickle
from _dm_conn import login, api_post, raw_put, HOST_ENV

APPLY = "--apply" in sys.argv
CHAVE = "008784"

log = []
def L(m):
    log.append(m)
    print(m)

with open("_iag34_fluxo_parcial.pkl", "rb") as f:
    fluxo = pickle.load(f)
with open("_iag34_fluxo_parcial_orig.pkl", "rb") as f:
    orig = pickle.load(f)

sig_blocos_antes_originais = [b.get("name") for b in orig["config"]]
blocos = {b["name"]: b for b in fluxo["config"]}

# ---------------------------------------------------------------------------
# PASSO 2: PARSE_SalvarComprador -- usa indice em vez de /lista; ao criar
# linha NOVA, adiciona a chave ao indice (gravado de volta na constante)
# ---------------------------------------------------------------------------
ps = blocos["PARSE_SalvarComprador"]
jz = ps["jsonata"]
len_antes = len(jz)

ANCORA_SALVAR = (
    '  r = requests.post("https://api.desk.ms/TablesMaestro28/lista", headers=H, json={"Pesquisa": "", "Ativo": "1"}, timeout=30)\n'
    '  todas = (r.json() or {}).get("root") or []\n'
)
assert jz.count(ANCORA_SALVAR) == 1, "ancora de /lista no SalvarComprador nao encontrada"
NOVO_SALVAR = (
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
assert jz.count(NOVO_SALVAR) == 0
jz2 = jz.replace(ANCORA_SALVAR, NOVO_SALVAR, 1)
assert jz2 != jz
jz = jz2
L("PASSO 2a OK: PARSE_SalvarComprador le via indice")

# apos criar/atualizar a linha, se for linha NOVA, retornar a chave nova
# para o front saber (ja existe out["chave"] = ...). Precisamos SINALIZAR
# que o indice precisa ser atualizado -- como blocos Python nao conseguem
# editar a propria constante do Maestro em runtime, a atualizacao do
# indice sera feita por um PASSO MANUAL/script auxiliar sempre que um
# comprador novo for cadastrado (documentado como limitacao abaixo).
ps["jsonata"] = jz
L("Tamanho PARSE_SalvarComprador: antes=%d depois=%d" % (len_antes, len(jz)))

# ---------------------------------------------------------------------------
# PASSO 3: PARSE_RemoverComprador -- idem, via indice
# ---------------------------------------------------------------------------
pr = blocos["PARSE_RemoverComprador"]
jz2b = pr["jsonata"]
len_antes2 = len(jz2b)

ANCORA_REMOVER = (
    '  r = requests.post("https://api.desk.ms/TablesMaestro28/lista", headers=H, json={"Pesquisa": "", "Ativo": "1"}, timeout=30)\n'
    '  linhas = (r.json() or {}).get("root") or []\n'
)
assert jz2b.count(ANCORA_REMOVER) == 1, "ancora de /lista no RemoverComprador nao encontrada"
NOVO_REMOVER = (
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
assert jz2b.count(NOVO_REMOVER) == 0
jz3 = jz2b.replace(ANCORA_REMOVER, NOVO_REMOVER, 1)
assert jz3 != jz2b
jz2b = jz3
L("PASSO 3 OK: PARSE_RemoverComprador le via indice")
pr["jsonata"] = jz2b
L("Tamanho PARSE_RemoverComprador: antes=%d depois=%d" % (len_antes2, len(jz2b)))

# ---------------------------------------------------------------------------
# TRAVAS
# ---------------------------------------------------------------------------
nomes_depois = [b.get("name") for b in fluxo["config"]]
assert set(sig_blocos_antes_originais) <= set(nomes_depois), "algum bloco original desapareceu!"
L("TRAVA_OK: todos os blocos originais continuam presentes (total agora: %d)" % len(nomes_depois))

for nome_bloco in ("PARSE_ListarCompradoresConfig", "PARSE_SalvarComprador", "PARSE_RemoverComprador"):
    bloco = next(b for b in fluxo["config"] if b["name"] == nome_bloco)
    ast.parse(bloco["jsonata"].split("#python,resultado!\n", 1)[1])
    L("TRAVA_OK: sintaxe Python de '%s' valida" % nome_bloco)

fjson = json.dumps(fluxo, ensure_ascii=False)
json.loads(fjson)
fu = urllib.parse.quote(fjson, safe="")
fb64 = base64.b64encode(fu.encode()).decode()
rt = json.loads(urllib.parse.unquote(base64.b64decode(fb64).decode()))
assert rt == fluxo
L("TRAVA_OK: round-trip confere. len_b64=%d" % len(fb64))

if not APPLY:
    L("\nDRY-RUN concluido. Nenhuma gravacao feita.")
    open("_iag34_p6_resultado.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(0)

token = login()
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
    open("_iag34_p6_resultado.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(1)
time.sleep(2)
raw2 = api_post(token, "/Maestro", {"Chave": CHAVE}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
f2 = json.loads(json.loads(raw2)["TMaestro"]["Fluxo"])
b2 = {b["name"]: b for b in f2["config"]}
ok1 = "PARSE_Config28" in b2
ok2 = "indice_chaves_28" in b2["PARSE_ListarCompradoresConfig"]["jsonata"]
ok3 = "indice_chaves_28" in b2["PARSE_SalvarComprador"]["jsonata"]
ok4 = "indice_chaves_28" in b2["PARSE_RemoverComprador"]["jsonata"]
L("VERIFICACAO: config28_ok=%s listar_ok=%s salvar_ok=%s remover_ok=%s" % (ok1, ok2, ok3, ok4))
open("_iag34_p6_resultado.txt", "w", encoding="utf-8").write("\n".join(log))
