"""BUG CRITICO N-itens - Correcao do PARSE_EmpacotarOC (8495): ao empacotar
a OC de um item da RFQ, gera 1 OC para CADA item do mesmo pacote (todos ja
estao "Cotacao Aprovada" apos a correcao do AprovarCotacao), reaproveitando
a MESMA proposta vencedora (que e por convite/pacote, nao por item) como
fonte de fornecedor/preco/condicoes para todas as OCs do pacote.

Mantém granularidade por item nas OCs (nao consolida numa OC so) -- decisao
mais segura, evita invadir o desenho ainda nao feito de IAG-175/178 (selecao
por linha, divisao entre fornecedores).

Uso: python _bugn_p7_8495_empacotaroc.py [--apply]
"""
import json, base64, urllib.parse, datetime, os, sys, time, urllib.error, ast
from _dm_conn import login, api_post, raw_put, HOST_ENV

APPLY = "--apply" in sys.argv
CHAVE = "8495"
BLOCO = "PARSE_EmpacotarOC"
MARK = "BUGN: OC por item do pacote"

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
bkdir = os.path.join("backups", "BUGN-P7-8495-%s" % ts)
os.makedirs(bkdir, exist_ok=True)
with open(os.path.join(bkdir, "maestro-8495-pre.json"), "w", encoding="utf-8") as f:
    json.dump(d, f, ensure_ascii=False, indent=2)
L("BACKUP salvo em %s" % bkdir)

sig_blocos_antes = [b.get("name") for b in fluxo["config"]]
sig_tree_antes = fluxo.get("tree")
orig = json.loads(fluxo_str_orig)
blocos = {b["name"]: b for b in fluxo["config"]}

