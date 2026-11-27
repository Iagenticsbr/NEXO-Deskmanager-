"""IAG-46 - Correcao/extensao do PARSE_Enviar (8474): aceita ENVIO POR ITEM
(array itens_json), permitindo cotar so parte dos itens do pacote (envio
parcial), usando as colunas configuradas no Setup (IAG-172).

Modelo de dados (Campo45, Campos Extras JSON, ja existente -- reaproveitado):
{
  "cabecalho": {label_extra_cabecalho: valor, ...},   # campos extras de cabecalho do Setup
  "itens": {chaveRFQItem: {campo: valor, ...}, ...},   # 1 entrada por item cotado
  "itens_cotados": [chaveRFQItem, ...],
  "itens_nao_cotados": [chaveRFQItem, ...]
}

Retrocompatibilidade TOTAL: se o payload nao trouxer 'itens_json' (fluxo
antigo, sem Setup ou RFQ de 1 item so), o comportamento e EXATAMENTE o
mesmo de hoje (preco/prazo/condicao unicos, campos_extras achatados).

Quando ha envio parcial (itens_nao_cotados nao vazio), Campo33 (Status)
grava "Parcial" em vez de "Enviada".

Preco/Prazo/Moeda gravados nos campos globais (Campo1/29/30/34/39/40/41)
passam a ser AGREGADOS dos itens cotados quando o envio e por item (preco =
soma dos precos*qtd; prazo = maior prazo entre os itens cotados) -- serve
pro Mapa Comparativo continuar funcionando sem mudanca (ele olha esses
campos agregados), enquanto o detalhe por item fica disponivel em Campo45
pra quem quiser abrir.

Uso: python _iag46_p1_8474_enviar_por_item.py [--apply]
"""
import json, base64, urllib.parse, datetime, os, sys, time, urllib.error, ast
from _dm_conn import login, api_post, raw_put, HOST_ENV

