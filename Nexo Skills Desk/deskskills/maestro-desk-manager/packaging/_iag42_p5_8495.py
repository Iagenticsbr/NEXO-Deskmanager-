"""IAG-42/IAG-180 fase 2 no 8495 (negociacao):
 A) request de HTTP_Email_Negociacao ganha "reply-to": [{"email": {{...replyTo}}}]
 B) PARSE_EnviarNegociacao expoe replyTo (TokenEmail do 8495) no out
 C) assunto ganha marcador [rfq]
Backup + travas + PUT+retry(muitos, 238k) + verificacao. Uso: [--apply]
"""
import json, urllib.parse, base64, datetime, os, time, sys, urllib.error
from _dm_conn import login, api_post, raw_put, HOST_ENV

APPLY = "--apply" in sys.argv
CHAVE = "8495"
TOKEN_EMAIL = "iagentics.8495.EHY65WzBa5iMJRY@desk.ms"

ANC_ASSUNTO = '"assunto": assunto_in'
NEW_ASSUNTO = '"assunto": ("[" + rfq + "] " + assunto_in if rfq else assunto_in)'
ANC_TAIL = 'smtpFrom": s["from"], "smtpPorta": s["porta"]})'
NEW_TAIL = 'smtpFrom": s["from"], "smtpPorta": s["porta"], "replyTo": "%s"})' % TOKEN_EMAIL

token = login()
log = []
def L(m): log.append(m); print(m)

raw = api_post(token, "/Maestro", {"Chave": CHAVE}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
d = json.loads(raw)
fluxo_str = d["TMaestro"]["Fluxo"]
fluxo = json.loads(fluxo_str)

ts = datetime.datetime.now().strftime("%Y%m%dT%H%M%S")
bkdir = os.path.join("backups", "IAG-42-P5-8495-%s" % ts); os.makedirs(bkdir, exist_ok=True)
json.dump(d, open(os.path.join(bkdir, "maestro-8495.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
L("BACKUP %s" % os.path.join(bkdir, "maestro-8495.json"))

sig_blocos = [b.get("name") for b in fluxo.get("config", [])]
sig_tree = fluxo.get("tree")

pb = next(x for x in fluxo["config"] if x["name"] == "PARSE_EnviarNegociacao")
src = pb["jsonata"]
if '"replyTo": "%s"' % TOKEN_EMAIL in src:
    L("JA CONTEM replyTo — nada a fazer."); open("_iag42_p5_8495.txt","w",encoding="utf-8").write("\n".join(log)); raise SystemExit(0)
assert src.count(ANC_ASSUNTO) == 1, "assunto ancora: %d" % src.count(ANC_ASSUNTO)
assert src.count(ANC_TAIL) == 1, "tail ancora: %d" % src.count(ANC_TAIL)
pb["jsonata"] = src.replace(ANC_ASSUNTO, NEW_ASSUNTO).replace(ANC_TAIL, NEW_TAIL)

hb = next(x for x in fluxo["config"] if x["name"] == "HTTP_Email_Negociacao")
rq = hb["request"]
was_str = isinstance(rq, str)
rqd = json.loads(rq) if was_str else rq
rqd["reply-to"] = [{"email": "{{PARSE_EnviarNegociacao.replyTo}}"}]
hb["request"] = json.dumps(rqd, ensure_ascii=False) if was_str else rqd
L("reply-to no request (era_str=%s)" % was_str)

assert [x.get("name") for x in fluxo["config"]] == sig_blocos, "blocos mudaram"
assert fluxo.get("tree") == sig_tree, "tree mudou"
orig = json.loads(fluxo_str)
difs = [x["name"] for x, y in zip(orig["config"], fluxo["config"]) if x != y]
assert set(difs) == {"PARSE_EnviarNegociacao", "HTTP_Email_Negociacao"}, "inesperado: %s" % difs
L("TRAVAS_OK: mudaram %s" % difs)

fj = json.dumps(fluxo, ensure_ascii=False)
fu = urllib.parse.quote(fj, safe='')
assert '+' not in fu
fb = base64.b64encode(fu.encode()).decode()
assert json.loads(urllib.parse.unquote(base64.b64decode(fb).decode())) == fluxo, "round-trip divergiu"
L("FLUXO_B64 %d ROUNDTRIP_OK" % len(fb))

if not APPLY:
    L("DRY-RUN."); open("_iag42_p5_8495.txt","w",encoding="utf-8").write("\n".join(log)); raise SystemExit(0)

dados = {"TMaestro": {"Chave": CHAVE, "Fluxo": fb, "Panel": "FluxoMConstrutor"}}
body = "Dados=" + urllib.parse.quote(json.dumps(dados), safe='') + "&Menu=FluxoMConstrutor&App=Ticket"
for tent in range(1, 26):
    try:
        resp = raw_put(token, "/Maestro", body, host=HOST_ENV)
        L("TENTATIVA %d -> 200 (resp=%s)" % (tent, resp[:40])); break
    except urllib.error.HTTPError as e:
        L("TENTATIVA %d -> HTTP-%d" % (tent, e.code)); time.sleep(1 + tent*0.4)
else:
    L("FALHOU 413 apos 25 tentativas."); open("_iag42_p5_8495.txt","w",encoding="utf-8").write("\n".join(log)); raise SystemExit(1)

raw2 = api_post(token, "/Maestro", {"Chave": CHAVE}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
f2 = json.loads(json.loads(raw2)["TMaestro"]["Fluxo"])
p2 = next(x for x in f2["config"] if x["name"] == "PARSE_EnviarNegociacao")["jsonata"]
h2 = f2["config"][[x["name"] for x in f2["config"]].index("HTTP_Email_Negociacao")]["request"]
h2s = h2 if isinstance(h2, str) else json.dumps(h2, ensure_ascii=False)
L("VERIFICACAO replyTo_out=%s reply-to_req=%s marcador_assunto=%s" % (
    ('"replyTo": "%s"' % TOKEN_EMAIL) in p2, "reply-to" in h2s, NEW_ASSUNTO in p2))
open("_iag42_p5_8495.txt","w",encoding="utf-8").write("\n".join(log))
