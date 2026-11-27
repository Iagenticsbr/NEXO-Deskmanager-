"""BUG CRITICO N-itens - Correcao do PARSE_GerarRFQ (8195, botao manual
'Gerar RFQ' na lista de RCs sem RFQ).

Mesma logica aplicada ao PARSE_Aprovar_RC (8162): ao receber chaveRC de UM
item, expandir para todos os itens do mesmo pacote (Campo52), gerar 1 RFQ
por item (se ainda nao existir) e gravar o snapshot (IAG-42/IAG-172) de cada
uma. Retrocompatibilidade: RC sem Campo52 = pacote de 1 item (comportamento
identico ao atual).

Uso: python _bugn_p2_8195_gerarrfq.py [--apply]
"""
import json, base64, urllib.parse, datetime, os, sys, time, urllib.error, ast
from _dm_conn import login, api_post, raw_put, HOST_ENV

APPLY = "--apply" in sys.argv
CHAVE = "8195"
BLOCO = "PARSE_GerarRFQ"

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
bkdir = os.path.join("backups", "BUGN-P2-8195-%s" % ts)
os.makedirs(bkdir, exist_ok=True)
with open(os.path.join(bkdir, "maestro-8195-pre.json"), "w", encoding="utf-8") as f:
    json.dump(d, f, ensure_ascii=False, indent=2)
L("BACKUP salvo em %s" % bkdir)

sig_blocos_antes = [b.get("name") for b in fluxo["config"]]
sig_tree_antes = fluxo.get("tree")
orig = json.loads(fluxo_str_orig)
blocos = {b["name"]: b for b in fluxo["config"]}

