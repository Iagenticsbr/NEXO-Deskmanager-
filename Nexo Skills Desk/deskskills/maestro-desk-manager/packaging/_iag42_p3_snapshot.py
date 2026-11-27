"""IAG-42 passo 3: grava o SNAPSHOT da config na abertura da RFQ.
Edita PARSE_GerarRFQ (8195): apos criar a RFQ (_put H,3,rfq com sucesso), grava
em TablesMaestro25 (Nexo_RFQ_ConfigSnapshot) uma linha com o snapshot de cfg8.

cfg8 ja e' lido no bloco (roteirizacao). Idempotente: se o snapshot ja estiver
no codigo (marcador), nao altera. Backup + travas (so o bloco muda) + PUT+retry +
verificacao. Uso: python _iag42_p3_snapshot.py [--apply]
"""
import json, urllib.parse, base64, datetime, os, time, sys, urllib.error
from _dm_conn import login, api_post, raw_put, HOST_ENV

APPLY = "--apply" in sys.argv
CHAVE = "8195"
BLOCO = "PARSE_GerarRFQ"
MARK = "Nexo_RFQ_ConfigSnapshot IAG-42"

ANCORA = '''  r = _put(H, 3, rfq)
  out["ok"] = "S" if r.status_code == 200 else "N"
  if r.status_code != 200:
   out["erro"] = "Falha ao gravar RFQ (%d)" % r.status_code'''

NOVO = '''  r = _put(H, 3, rfq)
  out["ok"] = "S" if r.status_code == 200 else "N"
  if r.status_code != 200:
   out["erro"] = "Falha ao gravar RFQ (%d)" % r.status_code
  # IAG-42: snapshot da config no momento da abertura (Nexo_RFQ_ConfigSnapshot IAG-42)
  if r.status_code == 200:
   try:
    snap = {
     "email_envio": cfg8.get("Campo26", ""), "prazo_resposta": str(cfg8.get("Campo1", "") or ""),
     "min_cotacoes": str(cfg8.get("Campo2", "") or ""), "peso_preco": str(cfg8.get("Campo3", "") or ""),
     "peso_prazo": str(cfg8.get("Campo4", "") or ""), "peso_condicoes": str(cfg8.get("Campo5", "") or ""),
     "fup_intervalo": str(cfg8.get("Campo6", "") or ""), "fup_max": str(cfg8.get("Campo7", "") or ""),
     "peso_historico": str(cfg8.get("Campo8", "") or ""), "prazo_max_entrega": str(cfg8.get("Campo9", "") or ""),
     "peso_qualidade": str(cfg8.get("Campo10", "") or ""), "erp_endpoint": cfg8.get("Campo27", ""),
     "erp_auth": cfg8.get("Campo28", ""), "instrucoes_mapa": cfg8.get("Campo29", ""),
     "prazos_pagamento_aceitos": cfg8.get("Campo30", ""), "regras_aceite": cfg8.get("Campo31", ""),
     "acompanhar_oc_endpoint": cfg8.get("Campo37", ""), "erp_resp_map": cfg8.get("Campo38", "")}
    _put(H, 25, {"Chave": "", "Campo26": rfq_code, "Campo27": json.dumps(snap, ensure_ascii=False),
     "Campo28": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")})
    out["snapshot"] = "S"
   except Exception:
    out["snapshot"] = "N"'''

token = login()
log = []
def L(m): log.append(m); print(m)

raw = api_post(token, "/Maestro", {"Chave": CHAVE}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
d = json.loads(raw)
fluxo_str = d["TMaestro"]["Fluxo"]
fluxo = json.loads(fluxo_str)

ts = datetime.datetime.now().strftime("%Y%m%dT%H%M%S")
bkdir = os.path.join("backups", "IAG-42-P3-8195-%s" % ts); os.makedirs(bkdir, exist_ok=True)
json.dump(d, open(os.path.join(bkdir, "maestro-8195.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
L("BACKUP %s" % os.path.join(bkdir, "maestro-8195.json"))

sig_blocos = [b.get("name") for b in fluxo.get("config", [])]
sig_tree = fluxo.get("tree")
b = next(x for x in fluxo["config"] if x["name"] == BLOCO)
src = b.get("jsonata", "")
if MARK in src:
    L("JA CONTEM o snapshot — nada a fazer."); 
    open("_iag42_p3.txt","w",encoding="utf-8").write("\n".join(log)); raise SystemExit(0)
n = src.count(ANCORA)
assert n == 1, "ancora encontrada %d vez(es) (esperado 1)" % n
b["jsonata"] = src.replace(ANCORA, NOVO)
assert MARK in b["jsonata"], "substituicao nao aplicou"

assert [x.get("name") for x in fluxo["config"]] == sig_blocos, "blocos mudaram"
assert fluxo.get("tree") == sig_tree, "tree mudou"
orig = json.loads(fluxo_str)
difs = [x["name"] for x, y in zip(orig["config"], fluxo["config"]) if x != y]
assert difs == [BLOCO], "blocos alterados inesperados: %s" % difs
L("TRAVAS_OK: so %s mudou" % BLOCO)

fj = json.dumps(fluxo, ensure_ascii=False)
fu = urllib.parse.quote(fj, safe='')
assert '+' not in fu, "urlencode deixou '+' cru"
fb = base64.b64encode(fu.encode()).decode()
assert json.loads(urllib.parse.unquote(base64.b64decode(fb).decode())) == fluxo, "round-trip divergiu"
L("FLUXO_B64 %d ROUNDTRIP_OK" % len(fb))

if not APPLY:
    L("DRY-RUN (sem --apply)."); open("_iag42_p3.txt","w",encoding="utf-8").write("\n".join(log)); raise SystemExit(0)

dados = {"TMaestro": {"Chave": CHAVE, "Fluxo": fb, "Panel": "FluxoMConstrutor"}}
body = "Dados=" + urllib.parse.quote(json.dumps(dados), safe='') + "&Menu=FluxoMConstrutor&App=Ticket"
for tent in range(1, 13):
    try:
        resp = raw_put(token, "/Maestro", body, host=HOST_ENV)
        L("TENTATIVA %d -> 200 (resp=%s)" % (tent, resp[:40])); break
    except urllib.error.HTTPError as e:
        L("TENTATIVA %d -> HTTP-%d" % (tent, e.code)); time.sleep(1 + tent*0.5)
else:
    L("FALHOU 413."); open("_iag42_p3.txt","w",encoding="utf-8").write("\n".join(log)); raise SystemExit(1)

raw2 = api_post(token, "/Maestro", {"Chave": CHAVE}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
b2 = next(x for x in json.loads(json.loads(raw2)["TMaestro"]["Fluxo"])["config"] if x["name"] == BLOCO)
L("VERIFICACAO instrucao_presente=%s" % (MARK in b2.get("jsonata", "")))
open("_iag42_p3.txt","w",encoding="utf-8").write("\n".join(log))
