"""IAG-37 - Visibilidade das RCs por categoria do comprador (Maestro 8195).

Decisao de design (documentada no memory.md): como a plataforma Desk nao
expoe nativamente "quem e o operador logado" dentro de um MiniApp embed
(confirmado: nenhum endpoint de sessao/operador logado na API oficial, e os
Maestros Panel existentes --8195, 8162-- nao tem mecanismo de SSO como o
8238/Portal do Solicitante tem), a identificacao do comprador logado e feita
por um SELETOR na topbar ("Eu sou"), persistido em localStorage do navegador
-- simulacao leve de "sessao" sem exigir SSO completo (fora do escopo desta
tarefa). O backend recebe esse valor em TODAS as chamadas de Listar.

Logica do filtro (aplicada no BACKEND, nao so no front -- requisito
explicito da spec "Aplicar o filtro no back-end, nao so no front"):
1. BEGIN_init ganha 2 campos novos: chaveOperador, papel (opcional,
   "gestor" ignora o filtro).
2. PARSE_Listar: se papel=="gestor" ou chaveOperador vazio, comportamento
   ATUAL preservado (lista tudo) -- retrocompatibilidade total, nenhuma
   chamada existente quebra.
3. Se chaveOperador informado e papel != "gestor": busca o vinculo do
   comprador na tabela 28 (Nexo_Compradores_Config). Se nao encontrado (nao
   e comprador vinculado a nenhuma categoria), tambem lista tudo -- regra
   explicita da spec: "RC sem categoria, ou de categoria sem comprador, vai
   para uma fila visivel ao gestor" -- um operador sem vinculo e tratado
   como gestor/sem filtro (nao faz sentido escondar tudo de alguem que
   ainda nao foi configurado).
4. Se o comprador TEM vinculo: filtra rcs_sem_rfq e rfqs pelas categorias
   vinculadas a ele (Campo37 da RC / Campo38 da RFQ-pacote, ja expostos
   antes). RCs/RFQs sem categoria OU de categoria sem NENHUM comprador
   vinculado ficam numa lista separada "fila_gestor" (sempre retornada,
   visivel so quando o front decidir mostrar -- ou seja, nunca ficam
   invisiveis para ningum).

Front-end: seletor "Eu sou" (select de operadores reais, chamando
ListarOperadoresDisponiveis do Maestro 008784/Central de Compradores) +
checkbox "Sou gestor de compras (ver tudo)", persistidos em localStorage,
enviados em toda chamada de Listar.

Uso:
  python _iag37_p1_backend_filtro.py            -> dry-run (nao grava)
  python _iag37_p1_backend_filtro.py --apply    -> aplica de fato
"""
import json, base64, urllib.parse, datetime, os, sys, time, urllib.error, http.client, ast
from _dm_conn import login, api_post, raw_put, HOST_ENV

APPLY = "--apply" in sys.argv
CHAVE = "8195"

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
bkdir = os.path.join("backups", "IAG-37-P1-8195-%s" % ts)
os.makedirs(bkdir, exist_ok=True)
with open(os.path.join(bkdir, "maestro-8195-pre.json"), "w", encoding="utf-8") as f:
    json.dump(d, f, ensure_ascii=False, indent=2)
L("BACKUP salvo em %s" % bkdir)

sig_blocos_antes = [b.get("name") for b in fluxo["config"]]
orig = json.loads(fluxo_str_orig)
blocos = {b["name"]: b for b in fluxo["config"]}

# ---------------------------------------------------------------------------
# PASSO 1: BEGIN_init ganha chaveOperador/papel (aditivo)
# ---------------------------------------------------------------------------
bi = blocos["BEGIN_init"]
for campo, default in (("chaveOperador", ""), ("papel", "")):
    if campo not in bi["response_model"]:
        bi["response_model"][campo] = default
L("PASSO 1 OK: BEGIN_init.response_model com chaveOperador/papel (%d campos)" % len(bi["response_model"]))

# ---------------------------------------------------------------------------
# PASSO 2: PARSE_Listar -- aplicar filtro por categoria do comprador logado
# ---------------------------------------------------------------------------
pl = blocos["PARSE_Listar"]
jz = pl["jsonata"]
len_antes = len(jz)

