"""IAG-42/IAG-180 fase 2 no 8451 (convite):
 A) request de HTTP_Enviar_Convite_RFQ ganha "reply-to": [{"email": {{...replyTo}}}]
 B) PARSE_Provisionar_Fornecedor expoe replyTo (TokenEmail do 8451) no response
 C) assunto ganha marcador [chave_rfq] para vinculo por assunto
Backup + travas + PUT+retry + verificacao. Uso: python _iag42_p5_8451.py [--apply]
"""
import json, urllib.parse, base64, datetime, os, time, sys, urllib.error
from _dm_conn import login, api_post, raw_put, HOST_ENV

APPLY = "--apply" in sys.argv
CHAVE = "8451"
TOKEN_EMAIL = "iagentics.8451.wIWfqZPaOg0msZv@desk.ms"
MARK = "replyTo"

# C) assunto: envolver chave_rfq em colchetes
ANC_ASSUNTO = 'assunto_email = "Solicitacao de Cotacao " + str(chave_rfq) + " - " + str(item) + " | Central de Compras"'
NEW_ASSUNTO = 'assunto_email = "Solicitacao de Cotacao [" + str(chave_rfq) + "] - " + str(item) + " | Central de Compras"'

# B) response do PARSE: adicionar replyTo antes de "erro": erro
ANC_RESP = '"smtpPorta": smtp_porta,\n    "erro": erro\n}'
NEW_RESP = '"smtpPorta": smtp_porta,\n    "replyTo": "%s",\n    "erro": erro\n}' % TOKEN_EMAIL

token = login()
log = []
def L(m): log.append(m); print(m)

raw = api_post(token, "/Maestro", {"Chave": CHAVE}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
d = json.loads(raw)
fluxo_str = d["TMaestro"]["Fluxo"]
fluxo = json.loads(fluxo_str)

ts = datetime.datetime.now().strftime("%Y%m%dT%H%M%S")
bkdir = os.path.join("backups", "IAG-42-P5-8451-%s" % ts); os.makedirs(bkdir, exist_ok=True)
json.dump(d, open(os.path.join(bkdir, "maestro-8451.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
L("BACKUP %s" % os.path.join(bkdir, "maestro-8451.json"))

sig_blocos = [b.get("name") for b in fluxo.get("config", [])]
sig_tree = fluxo.get("tree")

# editar PARSE (assunto + response)
pb = next(x for x in fluxo["config"] if x["name"] == "PARSE_Provisionar_Fornecedor")
src = pb["jsonata"]
if MARK in src:
    L("JA CONTEM replyTo — nada a fazer."); open("_iag42_p5_8451.txt","w",encoding="utf-8").write("\n".join(log)); raise SystemExit(0)
assert src.count(ANC_ASSUNTO) == 1, "ancora assunto: %d" % src.count(ANC_ASSUNTO)
assert src.count(ANC_RESP) == 1, "ancora resp: %d" % src.count(ANC_RESP)
src = src.replace(ANC_ASSUNTO, NEW_ASSUNTO).replace(ANC_RESP, NEW_RESP)
pb["jsonata"] = src

# editar request do bloco SMTP (dict): adicionar reply-to
hb = next(x for x in fluxo["config"] if x["name"] == "HTTP_Enviar_Convite_RFQ")
rq = hb["request"]
if isinstance(rq, str):
    rqd = json.loads(rq); was_str = True
else:
    rqd = rq; was_str = False
rqd["reply-to"] = [{"email": "{{PARSE_Provisionar_Fornecedor.replyTo}}"}]
hb["request"] = json.dumps(rqd, ensure_ascii=False) if was_str else rqd
L("reply-to adicionado ao request (era_str=%s)" % was_str)

# travas
assert [x.get("name") for x in fluxo["config"]] == sig_blocos, "blocos mudaram"
assert fluxo.get("tree") == sig_tree, "tree mudou"
orig = json.loads(fluxo_str)
difs = [x["name"] for x, y in zip(orig["config"], fluxo["config"]) if x != y]
assert set(difs) == {"PARSE_Provisionar_Fornecedor", "HTTP_Enviar_Convite_RFQ"}, "inesperado: %s" % difs
L("TRAVAS_OK: mudaram %s" % difs)

fj = json.dumps(fluxo, ensure_ascii=False)
fu = urllib.parse.quote(fj, safe='')
assert '+' not in fu
fb = base64.b64encode(fu.encode()).decode()
assert json.loads(urllib.parse.unquote(base64.b64decode(fb).decode())) == fluxo, "round-trip divergiu"
L("FLUXO_B64 %d ROUNDTRIP_OK" % len(fb))

if not APPLY:
    L("DRY-RUN."); open("_iag42_p5_8451.txt","w",encoding="utf-8").write("\n".join(log)); raise SystemExit(0)

dados = {"TMaestro": {"Chave": CHAVE, "Fluxo": fb, "Panel": "FluxoMConstrutor"}}
body = "Dados=" + urllib.parse.quote(json.dumps(dados), safe='') + "&Menu=FluxoMConstrutor&App=Ticket"
for tent in range(1, 13):
    try:
        resp = raw_put(token, "/Maestro", body, host=HOST_ENV)
        L("TENTATIVA %d -> 200 (resp=%s)" % (tent, resp[:40])); break
    except urllib.error.HTTPError as e:
        L("TENTATIVA %d -> HTTP-%d" % (tent, e.code)); time.sleep(1 + tent*0.5)
else:
    L("FALHOU 413."); open("_iag42_p5_8451.txt","w",encoding="utf-8").write("\n".join(log)); raise SystemExit(1)

raw2 = api_post(token, "/Maestro", {"Chave": CHAVE}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
f2 = json.loads(json.loads(raw2)["TMaestro"]["Fluxo"])
p2 = next(x for x in f2["config"] if x["name"] == "PARSE_Provisionar_Fornecedor")["jsonata"]
h2 = f2["config"][[x["name"] for x in f2["config"]].index("HTTP_Enviar_Convite_RFQ")]["request"]
h2s = h2 if isinstance(h2, str) else json.dumps(h2, ensure_ascii=False)
L("VERIFICACAO replyTo_no_parse=%s reply-to_no_request=%s marcador_assunto=%s" % (
    MARK in p2, "reply-to" in h2s, '[" + str(chave_rfq) + "]' in p2))
open("_iag42_p5_8451.txt","w",encoding="utf-8").write("\n".join(log))