b = blocos[BLOCO]
src = b["jsonata"]
if MARK in src:
    L("JA CONTEM a correcao -- nada a fazer.")
    open("_bugn_p7_8495.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(0)

ANCORA = '''  rfqs = [x for x in _rows(H, 26, rfq) if str(x.get("Campo27")) == rfq]
  if not rfqs:
   out["erro"] = "RFQ nao encontrada"
   return out
  q = rfqs[0]
  if str(q.get("Campo33", "")).lower() != "cotacao aprovada":
   out["erro"] = "A cotacao precisa estar aprovada antes de empacotar a OC"
   return out
  vencs = [x for x in _rows(H, 7, rfq) if str(x.get("Campo26")) == rfq and str(x.get("Campo33")) == "Vencedora"]
  if not vencs:
   out["erro"] = "Nenhuma proposta vencedora marcada"
   return out
  v = vencs[0]
  oc_code = rfq.replace("RFQ-", "OC-", 1) if rfq.startswith("RFQ-") else "OC-" + rfq
  ja = [x for x in _rows(H, 11, oc_code) if str(x.get("Campo26")) == oc_code]
  if ja:
   out.update({"ok": "S", "oc": oc_code, "chaveOC": str(ja[0].get("Chave")), "status": ja[0].get("Campo35", "")})
   return out
  conv = [x for x in _rows(H, 6, rfq) if str(x.get("Chave")) == str(v.get("Campo27"))]
  email_forn = conv[0].get("Campo32", "") if conv else ""
  anexos = []
  try:
   ra = requests.post("https://files.desk.ms/v1/lista", headers=H, json={"codtable": str(v.get("Chave")), "tables": "TablesMaestro7"}, timeout=30)
   anexos = [{"nome": a.get("name"), "url": a.get("urltmp", "")} for a in ((ra.json() or {}).get("root") or [])]
  except Exception:
   pass
  try:
   valor = float(str(v.get("Campo34") or "").replace(",", ".") or 0) or (float(v.get("Campo1") or 0) / 100.0)
  except Exception:
   valor = 0
  agora = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
  payload = {"oc": oc_code, "rfq": rfq, "rc": q.get("Campo26", ""), "item": q.get("Campo28", ""),
   "quantidade": q.get("Campo29", ""), "fornecedor": {"nome": v.get("Campo28", ""), "email": email_forn},
   "valor_total": ("%.2f" % valor), "condicao_pagamento": v.get("Campo30", ""),
   "prazo_entrega_dias": v.get("Campo29", ""), "aprovador": aprovador or q.get("Campo51", ""),
   "solicitante": q.get("Campo34", ""), "centro_custo": q.get("Campo32", ""),
   "gerada_em": agora, "anexos": anexos, "origem": "comprAI/DeskManager"}
  rput = _put(H, 11, {"Chave": "", "Campo26": oc_code, "Campo27": rfq, "Campo28": q.get("Campo26", ""),
   "Campo29": q.get("Campo28", ""), "Campo30": q.get("Campo29", ""), "Campo31": v.get("Campo28", ""),
   "Campo32": email_forn, "Campo41": ("%.2f" % valor), "Campo33": v.get("Campo30", ""),
   "Campo34": v.get("Campo29", ""), "Campo35": "OC Gerada", "Campo36": aprovador or q.get("Campo51", ""),
   "Campo37": agora, "Campo38": "", "Campo39": json.dumps(payload, ensure_ascii=False), "Campo40": ""})
  out.update({"ok": "S", "oc": oc_code, "chaveOC": rput.text.strip().strip('"'), "status": "OC Gerada"})'''

NOVO = '''  import re as _re
  _m_pac = _re.match(r"^(RFQ-.+)-(\\d{2})$", rfq)
  _pacote_rfq = _m_pac.group(1) if _m_pac else rfq
  rfqs = [x for x in _rows(H, 26, _pacote_rfq) if str(x.get("Campo27")) == rfq or str(x.get("Campo27", "")).startswith(_pacote_rfq + "-")]
  if not rfqs:
   out["erro"] = "RFQ nao encontrada"
   return out
  for _q in rfqs:
   if str(_q.get("Campo33", "")).lower() != "cotacao aprovada":
    out["erro"] = "A cotacao precisa estar aprovada antes de empacotar a OC"
    return out
  vencs = [x for x in _rows(H, 7, rfq) if str(x.get("Campo26")) == rfq and str(x.get("Campo33")) == "Vencedora"]
  if not vencs:
   out["erro"] = "Nenhuma proposta vencedora marcada"
   return out
  v = vencs[0]
  conv = [x for x in _rows(H, 6, rfq) if str(x.get("Chave")) == str(v.get("Campo27"))]
  email_forn = conv[0].get("Campo32", "") if conv else ""
  anexos = []
  try:
   ra = requests.post("https://files.desk.ms/v1/lista", headers=H, json={"codtable": str(v.get("Chave")), "tables": "TablesMaestro7"}, timeout=30)
   anexos = [{"nome": a.get("name"), "url": a.get("urltmp", "")} for a in ((ra.json() or {}).get("root") or [])]
  except Exception:
   pass
  try:
   valor = float(str(v.get("Campo34") or "").replace(",", ".") or 0) or (float(v.get("Campo1") or 0) / 100.0)
  except Exception:
   valor = 0
  agora = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
  # BUGN: OC por item do pacote -- 1 OC para cada linha de RFQ do pacote,
  # reaproveitando a mesma proposta vencedora (fornecedor/preco/condicoes).
  ocs_geradas = []
  oc_code_principal = rfq.replace("RFQ-", "OC-", 1) if rfq.startswith("RFQ-") else "OC-" + rfq
  chave_oc_principal = ""
  status_principal = ""
  for _q in rfqs:
   rfq_i = str(_q.get("Campo27", ""))
   oc_code_i = rfq_i.replace("RFQ-", "OC-", 1) if rfq_i.startswith("RFQ-") else "OC-" + rfq_i
   ja_i = [x for x in _rows(H, 11, oc_code_i) if str(x.get("Campo26")) == oc_code_i]
   if ja_i:
    ocs_geradas.append(oc_code_i)
    if oc_code_i == oc_code_principal:
     chave_oc_principal = str(ja_i[0].get("Chave"))
     status_principal = ja_i[0].get("Campo35", "")
    continue
   payload = {"oc": oc_code_i, "rfq": rfq_i, "rc": _q.get("Campo26", ""), "item": _q.get("Campo28", ""),
    "quantidade": _q.get("Campo29", ""), "fornecedor": {"nome": v.get("Campo28", ""), "email": email_forn},
    "valor_total": ("%.2f" % valor), "condicao_pagamento": v.get("Campo30", ""),
    "prazo_entrega_dias": v.get("Campo29", ""), "aprovador": aprovador or _q.get("Campo51", ""),
    "solicitante": _q.get("Campo34", ""), "centro_custo": _q.get("Campo32", ""),
    "gerada_em": agora, "anexos": anexos, "origem": "comprAI/DeskManager"}
   rput_i = _put(H, 11, {"Chave": "", "Campo26": oc_code_i, "Campo27": rfq_i, "Campo28": _q.get("Campo26", ""),
    "Campo29": _q.get("Campo28", ""), "Campo30": _q.get("Campo29", ""), "Campo31": v.get("Campo28", ""),
    "Campo32": email_forn, "Campo41": ("%.2f" % valor), "Campo33": v.get("Campo30", ""),
    "Campo34": v.get("Campo29", ""), "Campo35": "OC Gerada", "Campo36": aprovador or _q.get("Campo51", ""),
    "Campo37": agora, "Campo38": "", "Campo39": json.dumps(payload, ensure_ascii=False), "Campo40": ""})
   ocs_geradas.append(oc_code_i)
   if oc_code_i == oc_code_principal:
    chave_oc_principal = rput_i.text.strip().strip('"')
    status_principal = "OC Gerada"
  out.update({"ok": "S", "oc": oc_code_principal, "chaveOC": chave_oc_principal, "status": status_principal or "OC Gerada"})
  if len(rfqs) > 1:
   out["ocs_pacote"] = ",".join(ocs_geradas)'''

n = src.count(ANCORA)
assert n == 1, "ancora encontrada %d vez(es) (esperado 1)" % n
src = src.replace(ANCORA, NOVO)
b["jsonata"] = src

corpo = src.split("#python,resultado!\n", 1)[1]
ast.parse(corpo)
L("TRAVA_OK: sintaxe Python valida")

assert [x.get("name") for x in fluxo["config"]] == sig_blocos_antes, "blocos mudaram"
assert fluxo.get("tree") == sig_tree_antes, "tree mudou"
difs = [x["name"] for x, y in zip(orig["config"], fluxo["config"]) if x != y]
assert difs == [BLOCO], "blocos alterados inesperados: %s" % difs
L("TRAVA_OK: apenas %s mudou" % BLOCO)

fj = json.dumps(fluxo, ensure_ascii=False)
fu = urllib.parse.quote(fj, safe="")
fb = base64.b64encode(fu.encode()).decode()
rt = json.loads(urllib.parse.unquote(base64.b64decode(fb).decode()))
assert rt == fluxo, "round-trip divergiu"
L("FLUXO_B64 %d ROUNDTRIP_OK" % len(fb))

if not APPLY:
    L("\nDRY-RUN concluido. Nenhuma gravacao feita.")
    open("_bugn_p7_8495.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(0)

dados = json.dumps({"TMaestro": {"Chave": CHAVE, "Fluxo": fb, "Panel": "FluxoMConstrutor"}}, ensure_ascii=False)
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
    open("_bugn_p7_8495.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(1)

time.sleep(2)
raw2 = api_post(token, "/Maestro", {"Chave": CHAVE}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
f2 = json.loads(json.loads(raw2)["TMaestro"]["Fluxo"])
b2 = next(x for x in f2["config"] if x["name"] == BLOCO)
L("VERIFICACAO: marcador_presente=%s" % (MARK in b2["jsonata"]))
open("_bugn_p7_8495.txt", "w", encoding="utf-8").write("\n".join(log))