ANCORA = (
    ' import json\n'
    ' H = _api(memoria)\n'
    ' out = {"ok": "N", "erro": "", "dados_json": ""}\n'
    ' try:\n'
    '  rcs = _rows(H, 1)\n'
)
assert jz.count(ANCORA) == 1, "ancora do inicio de PARSE_Listar nao encontrada (ou nao e unica)"
NOVO_INICIO = (
    ' import json\n'
    ' b = memoria.get("BEGIN_init", {})\n'
    ' H = _api(memoria)\n'
    ' out = {"ok": "N", "erro": "", "dados_json": ""}\n'
    ' try:\n'
    '  rcs = _rows(H, 1)\n'
)
assert jz.count(NOVO_INICIO) == 0
jz2 = jz.replace(ANCORA, NOVO_INICIO, 1)
assert jz2 != jz
jz = jz2
L("PASSO 2a OK: PARSE_Listar le BEGIN_init (b)")

ANCORA_RCS_SEM = (
    '  rfq_codes = set(str(q.get("Campo26", "")) for q in rfqs)\n'
    '  rcs_sem = []\n'
    '  for r in rcs:\n'
    '   if str(r.get("Campo33", "")).lower() == "aprovado" and str(r.get("Campo26", "")) not in rfq_codes:\n'
    '    rcs_sem.append({"chave": str(r.get("Chave")), "rc": r.get("Campo26", ""), "item": r.get("Campo27", ""),\n'
    '     "qtd": r.get("Campo28", ""), "valor": r.get("Campo30", ""), "solicitante": r.get("Campo32", ""),\n'
    '     "urgencia": r.get("Campo29", ""), "categoria": r.get("Campo37", "")})\n'
)
assert jz.count(ANCORA_RCS_SEM) == 1, "ancora de rcs_sem nao encontrada (ou nao e unica)"
NOVO_RCS_SEM = (
    '  rfq_codes = set(str(q.get("Campo26", "")) for q in rfqs)\n'
    '  rcs_sem = []\n'
    '  for r in rcs:\n'
    '   if str(r.get("Campo33", "")).lower() == "aprovado" and str(r.get("Campo26", "")) not in rfq_codes:\n'
    '    rcs_sem.append({"chave": str(r.get("Chave")), "rc": r.get("Campo26", ""), "item": r.get("Campo27", ""),\n'
    '     "qtd": r.get("Campo28", ""), "valor": r.get("Campo30", ""), "solicitante": r.get("Campo32", ""),\n'
    '     "urgencia": r.get("Campo29", ""), "categoria": r.get("Campo37", "")})\n'
    '\n'
    '  # IAG-37: filtro de visibilidade por categoria do comprador logado\n'
    '  chave_op = str(b.get("chaveOperador", "")).strip()\n'
    '  papel = str(b.get("papel", "")).strip().lower()\n'
    '  categorias_comprador = None\n'
    '  if chave_op and papel != "gestor":\n'
    '   try:\n'
    '    linhas28 = _rows(H, 28)\n'
    '    vinculo = next((x for x in linhas28 if str(x.get("Campo26")) == chave_op and str(x.get("Campo31", "S")).upper() != "N"), None)\n'
    '    if vinculo:\n'
    '     cats_json = json.loads(vinculo.get("Campo29") or "[]")\n'
    '     categorias_comprador = set(str(c.get("categoria", "")).strip().lower() for c in cats_json if isinstance(c, dict) and c.get("categoria"))\n'
    '   except Exception:\n'
    '    categorias_comprador = None\n'
    '\n'
    '  fila_gestor_rcs = []\n'
    '  if categorias_comprador is not None:\n'
    '   rcs_filtradas = []\n'
    '   for item_rc in rcs_sem:\n'
    '    cat_rc = str(item_rc.get("categoria") or "").strip().lower()\n'
    '    if cat_rc and cat_rc in categorias_comprador:\n'
    '     rcs_filtradas.append(item_rc)\n'
    '    elif not cat_rc or cat_rc not in categorias_comprador:\n'
    '     fila_gestor_rcs.append(item_rc)\n'
    '   rcs_sem = rcs_filtradas\n'
)
assert jz.count(NOVO_RCS_SEM) == 0
jz2 = jz.replace(ANCORA_RCS_SEM, NOVO_RCS_SEM, 1)
assert jz2 != jz
jz = jz2
L("PASSO 2b OK: logica de filtro de categoria inserida (rcs_sem_rfq)")

