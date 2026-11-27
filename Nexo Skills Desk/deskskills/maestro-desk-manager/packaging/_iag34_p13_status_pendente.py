"""IAG-34 - Parte 1: Maestro 8238 (abertura de RC) grava o status
intermediario 'Aguardando Aprovador Indicado' quando a etapa esta ligada,
e registra o aprovador indicado na trilha de auditoria (Table 21, ja
existente e funcional, SEM editar schema).

Uso: python _iag34_p13_status_pendente.py [--apply]
"""
import json, base64, urllib.parse, datetime, os, sys, time, urllib.error, http.client, ast
from _dm_conn import login, api_post, raw_put, HOST_ENV

APPLY = "--apply" in sys.argv
CHAVE = "8238"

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
bkdir = os.path.join("backups", "IAG-34-P13-8238-%s" % ts)
os.makedirs(bkdir, exist_ok=True)
with open(os.path.join(bkdir, "maestro-8238-pre.json"), "w", encoding="utf-8") as f:
    json.dump(d, f, ensure_ascii=False, indent=2)
L("BACKUP salvo em %s" % bkdir)

sig_blocos_antes = [b.get("name") for b in fluxo["config"]]
orig = json.loads(fluxo_str_orig)
blocos = {b["name"]: b for b in fluxo["config"]}
pa = blocos["PARSE_App"]
jz = pa["jsonata"]
len_antes = len(jz)

ANCORA_STATUS_OPEN = (
    '            try:\n'
    '                for linha in rows:\n'
    '                    linha["row"]["Campo33"] = cfgv("status_open", "Aberto"); linha["row"]["Campo49"] = obs; table_save(linha["row"])\n'
)
assert jz.count(ANCORA_STATUS_OPEN) == 1, "ancora de status_open nao encontrada (ou nao e unica)"
NOVO_STATUS_OPEN = (
    '            try:\n'
    '                _status_final = cfgv("status_open", "Aberto")\n'
    '                if aprovador_obrigatorio and aprov:\n'
    '                    _status_final = "Aguardando Aprovador Indicado"\n'
    '                    try:\n'
    '                        registrar_auditoria(pac, "AprovadorIndicadoPendente", aprov, "",\n'
    '                            {"solicitante_email": user.get("email", "") if isinstance(user, dict) else "", "rc_pacote": pac})\n'
    '                    except Exception:\n'
    '                        pass\n'
    '                for linha in rows:\n'
    '                    linha["row"]["Campo33"] = _status_final; linha["row"]["Campo49"] = obs; table_save(linha["row"])\n'
)
assert jz.count(NOVO_STATUS_OPEN) == 0
jz2 = jz.replace(ANCORA_STATUS_OPEN, NOVO_STATUS_OPEN, 1)
assert jz2 != jz
jz = jz2
L("PASSO OK: status 'Aguardando Aprovador Indicado' + registro na auditoria quando ha aprovador indicado")

pa["jsonata"] = jz
L("Tamanho PARSE_App: antes=%d depois=%d" % (len_antes, len(jz)))

nomes_depois = [b.get("name") for b in fluxo["config"]]
assert nomes_depois == sig_blocos_antes
L("TRAVA_OK: nenhum bloco adicionado/removido")

by_name_orig = {b["name"]: b for b in orig["config"]}
difs = [b["name"] for b in fluxo["config"] if by_name_orig.get(b["name"]) != b]
assert difs == ["PARSE_App"], "blocos alterados fora do esperado: %s" % difs
L("TRAVA_OK: unico bloco alterado foi PARSE_App")

ast.parse(jz.split("#python,response!\n\n", 1)[1] if "#python,response!\n\n" in jz else jz.split("#python,response!\n", 1)[1])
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
    open("_iag34_p13_status_pendente.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(0)

dados = json.dumps({"TMaestro": {"Chave": CHAVE, "Fluxo": fb64, "Panel": "FluxoMConstrutor"}}, ensure_ascii=False)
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
    open("_iag34_p13_status_pendente.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(1)
time.sleep(2)
raw2 = api_post(token, "/Maestro", {"Chave": CHAVE}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
f2 = json.loads(json.loads(raw2)["TMaestro"]["Fluxo"])
b2 = {b["name"]: b for b in f2["config"]}
ok1 = "Aguardando Aprovador Indicado" in b2["PARSE_App"]["jsonata"]
L("VERIFICACAO: fix_ok=%s" % ok1)
open("_iag34_p13_status_pendente.txt", "w", encoding="utf-8").write("\n".join(log))