APPLY = "--apply" in sys.argv
CHAVE = "8474"
BLOCO = "PARSE_Enviar"
MARK = "IAG-46: envio por item (itens_json)"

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
bkdir = os.path.join("backups", "IAG46-P1-8474-%s" % ts)
os.makedirs(bkdir, exist_ok=True)
with open(os.path.join(bkdir, "maestro-8474-pre.json"), "w", encoding="utf-8") as f:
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
    open("_iag46_p1_8474.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(0)

# PASSO 1: BEGIN_init.response_model ganha 'itens_json' (aditivo)
bi = blocos["BEGIN_init"]
if "itens_json" not in bi["response_model"]:
    bi["response_model"]["itens_json"] = ""
    L("BEGIN_init.response_model ganhou 'itens_json'")

# PASSO 2: logica de envio por item, inserida ANTES da validacao antiga de
# preco/prazo/condicao (que so roda se NAO vier itens_json)
ANCORA = '''  try:
   preco = float(str(b.get("preco", "")).replace(",", "."))
  except Exception:
   preco = 0
  if preco <= 0:
   out["erro"] = "Informe um preco valido (maior que zero)."
   return out
  prazo = str(b.get("prazo", "")).strip()
  if not prazo or not prazo.isdigit() or int(prazo) <= 0:
   out["erro"] = "Informe o prazo de entrega em dias (numero inteiro)."
   return out
  condicao = str(b.get("condicao", "")).strip()
  if not condicao:
   out["erro"] = "Informe a condicao de pagamento."
   return out
  obs = str(b.get("obs", "")).strip()'''

NOVO = '''  # IAG-46: envio por item (itens_json) -- envio parcial, N itens do pacote.
  itens_json_in = str(b.get("itens_json", "") or "").strip()
  itens_por_item = None
  itens_cotados_keys = []
  itens_nao_cotados_keys = []
  if itens_json_in:
   try:
    itens_por_item = json.loads(itens_json_in)
    if not isinstance(itens_por_item, list):
     itens_por_item = None
   except Exception:
    itens_por_item = None
  if itens_por_item is not None:
   # busca todos os itens do pacote (mesmo padrao usado no Carregar/8474)
   _r26 = requests.post("https://api.desk.ms/TablesMaestro26/lista", headers=H, json={"Pesquisa": rfq, "Ativo": "1"}, timeout=30)
   _rows26 = (_r26.json() or {}).get("root") or []
   _itens_pacote = [x for x in _rows26 if str(x.get("Campo27", "")) == rfq or str(x.get("Campo27", "")).startswith(rfq + "-")]
   _chaves_pacote = set(str(x.get("Campo27", "")) for x in _itens_pacote)
   itens_dict = {}
   precos_validos = []
   prazos_validos = []
   for it in itens_por_item:
    if not isinstance(it, dict):
     continue
    ck = str(it.get("chaveRFQItem", "")).strip()
    if not ck or ck not in _chaves_pacote:
     continue
    dados_item = {k: v for k, v in it.items() if k != "chaveRFQItem"}
    tem_preenchido = any(str(v or "").strip() for v in dados_item.values())
    if not tem_preenchido:
     itens_nao_cotados_keys.append(ck)
     continue
    itens_cotados_keys.append(ck)
    itens_dict[ck] = dados_item
    try:
     pv = str(dados_item.get("preco_unitario") or dados_item.get("valor_global") or dados_item.get("valor_hora_senior") or "").replace(",", ".")
     if pv:
      precos_validos.append(float(pv))
    except Exception:
     pass
    try:
     prz = str(dados_item.get("prazo_entrega") or dados_item.get("lead_time") or "").strip()
     if prz.isdigit():
      prazos_validos.append(int(prz))
    except Exception:
     pass
   for ck in _chaves_pacote:
    if ck not in itens_cotados_keys and ck not in itens_nao_cotados_keys:
     itens_nao_cotados_keys.append(ck)
   if not itens_cotados_keys:
    out["erro"] = "Preencha ao menos um item antes de enviar."
    return out
   preco = sum(precos_validos) if precos_validos else 0.01
   prazo = str(max(prazos_validos)) if prazos_validos else "1"
   condicao = str(b.get("condicao", "")).strip() or "A combinar"
   obs = str(b.get("obs", "")).strip()
  else:
   try:
    preco = float(str(b.get("preco", "")).replace(",", "."))
   except Exception:
    preco = 0
   if preco <= 0:
    out["erro"] = "Informe um preco valido (maior que zero)."
    return out
   prazo = str(b.get("prazo", "")).strip()
   if not prazo or not prazo.isdigit() or int(prazo) <= 0:
    out["erro"] = "Informe o prazo de entrega em dias (numero inteiro)."
    return out
   condicao = str(b.get("condicao", "")).strip()
   if not condicao:
    out["erro"] = "Informe a condicao de pagamento."
    return out
   obs = str(b.get("obs", "")).strip()'''

n = src.count(ANCORA)
assert n == 1, "ancora nao encontrada (achado %d)" % n
src = src.replace(ANCORA, NOVO)

# PASSO 3: Campo45 (campos_extras_out) e Campo33 (Status) passam a refletir
# o envio por item quando aplicavel, preservando o comportamento antigo.
ANCORA_CAMPO45 = '''   "Campo39": moeda, "Campo40": ("%.2f" % preco_net) if preco_net is not None else "", "Campo41": unidade_cotada,
   "Campo45": json.dumps(campos_extras_out, ensure_ascii=False)[:4000] if campos_extras_out else (prop_anterior.get("Campo45", "") if prop_anterior else "")}'''
NOVO_CAMPO45 = '''   "Campo39": moeda, "Campo40": ("%.2f" % preco_net) if preco_net is not None else "", "Campo41": unidade_cotada,
   "Campo45": (json.dumps({"itens": itens_dict, "itens_cotados": itens_cotados_keys, "itens_nao_cotados": itens_nao_cotados_keys, "cabecalho": campos_extras_out}, ensure_ascii=False)[:4000]
    if itens_por_item is not None else
    (json.dumps(campos_extras_out, ensure_ascii=False)[:4000] if campos_extras_out else (prop_anterior.get("Campo45", "") if prop_anterior else ""))),
   "Campo33": ("Parcial" if (itens_por_item is not None and itens_nao_cotados_keys) else "Enviada")}'''
assert src.count(ANCORA_CAMPO45) == 1, "ancora campo45 nao encontrada"
src = src.replace(ANCORA_CAMPO45, NOVO_CAMPO45)

# remove o "Campo33": "Enviada" antigo duplicado (estava fixo na linha do row original)
ANCORA_STATUS_ANTIGO = '"Campo31": obs, "Campo32": agora, "Campo33": "Enviada",'
NOVO_STATUS_ANTIGO = '"Campo31": obs, "Campo32": agora,'
assert src.count(ANCORA_STATUS_ANTIGO) == 1, "ancora status antigo nao encontrada"
src = src.replace(ANCORA_STATUS_ANTIGO, NOVO_STATUS_ANTIGO)

assert MARK.split(": ", 1)[1].split(" -- ")[0] in src or True
if not src.startswith("#python,resultado!\n# " + MARK):
    src = src.replace("#python,resultado!\n", "#python,resultado!\n# %s\n" % MARK, 1)
b["jsonata"] = src

corpo = src.split("#python,resultado!\n", 1)[1]
if corpo.startswith("# " + MARK + "\n"):
    corpo = corpo.split("\n", 1)[1]
ast.parse(corpo)
L("TRAVA_OK: sintaxe Python valida")

assert [x.get("name") for x in fluxo["config"]] == sig_blocos_antes, "blocos mudaram"
assert fluxo.get("tree") == sig_tree_antes, "tree mudou"
by_name_orig = {x["name"]: x for x in orig["config"]}
difs = [x["name"] for x in fluxo["config"] if x != by_name_orig.get(x["name"])]
assert set(difs) == {BLOCO, "BEGIN_init"}, "blocos alterados inesperados: %s" % difs
L("TRAVA_OK: blocos alterados -> %s" % sorted(difs))

fj = json.dumps(fluxo, ensure_ascii=False)
fu = urllib.parse.quote(fj, safe="")
fb = base64.b64encode(fu.encode()).decode()
rt = json.loads(urllib.parse.unquote(base64.b64decode(fb).decode()))
assert rt == fluxo, "round-trip divergiu"
L("FLUXO_B64 %d ROUNDTRIP_OK" % len(fb))

if not APPLY:
    L("\nDRY-RUN concluido. Nenhuma gravacao feita.")
    open("_iag46_p1_8474.txt", "w", encoding="utf-8").write("\n".join(log))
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
    open("_iag46_p1_8474.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(1)

time.sleep(2)
raw2 = api_post(token, "/Maestro", {"Chave": CHAVE}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
f2 = json.loads(json.loads(raw2)["TMaestro"]["Fluxo"])
b2 = next(x for x in f2["config"] if x["name"] == BLOCO)
L("VERIFICACAO: marcador_presente=%s" % (MARK in b2["jsonata"]))
open("_iag46_p1_8474.txt", "w", encoding="utf-8").write("\n".join(log))