# RFQs tambem precisam ser filtradas (lista principal)
ANCORA_LISTA_RFQ = (
    '  lista = []\n'
    '  for q in rfqs:\n'
    '   code = str(q.get("Campo27", ""))\n'
    '   cv = [c for c in convs if str(c.get("Campo26")) == code]\n'
    '   pp = [p for p in props if str(p.get("Campo26")) == code]\n'
    '   oc = [o for o in ocs if str(o.get("Campo27")) == code]\n'
    '   lista.append({"chave": str(q.get("Chave")), "rfq": code, "rc": q.get("Campo26", ""), "item": q.get("Campo28", ""),\n'
    '    "qtd": q.get("Campo29", ""), "valor": q.get("Campo31", ""), "status": q.get("Campo33", ""),\n'
    '    "solicitante": q.get("Campo34", ""), "urgencia": q.get("Campo30", ""),\n'
    '    "convidados": len(cv), "respondidos": len([c for c in cv if str(c.get("Campo34", "")).lower() == "respondido"]),\n'
    '    "propostas": len(pp), "oc": (oc[0].get("Campo26", "") if oc else ""), "oc_status": (oc[0].get("Campo35", "") if oc else "")})\n'
)
assert jz.count(ANCORA_LISTA_RFQ) == 1, "ancora da lista de RFQs nao encontrada (ou nao e unica)"
NOVO_LISTA_RFQ = (
    '  lista = []\n'
    '  fila_gestor_rfqs = []\n'
    '  for q in rfqs:\n'
    '   code = str(q.get("Campo27", ""))\n'
    '   cv = [c for c in convs if str(c.get("Campo26")) == code]\n'
    '   pp = [p for p in props if str(p.get("Campo26")) == code]\n'
    '   oc = [o for o in ocs if str(o.get("Campo27")) == code]\n'
    '   item_lista = {"chave": str(q.get("Chave")), "rfq": code, "rc": q.get("Campo26", ""), "item": q.get("Campo28", ""),\n'
    '    "qtd": q.get("Campo29", ""), "valor": q.get("Campo31", ""), "status": q.get("Campo33", ""),\n'
    '    "solicitante": q.get("Campo34", ""), "urgencia": q.get("Campo30", ""),\n'
    '    "convidados": len(cv), "respondidos": len([c for c in cv if str(c.get("Campo34", "")).lower() == "respondido"]),\n'
    '    "propostas": len(pp), "oc": (oc[0].get("Campo26", "") if oc else ""), "oc_status": (oc[0].get("Campo35", "") if oc else ""),\n'
    '    "categoria": q.get("Campo38", "")}\n'
    '   if categorias_comprador is not None:\n'
    '    cat_q = str(item_lista.get("categoria") or "").strip().lower()\n'
    '    if cat_q and cat_q in categorias_comprador:\n'
    '     lista.append(item_lista)\n'
    '    else:\n'
    '     fila_gestor_rfqs.append(item_lista)\n'
    '   else:\n'
    '    lista.append(item_lista)\n'
)
assert jz.count(NOVO_LISTA_RFQ) == 0
jz2 = jz.replace(ANCORA_LISTA_RFQ, NOVO_LISTA_RFQ, 1)
assert jz2 != jz
jz = jz2
L("PASSO 2c OK: logica de filtro de categoria inserida (lista de RFQs)")

