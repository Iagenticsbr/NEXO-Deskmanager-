"""IAG-38 - Parte 1b: cria o Maestro novo 'Nexo - Central de Compradores'
(backend da Central de controle comprador <-> categoria/time).

Segue o MESMO padrao de criacao de Maestro ja usado no projeto
(fase2-catalogo/02-criar-maestro.mjs, Nexo Catalogo): PUT /Maestro com
Chave="" para criar, depois PUT do Fluxo via FluxoMConstrutor.

Fluxo inicial (esqueleto minimo, mesmo padrao de todos os outros Maestros do
sistema): BEGIN_init -> PARSE_Authorization -> IF_Existe_Tipo_de_Acao ->
TRUE_/FALSE_. As acoes de negocio sao adicionadas DEPOIS, num segundo script
(_iag38_p2_acoes.py), para manter cada deploy pequeno e revisavel.

Uso:
  python _iag38_p1b_criar_maestro.py            -> dry-run (so monta, nao envia)
  python _iag38_p1b_criar_maestro.py --apply    -> cria de fato
"""
import json, base64, urllib.parse, sys, time, urllib.error, http.client
from _dm_conn import login, HOST_API, HOST_ENV, _req, api_post, raw_put

APPLY = "--apply" in sys.argv
NOME_MAESTRO = "Nexo - Central de Compradores"

log = []
def L(m):
    log.append(m)
    print(m)

token = login()

# ---------------------------------------------------------------------------
# PASSO 1: ver se ja existe (idempotente)
# ---------------------------------------------------------------------------
body_lista = "Dados=" + urllib.parse.quote(json.dumps({"Pesquisa": NOME_MAESTRO, "Ativo": "1", "Ordem": []})) + "&App=Panel&Mobile=false"
raw_lista = _req(HOST_API + "/Maestro/lista", data=body_lista,
    headers={"Authorization": token, "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"}, method="POST")
lista = (json.loads(raw_lista) or {}).get("root") or []
achado = next((m for m in lista if m.get("Nome") == NOME_MAESTRO), None)
chave = achado.get("Chave") if achado else None
L("Maestro ja existe? %s (chave=%s)" % (bool(chave), chave))

if not APPLY:
    L("\nDRY-RUN: nao cria nada. Rode com --apply para criar de verdade.")
    open("_iag38_p1b_criar_maestro.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(0)

if not chave:
    dados = {"TMaestro": {"Chave": "", "UrlIcone": "", "Fluxo": "", "Modal": "S", "ChaveBackup": "",
        "Nome": NOME_MAESTRO,
        "Descricao": "Central de controle: vincula compradores a categorias e times, para roteamento de RCs/RFQs (IAG-38).",
        "PermPerf": [""]}, "TMaestroConstante": []}
    body = "Dados=" + urllib.parse.quote(json.dumps(dados, ensure_ascii=False)) + "&Menu=Maestro&App=Panel"
    r = _req(HOST_API + "/Maestro", data=body,
        headers={"Authorization": token, "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"}, method="PUT")
    L("Criar Maestro -> %s" % r[:200])
    chave = r.strip().strip('"')
    import re
    m = re.search(r"(\d+)\s*$", chave)
    if m:
        chave = m.group(1)

chave = str(chave).zfill(6)
L("Chave do Maestro: %s" % chave)

# ---------------------------------------------------------------------------
# PASSO 2: fluxo esqueleto (BEGIN_init -> PARSE_Authorization -> IF/TRUE/FALSE)
# ---------------------------------------------------------------------------
fluxo = {
    "config": [
        {"name": "BEGIN_init", "response_model": {"acao": "Ping"}},
        {"name": "PARSE_Authorization", "jsonata": '{\n  "Authorization":{{CRON_comprai_auth.access_token}}\n}',
         "response_model": {"Authorization": ""}},
        {"name": "IF_Existe_Tipo_de_Acao", "statement": '$exists({{BEGIN_init.acao}})'},
        {"name": "TRUE_Existe_Tipo_de_Acao", "return": {"msg": "", "pass": True}},
        {"name": "FALSE_Existe_Tipo_de_Acao", "return": {"msg": "backend Central de Compradores - use o MiniApp Nexo", "pass": True}},
    ],
    "tree": "BEGIN_init;BEGIN_init.PARSE_Authorization;BEGIN_init.PARSE_Authorization.IF_Existe_Tipo_de_Acao;BEGIN_init.PARSE_Authorization.IF_Existe_Tipo_de_Acao.TRUE_Existe_Tipo_de_Acao;BEGIN_init.PARSE_Authorization.IF_Existe_Tipo_de_Acao.FALSE_Existe_Tipo_de_Acao",
    "constants": [],
    "cron": ["CRON_comprai_auth"],
}
fjson = json.dumps(fluxo, ensure_ascii=False)
fu = urllib.parse.quote(fjson, safe="")
fb64 = base64.b64encode(fu.encode()).decode()
rt = json.loads(urllib.parse.unquote(base64.b64decode(fb64).decode()))
assert rt == fluxo, "round-trip do base64 divergiu!"
L("TRAVA_OK: round-trip base64(urlencode(json)) confere. len_b64=%d" % len(fb64))

dados2 = json.dumps({"TMaestro": {"Chave": chave, "Fluxo": fb64, "Panel": "FluxoMConstrutor"}}, ensure_ascii=False)
body2 = "Dados=" + urllib.parse.quote(dados2) + "&Menu=FluxoMConstrutor&App=Ticket"

sucesso = False
for tent in range(1, 16):
    try:
        resp = raw_put(token, "/Maestro", body2, host=HOST_ENV)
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
    L("FALHOU ao gravar o fluxo esqueleto.")
    open("_iag38_p1b_criar_maestro.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(1)

time.sleep(2)
raw2 = api_post(token, "/Maestro", {"Chave": chave}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
d2 = json.loads(raw2)
L("Maestro criado. Chave=%s | Token (webhook)=%s" % (chave, d2["TMaestro"].get("Token", "")[:80]))
with open("_iag38_maestro_info.json", "w", encoding="utf-8") as f:
    json.dump({"chave": chave, "token": d2["TMaestro"].get("Token", ""), "nome": NOME_MAESTRO}, f, indent=2, ensure_ascii=False)
open("_iag38_p1b_criar_maestro.txt", "w", encoding="utf-8").write("\n".join(log))
