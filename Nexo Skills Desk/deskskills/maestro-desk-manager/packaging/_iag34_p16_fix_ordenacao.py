"""IAG-34 - correcao: PARSE_ListarPendenciasAprovadorIndicado precisa
processar a auditoria em ORDEM CRONOLOGICA (Campo29, data_hora) para que
'Delegacao' sempre sobrescreva corretamente o aprovador efetivo.
"""
import json, base64, urllib.parse, datetime, os, sys, time, urllib.error, http.client, ast
from _dm_conn import login, api_post, raw_put, HOST_ENV

APPLY = "--apply" in sys.argv
CHAVE = "008784"

token = login()
raw = api_post(token, "/Maestro", {"Chave": CHAVE}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
d = json.loads(raw)
fluxo = json.loads(d["TMaestro"]["Fluxo"])
ts = datetime.datetime.now().strftime("%Y%m%dT%H%M%S")
bkdir = os.path.join("backups", "IAG-34-P16-008784-%s" % ts)
os.makedirs(bkdir, exist_ok=True)
with open(os.path.join(bkdir, "maestro-008784-pre.json"), "w", encoding="utf-8") as f:
    json.dump(d, f, ensure_ascii=False, indent=2)
print("BACKUP salvo em", bkdir)

blocos = {b["name"]: b for b in fluxo["config"]}
pl = blocos["PARSE_ListarPendenciasAprovadorIndicado"]
jz = pl["jsonata"]

ANCORA = '  r2 = requests.post("https://api.desk.ms/TablesMaestro21/lista", headers=H, json={"Pesquisa": "", "Ativo": "1"}, timeout=30)\n  auditoria = (r2.json() or {}).get("root") or []\n'
assert jz.count(ANCORA) == 1
NOVO = ANCORA + '  auditoria = sorted(auditoria, key=lambda x: str(x.get("Campo29", "")))\n'
assert jz.count(NOVO) == 0
jz2 = jz.replace(ANCORA, NOVO, 1)
assert jz2 != jz
jz = jz2
print("PASSO OK: auditoria ordenada cronologicamente antes de processar")

pl["jsonata"] = jz
ast.parse(jz.split("#python,resultado!\n", 1)[1])
print("TRAVA_OK: sintaxe valida")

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

dados = json.dumps({"TMaestro": {"Chave": CHAVE, "Fluxo": fb64, "Panel": "FluxoMConstrutor"}}, ensure_ascii=False)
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
raw2 = api_post(token, "/Maestro", {"Chave": CHAVE}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
f2 = json.loads(json.loads(raw2)["TMaestro"]["Fluxo"])
b2 = {b["name"]: b for b in f2["config"]}
print("VERIFICACAO: fix_ok=%s" % ("sorted(auditoria" in b2["PARSE_ListarPendenciasAprovadorIndicado"]["jsonata"]))
