"""IAG-42 passo 4: faz o 8495 consumir a config do SNAPSHOT por RFQ.
Substitui a def _cfg (identica em 10 blocos) por uma versao que:
 - descobre a chave da RFQ do BEGIN_init (chaveRFQ direto; ou via convite Table6
   quando so ha chaveFornecedorRFQ; ou via OC Table11 quando so ha chaveOC);
 - le o snapshot em TablesMaestro25 (Campo26==rfq) e mapeia p/ formato CampoNN;
 - fallback para a config global (Table 8) se nao achar snapshot.
Retrocompatível: sem RFQ resolvivel -> global (comportamento atual).

Backup + travas + PUT+retry + verificacao. Uso: python _iag42_p4_cfg.py [--apply]
"""
import json, urllib.parse, base64, datetime, os, time, sys, urllib.error
from _dm_conn import login, api_post, raw_put, HOST_ENV

APPLY = "--apply" in sys.argv
CHAVE = "8495"
MARK = "TablesMaestro25"  # marcador de que a nova _cfg foi aplicada

ANCORA = ' def _cfg(H):\n  rows = _rows(H, 8)\n  return rows[0] if rows else {}'

NOVO = ''' def _cfg(H):
  import json as _j
  def _snap_to_cfg(_sn):
   return {"Campo26": _sn.get("email_envio",""), "Campo1": _sn.get("prazo_resposta",""),
    "Campo2": _sn.get("min_cotacoes",""), "Campo3": _sn.get("peso_preco",""),
    "Campo4": _sn.get("peso_prazo",""), "Campo5": _sn.get("peso_condicoes",""),
    "Campo6": _sn.get("fup_intervalo",""), "Campo7": _sn.get("fup_max",""),
    "Campo8": _sn.get("peso_historico",""), "Campo9": _sn.get("prazo_max_entrega",""),
    "Campo10": _sn.get("peso_qualidade",""), "Campo27": _sn.get("erp_endpoint",""),
    "Campo28": _sn.get("erp_auth",""), "Campo29": _sn.get("instrucoes_mapa",""),
    "Campo30": _sn.get("prazos_pagamento_aceitos",""), "Campo31": _sn.get("regras_aceite",""),
    "Campo37": _sn.get("acompanhar_oc_endpoint",""), "Campo38": _sn.get("erp_resp_map","")}
  try:
   _bi = memoria.get("BEGIN_init", {})
   _rk = str(_bi.get("chaveRFQ") or "").strip()
   if not _rk:
    _cf = str(_bi.get("chaveFornecedorRFQ") or "").strip()
    if _cf:
     for _c in _rows(H, 6):
      if str(_c.get("Chave")) == _cf:
       _rk = str(_c.get("Campo26") or "").strip(); break
   if not _rk:
    _oc = str(_bi.get("chaveOC") or "").strip()
    if _oc:
     for _o in _rows(H, 11):
      if str(_o.get("Chave")) == _oc or str(_o.get("Campo26")) == _oc:
       _rk = str(_o.get("Campo27") or _o.get("Campo26") or "").strip(); break
   if _rk:
    for _s in _rows(H, 25):
     if str(_s.get("Campo26")) == _rk:
      return _snap_to_cfg(_j.loads(_s.get("Campo27") or "{}"))
  except Exception:
   pass
  rows = _rows(H, 8)
  return rows[0] if rows else {}'''

token = login()
log = []
def L(m): log.append(m); print(m)

raw = api_post(token, "/Maestro", {"Chave": CHAVE}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
d = json.loads(raw)
fluxo_str = d["TMaestro"]["Fluxo"]
fluxo = json.loads(fluxo_str)

ts = datetime.datetime.now().strftime("%Y%m%dT%H%M%S")
bkdir = os.path.join("backups", "IAG-42-P4-8495-%s" % ts); os.makedirs(bkdir, exist_ok=True)
json.dump(d, open(os.path.join(bkdir, "maestro-8495.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
L("BACKUP %s" % os.path.join(bkdir, "maestro-8495.json"))

sig_blocos = [b.get("name") for b in fluxo.get("config", [])]
sig_tree = fluxo.get("tree")

total = 0
alterados = []
for b in fluxo.get("config", []):
    src = b.get("jsonata")
    if src and ANCORA in src:
        if MARK in src:
            continue
        c = src.count(ANCORA)
        b["jsonata"] = src.replace(ANCORA, NOVO)
        total += c; alterados.append(b["name"])

if total == 0:
    L("NADA A FAZER (ja aplicado ou ancora nao encontrada)."); open("_iag42_p4.txt","w",encoding="utf-8").write("\n".join(log)); raise SystemExit(0)
L("Substituicoes: %d em blocos: %s" % (total, alterados))

assert [x.get("name") for x in fluxo["config"]] == sig_blocos, "blocos mudaram"
assert fluxo.get("tree") == sig_tree, "tree mudou"
orig = json.loads(fluxo_str)
difs = [x["name"] for x, y in zip(orig["config"], fluxo["config"]) if x != y]
assert set(difs) == set(alterados), "blocos alterados inesperados: %s vs %s" % (difs, alterados)
L("TRAVAS_OK: so os 10 blocos de _cfg mudaram")

fj = json.dumps(fluxo, ensure_ascii=False)
fu = urllib.parse.quote(fj, safe='')
assert '+' not in fu, "urlencode deixou '+' cru"
fb = base64.b64encode(fu.encode()).decode()
assert json.loads(urllib.parse.unquote(base64.b64decode(fb).decode())) == fluxo, "round-trip divergiu"
L("FLUXO_B64 %d ROUNDTRIP_OK" % len(fb))

if not APPLY:
    L("DRY-RUN (sem --apply)."); open("_iag42_p4.txt","w",encoding="utf-8").write("\n".join(log)); raise SystemExit(0)

dados = {"TMaestro": {"Chave": CHAVE, "Fluxo": fb, "Panel": "FluxoMConstrutor"}}
body = "Dados=" + urllib.parse.quote(json.dumps(dados), safe='') + "&Menu=FluxoMConstrutor&App=Ticket"
for tent in range(1, 16):
    try:
        resp = raw_put(token, "/Maestro", body, host=HOST_ENV)
        L("TENTATIVA %d -> 200 (resp=%s)" % (tent, resp[:40])); break
    except urllib.error.HTTPError as e:
        L("TENTATIVA %d -> HTTP-%d" % (tent, e.code)); time.sleep(1 + tent*0.5)
else:
    L("FALHOU 413."); open("_iag42_p4.txt","w",encoding="utf-8").write("\n".join(log)); raise SystemExit(1)

raw2 = api_post(token, "/Maestro", {"Chave": CHAVE}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
f2 = json.loads(json.loads(raw2)["TMaestro"]["Fluxo"])
cnt = sum(1 for b in f2["config"] if MARK in (b.get("jsonata") or ""))
L("VERIFICACAO: blocos com nova _cfg = %d (esperado %d)" % (cnt, len(alterados)))
open("_iag42_p4.txt","w",encoding="utf-8").write("\n".join(log))