NOVO_JSONATA = '''#python,resultado!
def logica(memoria):
 def _api(memoria):
  t = memoria.get("PARSE_Authorization", {}).get("Authorization", "")
  return {"Authorization": t, "Content-Type": "application/json"}
 def _rows(H, tid, q=""):
  import requests
  r = requests.post("https://api.desk.ms/TablesMaestro%d/lista" % tid, headers=H, json={"Pesquisa": q, "Ativo": "1"}, timeout=30)
  try:
   return (r.json() or {}).get("root") or []
  except Exception:
   return []
 def _put(H, tid, row):
  import requests
  return requests.put("https://api.desk.ms/TablesMaestro%d" % tid, headers=H, json={"TTableMaestro": row}, timeout=30)

 import datetime, json
 b = memoria.get("BEGIN_init", {})
 H = _api(memoria)
 out = {"ok": "N", "erro": "", "rfq": "", "ja_existia": "N", "itens_processados": "0", "rfqs_pacote": ""}
 try:
  rc_code = str(b.get("chaveRC", "")).strip()
  if not rc_code:
   out["erro"] = "chaveRC obrigatoria"
   return out
  rcs = [x for x in _rows(H, 1, rc_code) if str(x.get("Campo26")) == rc_code]
  if not rcs:
   out["erro"] = "RC nao encontrada"
   return out
  rc = rcs[0]
  if str(rc.get("Campo33", "")).lower() != "aprovado":
   out["erro"] = "Apenas RCs aprovadas podem gerar RFQ (status atual: %s)" % rc.get("Campo33", "")
   return out

  # BUGN: agrupar por pacote (Campo52). RC sem pacote = pacote de 1 item (ela mesma).
  pacote = str(rc.get("Campo52") or "").strip() or rc_code
  if str(rc.get("Campo52") or "").strip():
   rows_pac = [x for x in _rows(H, 1, pacote) if str(x.get("Campo52") or "").strip() == pacote]
  else:
   rows_pac = [rc]
  if not rows_pac:
   rows_pac = [rc]

  rfq_code_principal = rc_code.replace("RC-", "RFQ-", 1) if rc_code.startswith("RC-") else "RFQ-" + rc_code
  out["rfq"] = rfq_code_principal

  cfgrows = _rows(H, 8)
  cfg8 = cfgrows[0] if cfgrows else {}

  rfqs_geradas = []
  itens_ok = 0
  for item_rc in rows_pac:
   rc_code_i = str(item_rc.get("Campo26") or "")
   rfq_code_i = rc_code_i.replace("RC-", "RFQ-", 1) if rc_code_i.startswith("RC-") else "RFQ-" + rc_code_i
   ja = [x for x in _rows(H, 26, rc_code_i) if str(x.get("Campo26")) == rc_code_i]
   if ja:
    rfqs_geradas.append(rfq_code_i)
    itens_ok += 1
    continue
   d = {("Campo%d" % i): (item_rc.get("Campo%d" % i) if item_rc.get("Campo%d" % i) is not None else "") for i in range(26, 52)}
   rfq = {"Chave": "", "Campo26": rc_code_i, "Campo27": rfq_code_i, "Campo33": "Aprovado", "Campo34": d["Campo32"],
    "Campo51": d["Campo50"] or d["Campo42"], "Campo52": d["Campo51"]}
   for n in range(28, 33):
    rfq["Campo%d" % n] = d["Campo%d" % (n - 1)]
   for n in range(35, 51):
    rfq["Campo%d" % n] = d["Campo%d" % (n - 1)]
   try:
    categoria = str(d.get("Campo37") or "").strip().lower()
    mapa = json.loads(cfg8.get("Campo32") or "[]")
    comprador_resp = ""
    for m in mapa:
     if isinstance(m, dict) and str(m.get("categoria", "")).strip().lower() == categoria:
      comprador_resp = str(m.get("comprador", "")).strip()
      break
    rfq["Campo53"] = comprador_resp
    if rc_code_i == rc_code:
     out["comprador_responsavel"] = comprador_resp
   except Exception:
    rfq["Campo53"] = ""
   r = _put(H, 26, rfq)
   if r.status_code != 200:
    continue
   itens_ok += 1
   rfqs_geradas.append(rfq_code_i)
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
    setup_default = {"modelo_base": "", "cabecalho": [], "colunas": [], "variar_por_fornecedor": False}
    try:
     extras_globais = json.loads(cfg8.get("Campo33") or "[]")
     if isinstance(extras_globais, list) and extras_globais:
      setup_default["colunas"] = [
       {"campo": ("extra_%d" % i), "label": str(x.get("label", "")), "tipo": str(x.get("tipo", "texto")),
        "obrigatorio": bool(x.get("obrigatorio", False))}
       for i, x in enumerate(extras_globais) if isinstance(x, dict)]
    except Exception:
     pass
    snap["setup"] = setup_default
    _put(H, 25, {"Chave": "", "Campo26": rfq_code_i, "Campo27": json.dumps(snap, ensure_ascii=False),
     "Campo28": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")})
   except Exception:
    pass

  out["itens_processados"] = str(itens_ok)
  out["ja_existia"] = "S" if rfq_code_principal in rfqs_geradas and len(rows_pac) == 1 else "N"
  out["ok"] = "S" if itens_ok > 0 else "N"
  if itens_ok == 0:
   out["erro"] = "Falha ao gravar RFQ(s)"
  if len(rows_pac) > 1:
   out["rfqs_pacote"] = ",".join(rfqs_geradas)
   out["snapshot"] = "S" if itens_ok > 0 else "N"
  else:
   out["snapshot"] = "S" if itens_ok > 0 else "N"
 except Exception as e:
  out["erro"] = str(e)[:200]
 return out
resultado = logica(memoria)
'''

b = blocos[BLOCO]
b["jsonata"] = NOVO_JSONATA
ast.parse(NOVO_JSONATA.split("#python,resultado!\n", 1)[1])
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
    open("_bugn_p2_8195.txt", "w", encoding="utf-8").write("\n".join(log))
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
    open("_bugn_p2_8195.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(1)

time.sleep(2)
raw2 = api_post(token, "/Maestro", {"Chave": CHAVE}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
f2 = json.loads(json.loads(raw2)["TMaestro"]["Fluxo"])
b2 = next(x for x in f2["config"] if x["name"] == BLOCO)
com_pacote = "rows_pac" in b2["jsonata"] and "Campo52" in b2["jsonata"]
L("VERIFICACAO: com_logica_pacote=%s" % com_pacote)
open("_bugn_p2_8195.txt", "w", encoding="utf-8").write("\n".join(log))