ANCORA_OUT_FINAL = (
    '  out["dados_json"] = json.dumps({"rcs_sem_rfq": rcs_sem, "rfqs": lista, "templates": templates,\n'
    '   "config": config, "contas_email": contas}, ensure_ascii=False)\n'
)
assert jz.count(ANCORA_OUT_FINAL) == 1, "ancora do dados_json final nao encontrada (ou nao e unica)"
NOVO_OUT_FINAL = (
    '  out["dados_json"] = json.dumps({"rcs_sem_rfq": rcs_sem, "rfqs": lista, "templates": templates,\n'
    '   "config": config, "contas_email": contas, "fila_gestor_rcs": fila_gestor_rcs,\n'
    '   "fila_gestor_rfqs": fila_gestor_rfqs, "filtro_aplicado": categorias_comprador is not None}, ensure_ascii=False)\n'
)
assert jz.count(NOVO_OUT_FINAL) == 0
jz2 = jz.replace(ANCORA_OUT_FINAL, NOVO_OUT_FINAL, 1)
assert jz2 != jz
jz = jz2
L("PASSO 2d OK: dados_json inclui fila_gestor_rcs/rfqs + flag filtro_aplicado")

pl["jsonata"] = jz
L("Tamanho do PARSE_Listar: antes=%d depois=%d (delta=%d)" % (len_antes, len(jz), len(jz) - len_antes))

# ---------------------------------------------------------------------------
# TRAVAS
# ---------------------------------------------------------------------------
nomes_depois = [b.get("name") for b in fluxo["config"]]
assert nomes_depois == sig_blocos_antes, "a lista/ordem de blocos nao deveria mudar"
L("TRAVA_OK: nenhum bloco adicionado/removido")

by_name_orig = {b["name"]: b for b in orig["config"]}
difs = [b["name"] for b in fluxo["config"] if by_name_orig.get(b["name"]) != b]
assert set(difs) == {"BEGIN_init", "PARSE_Listar"}, "blocos alterados fora do esperado: %s" % difs
L("TRAVA_OK: blocos alterados dentro do esperado -> %s" % sorted(difs))

ast.parse(jz.split("#python,resultado!\n", 1)[1])
L("TRAVA_OK: sintaxe Python de PARSE_Listar valida (ast.parse)")

fjson = json.dumps(fluxo, ensure_ascii=False)
json.loads(fjson)
fu = urllib.parse.quote(fjson, safe="")
fb64 = base64.b64encode(fu.encode()).decode()
rt = json.loads(urllib.parse.unquote(base64.b64decode(fb64).decode()))
assert rt == fluxo, "round-trip do base64 divergiu!"
L("TRAVA_OK: round-trip base64(urlencode(json)) confere. len_b64=%d" % len(fb64))

if not APPLY:
    L("\nDRY-RUN concluido. Nenhuma gravacao feita.")
    open("_iag37_p1_backend_filtro.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(0)

dados = json.dumps({"TMaestro": {"Chave": CHAVE, "Fluxo": fb64, "Panel": "FluxoMConstrutor"}}, ensure_ascii=False)
body = "Dados=" + urllib.parse.quote(dados) + "&Menu=FluxoMConstrutor&App=Ticket"

sucesso = False
MAX_TENTATIVAS = 40
for tent in range(1, MAX_TENTATIVAS + 1):
    try:
        resp = raw_put(token, "/Maestro", body, host=HOST_ENV)
        L("TENTATIVA %d -> 200 (resp=%s)" % (tent, resp[:60]))
        sucesso = True
        break
    except urllib.error.HTTPError as e:
        L("TENTATIVA %d -> HTTP-%d" % (tent, e.code))
        time.sleep(1 + tent * 0.5)
    except (http.client.RemoteDisconnected, ConnectionResetError, urllib.error.URLError) as e:
        L("TENTATIVA %d -> ERRO CONEXAO %s" % (tent, str(e)[:80]))
        time.sleep(1 + tent * 0.5)

if not sucesso:
    L("FALHOU apos %d tentativas." % MAX_TENTATIVAS)
    open("_iag37_p1_backend_filtro.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(1)

time.sleep(2)
raw2 = api_post(token, "/Maestro", {"Chave": CHAVE}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
f2 = json.loads(json.loads(raw2)["TMaestro"]["Fluxo"])
b2 = {b["name"]: b for b in f2["config"]}
ok1 = "chaveOperador" in b2["BEGIN_init"]["response_model"]
ok2 = "fila_gestor_rcs" in b2["PARSE_Listar"]["jsonata"]
L("VERIFICACAO: begin_init_ok=%s parse_listar_ok=%s" % (ok1, ok2))
open("_iag37_p1_backend_filtro.txt", "w", encoding="utf-8").write("\n".join(log))
