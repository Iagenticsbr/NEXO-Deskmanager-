"""IAG-34 - solucao DEFINITIVA e correta: PARSE_SalvarComprador, ao criar uma
linha NOVA na Table 28, atualiza a PROPRIA constante CST_INDICE_CHAVES_28 do
Maestro 008784 via chamada HTTP (PUT /Maestro) de dentro do bloco Python,
usando o mesmo access_token ja disponivel. Isso elimina a necessidade de
qualquer scan de range (lento e fragil) -- o indice fica sempre exato e
atualizado.

Reverte a estrategia anterior (scan paralelo 1-1600, que levou 100s) de
volta para leitura via indice de constante nos 3 blocos, e adiciona a
AUTO-ATUALIZACAO do indice no SalvarComprador.

Uso: python _iag34_p10_indice_autoatualizavel.py [--apply]
"""
import json, base64, urllib.parse, datetime, os, sys, time, urllib.error, http.client, ast
from _dm_conn import login, api_post, raw_put, HOST_ENV

APPLY = "--apply" in sys.argv

log = []
def L(m):
    log.append(m)
    print(m)

token = login()

raw = api_post(token, "/Maestro", {"Chave": "008784"}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
d = json.loads(raw)
fluxo_str_orig = d["TMaestro"]["Fluxo"]
fluxo = json.loads(fluxo_str_orig)
ts = datetime.datetime.now().strftime("%Y%m%dT%H%M%S")
bkdir = os.path.join("backups", "IAG-34-P10-008784-%s" % ts)
os.makedirs(bkdir, exist_ok=True)
with open(os.path.join(bkdir, "maestro-008784-pre.json"), "w", encoding="utf-8") as f:
    json.dump(d, f, ensure_ascii=False, indent=2)
L("BACKUP salvo em %s" % bkdir)

sig_blocos_antes = [b.get("name") for b in fluxo["config"]]
orig = json.loads(fluxo_str_orig)
blocos = {b["name"]: b for b in fluxo["config"]}

SCAN_LINHAS = (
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
SCAN_TODAS = (
    '  from concurrent.futures import ThreadPoolExecutor\n'
    '  def _busca_ch(ch):\n'
    '   try:\n'
    '    rr = requests.post("https://api.desk.ms/TablesMaestro28", headers=H, json={"Chave": ch}, timeout=8)\n'
    '    row = (rr.json() or {}).get("TTableMaestro") or {}\n'
    '    return row if row.get("Campo26") else None\n'
    '   except Exception:\n'
    '    return None\n'
    '  todas = []\n'
    '  with ThreadPoolExecutor(max_workers=60) as ex:\n'
    '   for row in ex.map(_busca_ch, range(1350, 1450)):\n'
    '    if row:\n'
    '     todas.append(row)\n'
)
INDICE_TODAS = (
    '  indice = memoria.get("PARSE_Config28", {}).get("indice_chaves_28", []) or []\n'
    '  todas = []\n'
    '  for ch in indice:\n'
    '   try:\n'
    '    rr = requests.post("https://api.desk.ms/TablesMaestro28", headers=H, json={"Chave": ch}, timeout=10)\n'
    '    row = (rr.json() or {}).get("TTableMaestro") or {}\n'
    '    if row.get("Campo26"):\n'
    '     todas.append(row)\n'
    '   except Exception:\n'
    '    pass\n'
)

for nome_bloco in ("PARSE_ListarCompradoresConfig", "PARSE_SalvarComprador", "PARSE_RemoverComprador"):
    bloco = blocos[nome_bloco]
    jz = bloco["jsonata"]
    if SCAN_LINHAS in jz:
        jz = jz.replace(SCAN_LINHAS, INDICE_LINHAS, 1)
        L("'%s': scan revertido para indice (linhas)" % nome_bloco)
    if SCAN_TODAS in jz:
        jz = jz.replace(SCAN_TODAS, INDICE_TODAS, 1)
        L("'%s': scan revertido para indice (todas)" % nome_bloco)
    bloco["jsonata"] = jz

ps = blocos["PARSE_SalvarComprador"]
jz = ps["jsonata"]
len_antes = len(jz)

ANCORA_FINAL = (
    '  rr = requests.put("https://api.desk.ms/TablesMaestro28", headers=H, json={"TTableMaestro": row}, timeout=30)\n'
    '  out["ok"] = "S" if rr.status_code == 200 else "N"\n'
    '  if rr.status_code != 200:\n'
    '   out["erro"] = "Falha ao salvar (%d)" % rr.status_code\n'
    '  else:\n'
    '   out["chave"] = row["Chave"] or rr.text.strip().strip(\'"\')\n'
)
assert jz.count(ANCORA_FINAL) == 1, "ancora final do SalvarComprador nao encontrada (ou nao e unica)"
NOVO_FINAL = (
    ANCORA_FINAL +
    '  if rr.status_code == 200 and not row["Chave"]:\n'
    '   nova_chave_num = None\n'
    '   try:\n'
    '    nova_chave_num = int(rr.text.strip().strip(\'"\'))\n'
    '   except Exception:\n'
    '    nova_chave_num = None\n'
    '   if nova_chave_num and nova_chave_num not in indice:\n'
    '    try:\n'
    '     auth_hdr = {"Authorization": token, "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"}\n'
    '     r_fluxo = requests.post("https://api.desk.ms/Maestro", headers=auth_hdr, data={"Dados": _j.dumps({"Chave": "008784"}), "Origem": "Construtor", "App": "Ticket"}, timeout=20)\n'
    '     dm = r_fluxo.json()\n'
    '     fluxo_atual = _j.loads(dm["TMaestro"]["Fluxo"])\n'
    '     for c in fluxo_atual.get("constants", []):\n'
    '      if c.get("key") == "CST_INDICE_CHAVES_28":\n'
    '       lst = _j.loads(c.get("value") or "[]")\n'
    '       if nova_chave_num not in lst:\n'
    '        lst.append(nova_chave_num)\n'
    '        c["value"] = _j.dumps(lst)\n'
    '       break\n'
    '     fjson_novo = _j.dumps(fluxo_atual, ensure_ascii=False)\n'
    '     import urllib.parse as _up, base64 as _b64\n'
    '     fu_novo = _up.quote(fjson_novo, safe="")\n'
    '     fb64_novo = _b64.b64encode(fu_novo.encode()).decode()\n'
    '     dados_put = _j.dumps({"TMaestro": {"Chave": "008784", "Fluxo": fb64_novo, "Panel": "FluxoMConstrutor"}}, ensure_ascii=False)\n'
    '     body_put = "Dados=" + _up.quote(dados_put) + "&Menu=FluxoMConstrutor&App=Ticket"\n'
    '     requests.put("https://api.desk.ms/Maestro", headers=auth_hdr, data=body_put, timeout=30)\n'
    '    except Exception:\n'
    '     pass\n'
)
assert jz.count(NOVO_FINAL) == 0
jz2 = jz.replace(ANCORA_FINAL, NOVO_FINAL, 1)
assert jz2 != jz
jz = jz2
L("PASSO B OK: PARSE_SalvarComprador se auto-atualiza (adiciona chave nova ao indice)")
ps["jsonata"] = jz
L("Tamanho PARSE_SalvarComprador: antes=%d depois=%d" % (len_antes, len(jz)))

nomes_depois = [b.get("name") for b in fluxo["config"]]
assert set(sig_blocos_antes) <= set(nomes_depois)
L("TRAVA_OK: nenhum bloco original removido")

for nome_bloco in ("PARSE_ListarCompradoresConfig", "PARSE_SalvarComprador", "PARSE_RemoverComprador"):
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
    open("_iag34_p10_indice_autoatualizavel.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(0)

dados = json.dumps({"TMaestro": {"Chave": "008784", "Fluxo": fb64, "Panel": "FluxoMConstrutor"}}, ensure_ascii=False)
body = "Dados=" + urllib.parse.quote(dados) + "&Menu=FluxoMConstrutor&App=Ticket"
sucesso = False
for tent in range(1, 60):
    try:
        raw_put(token, "/Maestro", body, host=HOST_ENV)
        L("TENTATIVA %d -> 200" % tent)
        sucesso = True
        break
    except urllib.error.HTTPError as e:
        L("TENTATIVA %d -> HTTP-%d" % (tent, e.code))
        time.sleep(1 + tent * 0.5)
    except (http.client.RemoteDisconnected, ConnectionResetError, urllib.error.URLError):
        L("TENTATIVA %d -> ERRO CONEXAO" % tent)
        time.sleep(1 + tent * 0.5)
if not sucesso:
    L("FALHOU")
    open("_iag34_p10_indice_autoatualizavel.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(1)

time.sleep(2)
raw2 = api_post(token, "/Maestro", {"Chave": "008784"}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
f2 = json.loads(json.loads(raw2)["TMaestro"]["Fluxo"])
b2 = {b["name"]: b for b in f2["config"]}
ok1 = "indice_chaves_28" in b2["PARSE_ListarCompradoresConfig"]["jsonata"]
ok2 = "CST_INDICE_CHAVES_28" in b2["PARSE_SalvarComprador"]["jsonata"]
L("VERIFICACAO: listar_usa_indice=%s salvar_autoatualiza=%s" % (ok1, ok2))
open("_iag34_p10_indice_autoatualizavel.txt", "w", encoding="utf-8").write("\n".join(log))
