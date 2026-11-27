"""IAG-31 - correcao final: PARSE_App (8238) para de usar
/TablesMaestro5/lista (bloqueado) e passa a usar:
1. /TablesMaestro5 (rota SINGULAR, nao bloqueada, Chave=70 fixa -- unica
   linha de config de alcada que existe) para ler aprovadores/regras.
2. /TablesMaestro28 (Central de Compradores, tabela funcional) para ler/
   gravar o toggle "aprovador_indicado_obrigatorio_ativo" (linha marcadora
   __CONFIG_APROVADOR_OBRIGATORIO__, Campo31).

load_alcada_config() passa a ser hibrida: le a config antiga (regras de
categoria/equipe/aprovadores) via rota singular fixa, e o NOVO toggle
(Campo58, que nunca foi de fato persistido por causa do bloqueio) via a
tabela 28.

Uso:
  python _iag31_p14_fix_load_config.py            -> dry-run
  python _iag31_p14_fix_load_config.py --apply    -> aplica
"""
import json, base64, urllib.parse, datetime, os, sys, time, urllib.error, http.client, ast
from _dm_conn import login, api_post, raw_put, HOST_ENV

APPLY = "--apply" in sys.argv
CHAVE = "8238"
MARCADOR = "__CONFIG_APROVADOR_OBRIGATORIO__"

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
bkdir = os.path.join("backups", "IAG-31-P14-8238-%s" % ts)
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

ANCORA = (
    '    def load_alcada_config():\n'
    '        try:\n'
    '            data = api_request("POST", "https://api.desk.ms/TablesMaestro5/lista", {"Pesquisa": "", "Ativo": "1"})\n'
    '            rows = data.get("root", []) if isinstance(data, dict) else []\n'
    '            return rows[0] if rows else {}\n'
    '        except Exception: return {}\n'
) if False else None
# a assinatura exata pode variar (indentacao do "except"); localizar por partes robustas
assert 'def load_alcada_config():' in jz, "load_alcada_config nao encontrada"
assert '/TablesMaestro5/lista' in jz, "chamada a TablesMaestro5/lista nao encontrada"

import re
m = re.search(r'    def load_alcada_config\(\):\n(.*?)\n    def ', jz, re.S)
assert m, "nao conseguiu isolar o corpo de load_alcada_config"
corpo_antigo = m.group(1)
L("Corpo atual de load_alcada_config:\n%s" % corpo_antigo)

NOVO_CORPO = (
    '        try:\n'
    '            data = api_request("POST", "https://api.desk.ms/TablesMaestro5", {"Chave": 70})\n'
    '            row = data.get("TTableMaestro", {}) if isinstance(data, dict) else {}\n'
    '        except Exception:\n'
    '            row = {}\n'
    '        try:\n'
    '            data2 = api_request("POST", "https://api.desk.ms/TablesMaestro28/lista", {"Pesquisa": "' + MARCADOR + '", "Ativo": "1"})\n'
    '            linhas2 = data2.get("root", []) if isinstance(data2, dict) else []\n'
    '            cfg_toggle = next((x for x in linhas2 if x.get("Campo26") == "' + MARCADOR + '"), {})\n'
    '            row = dict(row)\n'
    '            row["Campo58"] = cfg_toggle.get("Campo31", "N")\n'
    '        except Exception:\n'
    '            pass\n'
    '        return row'
)
ANCORA_COMPLETA = '    def load_alcada_config():\n' + corpo_antigo
NOVA_COMPLETA = '    def load_alcada_config():\n' + NOVO_CORPO

assert jz.count(ANCORA_COMPLETA) == 1
jz2 = jz.replace(ANCORA_COMPLETA, NOVA_COMPLETA, 1)
assert jz2 != jz
jz = jz2
L("PASSO OK: load_alcada_config() agora usa rota singular (Table5) + Table28 (toggle)")

pa["jsonata"] = jz
L("Tamanho do PARSE_App: antes=%d depois=%d" % (len_antes, len(jz)))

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
    open("_iag31_p14_fix_load_config.txt", "w", encoding="utf-8").write("\n".join(log))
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
    open("_iag31_p14_fix_load_config.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(1)
time.sleep(2)
raw2 = api_post(token, "/Maestro", {"Chave": CHAVE}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
f2 = json.loads(json.loads(raw2)["TMaestro"]["Fluxo"])
b2 = {b["name"]: b for b in f2["config"]}
ok1 = "TablesMaestro28/lista" in b2["PARSE_App"]["jsonata"]
L("VERIFICACAO: fix_ok=%s" % ok1)
open("_iag31_p14_fix_load_config.txt", "w", encoding="utf-8").write("\n".join(log))
