"""FIX critico: 3 blocos do Maestro 8474 (Portal do Fornecedor) ainda leem
TablesMaestro3 (tabela bloqueada desde o INCIDENTE-000003, 28-29/09) em vez
de TablesMaestro26 (a tabela nova pra onde a migracao apontou 8195/8495).
Encontrado ao investigar a IAG-172 (adaptar leitura de campos extras por-RFQ).

Blocos afetados: PARSE_Carregar, PARSE_Enviar, PARSE_Portal_Proposta.
Troca EXCLUSIVAMENTE "TablesMaestro3" -> "TablesMaestro26" nesses 3 blocos,
sem tocar em mais nada.

Uso: python _fix_8474_tabela3.py [--apply]
"""
import json, base64, urllib.parse, datetime, os, sys, time, urllib.error, re
from _dm_conn import login, api_post, raw_put, HOST_ENV

APPLY = "--apply" in sys.argv
CHAVE = "8474"
BLOCOS_ALVO = ["PARSE_Carregar", "PARSE_Enviar", "PARSE_Portal_Proposta"]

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
bkdir = os.path.join("backups", "FIX-8474-TABELA3-%s" % ts)
os.makedirs(bkdir, exist_ok=True)
with open(os.path.join(bkdir, "maestro-8474-pre.json"), "w", encoding="utf-8") as f:
    json.dump(d, f, ensure_ascii=False, indent=2)
L("BACKUP salvo em %s" % bkdir)

sig_blocos_antes = [b.get("name") for b in fluxo["config"]]
orig = json.loads(fluxo_str_orig)

total_subs = 0
alterados = []
for b in fluxo["config"]:
    if b["name"] not in BLOCOS_ALVO:
        continue
    src = b.get("jsonata") or ""
    n = src.count("TablesMaestro3/") + len(re.findall(r'TablesMaestro3"', src))
    if n == 0:
        continue
    nova = src.replace("TablesMaestro3/", "TablesMaestro26/").replace('TablesMaestro3"', 'TablesMaestro26"')
    b["jsonata"] = nova
    total_subs += n
    alterados.append(b["name"])
    L("Bloco '%s': %d substituicao(oes)" % (b["name"], n))

if total_subs == 0:
    L("Nada a corrigir (ja estava certo ou blocos nao encontrados).")
    open("_fix_8474_tabela3.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(0)

# TRAVAS
assert [b.get("name") for b in fluxo["config"]] == sig_blocos_antes, "blocos mudaram"
by_name_orig = {b["name"]: b for b in orig["config"]}
difs = [b["name"] for b in fluxo["config"] if b != by_name_orig.get(b["name"])]
assert set(difs) == set(alterados), "blocos alterados inesperados: %s (esperado %s)" % (difs, alterados)
L("TRAVA_OK: apenas os blocos esperados mudaram -> %s" % sorted(difs))

for nome in alterados:
    b = next(x for x in fluxo["config"] if x["name"] == nome)
    assert "TablesMaestro3/" not in b["jsonata"] and 'TablesMaestro3"' not in b["jsonata"], "sobrou referencia a TablesMaestro3 em %s" % nome
    import ast
    codigo = b["jsonata"].split("#python,resultado!\n", 1)[1] if "#python,resultado!" in b["jsonata"] else None
    if codigo:
        ast.parse(codigo)
L("TRAVA_OK: nenhuma referencia a TablesMaestro3 restante nos blocos corrigidos, sintaxe valida")

fjson = json.dumps(fluxo, ensure_ascii=False)
json.loads(fjson)
fu = urllib.parse.quote(fjson, safe="")
fb64 = base64.b64encode(fu.encode()).decode()
rt = json.loads(urllib.parse.unquote(base64.b64decode(fb64).decode()))
assert rt == fluxo, "round-trip do base64 divergiu!"
L("TRAVA_OK: round-trip base64(urlencode(json)) confere. len_b64=%d" % len(fb64))

if not APPLY:
    L("\nDRY-RUN concluido. Nenhuma gravacao feita.")
    open("_fix_8474_tabela3.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(0)

dados = json.dumps({"TMaestro": {"Chave": CHAVE, "Fluxo": fb64, "Panel": "FluxoMConstrutor"}}, ensure_ascii=False)
body = "Dados=" + urllib.parse.quote(dados) + "&Menu=FluxoMConstrutor&App=Ticket"

sucesso = False
for tent in range(1, 26):
    try:
        resp = raw_put(token, "/Maestro", body, host=HOST_ENV)
        L("TENTATIVA %d -> 200 (resp=%s)" % (tent, resp[:60]))
        sucesso = True
        break
    except urllib.error.HTTPError as e:
        L("TENTATIVA %d -> HTTP-%d" % (tent, e.code))
        time.sleep(1 + tent * 0.4)

if not sucesso:
    L("FALHOU apos 25 tentativas.")
    open("_fix_8474_tabela3.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(1)

time.sleep(2)
raw2 = api_post(token, "/Maestro", {"Chave": CHAVE}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
f2 = json.loads(json.loads(raw2)["TMaestro"]["Fluxo"])
b2 = {b["name"]: b for b in f2["config"]}
ok = all("TablesMaestro3/" not in b2[n]["jsonata"] and 'TablesMaestro3"' not in b2[n]["jsonata"] for n in alterados)
ok2 = all("TablesMaestro26" in b2[n]["jsonata"] for n in alterados)
L("VERIFICACAO: sem_table3=%s com_table26=%s" % (ok, ok2))
open("_fix_8474_tabela3.txt", "w", encoding="utf-8").write("\n".join(log))
