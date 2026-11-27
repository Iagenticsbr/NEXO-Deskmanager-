"""BUG CRITICO N-itens - LACUNA encontrada: PARSE_Aprovar_RC (8162) nao
grava snapshot (IAG-42/IAG-172) quando cria a RFQ, diferente do
PARSE_GerarRFQ (8195) que ja grava. Corrige adicionando a mesma logica de
snapshot (com setup default IAG-172) apos cada RFQ criada com sucesso.

Uso: python _bugn_p4_8162_snapshot.py [--apply]
"""
import json, base64, urllib.parse, datetime, os, sys, time, urllib.error, ast
from _dm_conn import login, api_post, raw_put, HOST_ENV

APPLY = "--apply" in sys.argv
CHAVE = "8162"
BLOCO = "PARSE_Aprovar_RC"
MARK = "IAG-42/IAG-172: snapshot por item do pacote"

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
bkdir = os.path.join("backups", "BUGN-P4-8162-%s" % ts)
os.makedirs(bkdir, exist_ok=True)
with open(os.path.join(bkdir, "maestro-8162-pre.json"), "w", encoding="utf-8") as f:
    json.dump(d, f, ensure_ascii=False, indent=2)
L("BACKUP salvo em %s" % bkdir)

sig_blocos_antes = [b.get("name") for b in fluxo["config"]]
sig_tree_antes = fluxo.get("tree")
orig = json.loads(fluxo_str_orig)
blocos = {b["name"]: b for b in fluxo["config"]}

b = blocos[BLOCO]
src = b["jsonata"]

if MARK in src:
    L("JA CONTEM o snapshot -- nada a fazer.")
    open("_bugn_p4_8162.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(0)

ANCORA = '''    r4 = requests.put("https://api.desk.ms/TablesMaestro26", headers=H, json={"TTableMaestro": rfq}, timeout=30)
    if r4.status_code == 200:
     rfqs_geradas.append(rfq_code_i)
   else:
    rfqs_geradas.append(rfq_code_i)'''

NOVO = '''    r4 = requests.put("https://api.desk.ms/TablesMaestro26", headers=H, json={"TTableMaestro": rfq}, timeout=30)
    if r4.status_code == 200:
     rfqs_geradas.append(rfq_code_i)
     # IAG-42/IAG-172: snapshot por item do pacote
     try:
      cfgrows8 = requests.post("https://api.desk.ms/TablesMaestro8/lista", headers=H, json={"Pesquisa": "", "Ativo": "1"}, timeout=20)
      cfg8 = ((cfgrows8.json() or {}).get("root") or [{}])[0]
      snap = {
       "email_envio": cfg8.get("Campo26", ""), "prazo_resposta": str(cfg8.get("Campo1", "") or ""),
       "min_cotacoes": str(cfg8.get("Campo2", "") or ""), "peso_preco": str(cfg8.get("Campo3", "") or ""),
       "peso_prazo": str(cfg8.get("Campo4", "") or ""), "peso_condicoes": str(cfg8.get("Campo5", "") or ""),
       "fup_intervalo": str(cfg8.get("Campo6", "") or ""), "fup_max": str(cfg8.get("Campo7", "") or ""),
       "peso_historico": str(cfg8.get("Campo8", "") or ""), "prazo_max_entrega": str(cfg8.get("Campo9", "") or ""),
       "peso_qualidade": str(cfg8.get("Campo10", "") or ""), "erp_endpoint": cfg8.get("Campo27", ""),
       "erp_auth": cfg8.get("Campo28", ""), "instrucoes_mapa": cfg8.get("Campo29", ""),
       "prazos_pagamento_aceitos": cfg8.get("Campo30", ""), "regras_aceite": cfg8.get("Campo31", "")}
      setup_default = {"modelo_base": "", "cabecalho": [], "colunas": [], "variar_por_fornecedor": False}
      try:
       extras_globais = json.loads(cfg8.get("Campo33") or "[]")
       if isinstance(extras_globais, list) and extras_globais:
        setup_default["colunas"] = [
         {"campo": ("extra_%d" % ii), "label": str(xx.get("label", "")), "tipo": str(xx.get("tipo", "texto")),
          "obrigatorio": bool(xx.get("obrigatorio", False))}
         for ii, xx in enumerate(extras_globais) if isinstance(xx, dict)]
      except Exception:
       pass
      snap["setup"] = setup_default
      requests.put("https://api.desk.ms/TablesMaestro25", headers=H, json={"TTableMaestro": {"Chave": "",
       "Campo26": rfq_code_i, "Campo27": json.dumps(snap, ensure_ascii=False),
       "Campo28": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")}}, timeout=30)
     except Exception:
      pass
   else:
    rfqs_geradas.append(rfq_code_i)'''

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
    open("_bugn_p4_8162.txt", "w", encoding="utf-8").write("\n".join(log))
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
    open("_bugn_p4_8162.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(1)

time.sleep(2)
raw2 = api_post(token, "/Maestro", {"Chave": CHAVE}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
f2 = json.loads(json.loads(raw2)["TMaestro"]["Fluxo"])
b2 = next(x for x in f2["config"] if x["name"] == BLOCO)
L("VERIFICACAO: marcador_presente=%s" % (MARK in b2["jsonata"]))
open("_bugn_p4_8162.txt", "w", encoding="utf-8").write("\n".join(log))
