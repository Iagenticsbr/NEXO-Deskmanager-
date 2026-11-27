"""IAG-42 passo 4b: 8451 (convite) le a config do SNAPSHOT por RFQ.
Em PARSE_Provisionar_Fornecedor, substitui a leitura da config global (Table 8)
por: tentar o snapshot da RFQ (Table 25, por chave_rfq) mapeado p/ CampoNN;
fallback para o global. chave_rfq ja esta no escopo.

Backup + travas + PUT+retry + verificacao. Uso: python _iag42_p4b_8451.py [--apply]
"""
import json, urllib.parse, base64, datetime, os, time, sys, urllib.error
from _dm_conn import login, api_post, raw_put, HOST_ENV

APPLY = "--apply" in sys.argv
CHAVE = "8451"
BLOCO = "PARSE_Provisionar_Fornecedor"
MARK = "TablesMaestro25"

ANCORA = '''    rc8 = requests.post("https://api.desk.ms/TablesMaestro8/lista", headers=headers_json, json={"Pesquisa": "", "Ativo": "1"})
    cfg_rfq = (rc8.json().get("root") or [{}])[0]'''

NOVO = '''    cfg_rfq = {}
    try:
        if chave_rfq:
            _sr = requests.post("https://api.desk.ms/TablesMaestro25/lista", headers=headers_json, json={"Pesquisa": "", "Ativo": "1"})
            for _s in (_sr.json().get("root") or []):
                if str(_s.get("Campo26")) == str(chave_rfq):
                    _sn = json.loads(_s.get("Campo27") or "{}")
                    cfg_rfq = {"Campo26": _sn.get("email_envio",""), "Campo1": _sn.get("prazo_resposta",""),
                        "Campo9": _sn.get("prazo_max_entrega",""), "Campo30": _sn.get("prazos_pagamento_aceitos",""),
                        "Campo31": _sn.get("regras_aceite","")}
                    break
    except Exception:
        cfg_rfq = {}
    if not cfg_rfq:
        rc8 = requests.post("https://api.desk.ms/TablesMaestro8/lista", headers=headers_json, json={"Pesquisa": "", "Ativo": "1"})
        cfg_rfq = (rc8.json().get("root") or [{}])[0]'''

token = login()
log = []
def L(m): log.append(m); print(m)

raw = api_post(token, "/Maestro", {"Chave": CHAVE}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
d = json.loads(raw)
fluxo_str = d["TMaestro"]["Fluxo"]
fluxo = json.loads(fluxo_str)

ts = datetime.datetime.now().strftime("%Y%m%dT%H%M%S")
bkdir = os.path.join("backups", "IAG-42-P4b-8451-%s" % ts); os.makedirs(bkdir, exist_ok=True)
json.dump(d, open(os.path.join(bkdir, "maestro-8451.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
L("BACKUP %s" % os.path.join(bkdir, "maestro-8451.json"))

sig_blocos = [b.get("name") for b in fluxo.get("config", [])]
sig_tree = fluxo.get("tree")
b = next(x for x in fluxo["config"] if x["name"] == BLOCO)
src = b.get("jsonata", "")
if MARK in src:
    L("JA CONTEM snapshot — nada a fazer."); open("_iag42_p4b.txt","w",encoding="utf-8").write("\n".join(log)); raise SystemExit(0)
n = src.count(ANCORA)
assert n == 1, "ancora encontrada %d vez(es)" % n
b["jsonata"] = src.replace(ANCORA, NOVO)
assert MARK in b["jsonata"], "substituicao nao aplicou"

assert [x.get("name") for x in fluxo["config"]] == sig_blocos, "blocos mudaram"
assert fluxo.get("tree") == sig_tree, "tree mudou"
orig = json.loads(fluxo_str)
difs = [x["name"] for x, y in zip(orig["config"], fluxo["config"]) if x != y]
assert difs == [BLOCO], "blocos inesperados: %s" % difs
L("TRAVAS_OK: so %s mudou" % BLOCO)

fj = json.dumps(fluxo, ensure_ascii=False)
fu = urllib.parse.quote(fj, safe='')
assert '+' not in fu
fb = base64.b64encode(fu.encode()).decode()
assert json.loads(urllib.parse.unquote(base64.b64decode(fb).decode())) == fluxo, "round-trip divergiu"
L("FLUXO_B64 %d ROUNDTRIP_OK" % len(fb))

if not APPLY:
    L("DRY-RUN."); open("_iag42_p4b.txt","w",encoding="utf-8").write("\n".join(log)); raise SystemExit(0)

dados = {"TMaestro": {"Chave": CHAVE, "Fluxo": fb, "Panel": "FluxoMConstrutor"}}
body = "Dados=" + urllib.parse.quote(json.dumps(dados), safe='') + "&Menu=FluxoMConstrutor&App=Ticket"
for tent in range(1, 13):
    try:
        resp = raw_put(token, "/Maestro", body, host=HOST_ENV)
        L("TENTATIVA %d -> 200 (resp=%s)" % (tent, resp[:40])); break
    except urllib.error.HTTPError as e:
        L("TENTATIVA %d -> HTTP-%d" % (tent, e.code)); time.sleep(1 + tent*0.5)
else:
    L("FALHOU 413."); open("_iag42_p4b.txt","w",encoding="utf-8").write("\n".join(log)); raise SystemExit(1)

raw2 = api_post(token, "/Maestro", {"Chave": CHAVE}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
b2 = next(x for x in json.loads(json.loads(raw2)["TMaestro"]["Fluxo"])["config"] if x["name"] == BLOCO)
L("VERIFICACAO snapshot_presente=%s" % (MARK in b2.get("jsonata", "")))
open("_iag42_p4b.txt","w",encoding="utf-8").write("\n".join(log))
