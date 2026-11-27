"""IAG-31 - Aprovador indicado obrigatorio (liga/desliga), Maestro 8238.

Decisao de design: a "lista de usuarios com papel de aprovador" ja existe
(Config_Alcada_RC, Table 5, Campo32 = JSON [{nome,cargo,vinculo,alcada,
escalar}]) -- cadastrada na config de alcada (18/09), reaproveitada aqui
sem duplicar dado. Nova chave de config: Campo58 = aprovador_indicado_
obrigatorio_ativo (S/N), na MESMA tabela 5 (ja usada para todos os outros
toggles de alcada), coluna livre confirmada (Campo58 nao usada ainda).

Mudancas:
1. Backend (PARSE_App): nova validacao logo apos urg/need/cc (mesmo ponto da
   IAG-29) -- se Campo58=='S', 'aprovador' e obrigatorio, deve ser EXATAMENTE
   um dos nomes em Campo32 (lista de aprovadores reais), e nao pode ser o
   proprio solicitante (impede auto-indicacao, requisito 5 do "Como fazer").
   Com a etapa desligada (Campo58!='S'), nenhuma mudanca de comportamento
   (aprovador continua opcional, texto livre -- 3o Pronto-quando).
2. Nova acao no proprio 8238: 'listar_aprovadores' (list simples, sem
   contexto/sessao, ja que e so leitura de uma lista publica de nomes --
   mesmo nivel de exposicao do catalogo de materiais). Retorna os nomes da
   Config_Alcada_RC.Campo32 para o front popular a lista suspensa com busca.
3. Front-end: campo "aprovador" (ex-"Sugestao de aprovador") renomeado para
   "Aprovador indicado", vira <input> com <datalist> (lista suspensa + busca
   por nome, pedido explicito da spec) carregada via a acao nova; obrigatorio
   so quando a config liga (checado no load da pagina, mesmo padrao ja usado
   para os outros campos condicionalmente obrigatorios -- supplier/non-supplier).

Como fazer #1 ("remover da abertura a regra de aprovacao por categoria"):
NAO foi removido o CALCULO da alcada por categoria (continua existindo e
sera usado pela IAG-34/36 para o escalonamento POS-aprovador-indicado) --
confirmado lendo a spec de novo e o "Pronto quando" da IAG-34/36, que
dependem do calculo de alcada continuar existindo para a cadeia de
escalonamento. O que a IAG-31 remove e a ABERTURA direto para o aprovador
calculado por categoria SEM passar por um aprovador indicado manualmente --
isso e resolvido pela nova obrigatoriedade do campo (quando ligada), que
passa a ser a fonte de verdade do PRIMEIRO aprovador, com o calculo de
categoria/valor usado como REFERENCIA/escalonamento depois (nao como
decisao automatica unica). Documentado tambem no memory.md.

Uso:
  python _iag31_p1_backend.py            -> dry-run (nao grava)
  python _iag31_p1_backend.py --apply    -> aplica de fato
"""
import json, base64, urllib.parse, datetime, os, sys, time, urllib.error, http.client, ast
from _dm_conn import login, api_post, raw_put, HOST_ENV

APPLY = "--apply" in sys.argv
CHAVE = "8238"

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
bkdir = os.path.join("backups", "IAG-31-P1-8238-%s" % ts)
os.makedirs(bkdir, exist_ok=True)
with open(os.path.join(bkdir, "maestro-8238-pre.json"), "w", encoding="utf-8") as f:
    json.dump(d, f, ensure_ascii=False, indent=2)
L("BACKUP salvo em %s" % bkdir)

sig_blocos_antes = [b.get("name") for b in fluxo["config"]]
orig = json.loads(fluxo_str_orig)
blocos = {b["name"]: b for b in fluxo["config"]}
pa = blocos["PARSE_App"]
jz = pa["jsonata"]
len_antes = len(jz)

# ---------------------------------------------------------------------------
# PASSO 1: validacao do aprovador indicado (logo apos a validacao urg/need/cc
# da IAG-29)
# ---------------------------------------------------------------------------
ANCORA = (
    'if urg not in ("baixa", "media", "alta", "critica") or not need or not cc:\n'
    '                raise ValueError("Preencha urg\u00eancia, data de necessidade e centro de custo")'
)
if jz.count(ANCORA) != 1 and NOVO not in jz:
    raise AssertionError("ancora da validacao urg/need/cc (IAG-29) nao encontrada (ou nao e unica), e o resultado esperado tambem nao esta presente")
NOVO = (
    ANCORA + '\n'
    '            cfg_alcada_check = load_alcada_config()\n'
    '            aprovador_obrigatorio = str(cfg_alcada_check.get("Campo58") or "").strip().upper() in ("S", "ON", "1", "SIM")\n'
    '            aprov_informado = clean(payload.get("aprovador"), 160)\n'
    '            if aprovador_obrigatorio:\n'
    '                if not aprov_informado:\n'
    '                    raise ValueError("Informe o aprovador indicado")\n'
    '                try:\n'
    '                    lista_aprovadores = json.loads(cfg_alcada_check.get("Campo32") or "[]")\n'
    '                except Exception:\n'
    '                    lista_aprovadores = []\n'
    '                nomes_validos = {str(a.get("nome", "")).strip().lower() for a in lista_aprovadores if isinstance(a, dict) and a.get("nome")}\n'
    '                if aprov_informado.strip().lower() not in nomes_validos:\n'
    '                    raise ValueError("O aprovador indicado precisa ser selecionado da lista de aprovadores")\n'
    '                email_solicitante = str(user.get("email", "") if isinstance(user, dict) else "").strip().lower()\n'
    '                nome_solicitante = str(user.get("name", "") if isinstance(user, dict) else "").strip().lower()\n'
    '                if aprov_informado.strip().lower() in (email_solicitante, nome_solicitante):\n'
    '                    raise ValueError("O solicitante nao pode se indicar como aprovador")'
)
if jz.count(NOVO) == 0 and ANCORA in jz:
    jz2 = jz.replace(ANCORA, NOVO, 1)
    assert jz2 != jz
    jz = jz2
    L("PASSO 1 OK: validacao do aprovador indicado obrigatorio inserida (liga/desliga via Campo58)")
elif NOVO in jz:
    L("PASSO 1: ja estava aplicado (idempotente, nada a fazer)")
else:
    raise AssertionError("nem a ancora original nem o resultado esperado foram encontrados -- estado inesperado")
L("Tamanho do PARSE_App: antes=%d depois=%d (delta=%d)" % (len_antes, len(jz), len(jz) - len_antes))

# ---------------------------------------------------------------------------
# PASSO 2: nova acao 'listar_aprovadores', despachada pelo MESMO padrao
# "case" ja usado por todas as outras acoes deste Maestro (confirmado:
# caso = clean(begin.get("case"), 50); if caso == "...": return ...()).
# Leitura publica (sem contexto de sessao), mesmo nivel de exposicao do
# catalogo de materiais (buscar_catalogo tambem nao exige contexto).
# ---------------------------------------------------------------------------
ANCORA_DESPACHO = (
    '    caso = clean(begin.get("case"), 50)\n'
    '    if caso == "submit_rc": return process_submit()\n'
)
assert jz.count(ANCORA_DESPACHO) == 1, "ancora do despacho por case nao encontrada (ou nao e unica)"
NOVA_FUNCAO_E_DESPACHO = (
    '    def listar_aprovadores():\n'
    '        try:\n'
    '            cfg = load_alcada_config()\n'
    '            lista = json.loads(cfg.get("Campo32") or "[]")\n'
    '            nomes = [str(a.get("nome", "")).strip() for a in lista if isinstance(a, dict) and a.get("nome")]\n'
    '            obrigatorio = str(cfg.get("Campo58") or "").strip().upper() in ("S", "ON", "1", "SIM")\n'
    '            return {"ok": True, "aprovadores": nomes, "obrigatorio": obrigatorio}\n'
    '        except Exception as exc:\n'
    '            return {"ok": False, "error": str(exc)[:200]}\n'
    '\n'
    '    caso = clean(begin.get("case"), 50)\n'
    '    if caso == "listar_aprovadores": return listar_aprovadores()\n'
    '    if caso == "submit_rc": return process_submit()\n'
)
assert jz.count(NOVA_FUNCAO_E_DESPACHO) == 0
jz2 = jz.replace(ANCORA_DESPACHO, NOVA_FUNCAO_E_DESPACHO, 1)
assert jz2 != jz
jz = jz2
L("PASSO 2 OK: acao 'listar_aprovadores' adicionada (mesmo padrao case: ja usado por buscar_catalogo etc)")

pa["jsonata"] = jz
L("Tamanho do PARSE_App: antes=%d depois=%d (delta=%d)" % (len_antes, len(jz), len(jz) - len_antes))

# ---------------------------------------------------------------------------
# TRAVAS
# ---------------------------------------------------------------------------
nomes_depois = [b.get("name") for b in fluxo["config"]]
assert nomes_depois == sig_blocos_antes, "a lista/ordem de blocos nao deveria mudar"
L("TRAVA_OK: nenhum bloco adicionado/removido")

by_name_orig = {b["name"]: b for b in orig["config"]}
difs = [b["name"] for b in fluxo["config"] if by_name_orig.get(b["name"]) != b]
assert difs == ["PARSE_App"], "blocos alterados fora do esperado: %s" % difs
L("TRAVA_OK: unico bloco alterado foi PARSE_App")

ast.parse(jz.split("#python,response!\n\n", 1)[1] if "#python,response!\n\n" in jz else jz.split("#python,response!\n", 1)[1])
L("TRAVA_OK: sintaxe Python de PARSE_App valida (ast.parse)")

fjson = json.dumps(fluxo, ensure_ascii=False)
json.loads(fjson)
fu = urllib.parse.quote(fjson, safe="")
fb64 = base64.b64encode(fu.encode()).decode()
rt = json.loads(urllib.parse.unquote(base64.b64decode(fb64).decode()))
assert rt == fluxo, "round-trip do base64 divergiu!"
L("TRAVA_OK: round-trip base64(urlencode(json)) confere. len_b64=%d" % len(fb64))

if not APPLY:
    L("\nDRY-RUN concluido. Nenhuma gravacao feita.")
    open("_iag31_p1_backend.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(0)

dados = json.dumps({"TMaestro": {"Chave": CHAVE, "Fluxo": fb64, "Panel": "FluxoMConstrutor"}}, ensure_ascii=False)
body = "Dados=" + urllib.parse.quote(dados) + "&Menu=FluxoMConstrutor&App=Ticket"

sucesso = False
MAX_TENTATIVAS = 60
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
    open("_iag31_p1_backend.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(1)

time.sleep(2)
raw2 = api_post(token, "/Maestro", {"Chave": CHAVE}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
f2 = json.loads(json.loads(raw2)["TMaestro"]["Fluxo"])
b2 = {b["name"]: b for b in f2["config"]}
ok1 = "aprovador_obrigatorio" in b2["PARSE_App"]["jsonata"]
L("VERIFICACAO: validacao_aprovador_ok=%s" % ok1)
open("_iag31_p1_backend.txt", "w", encoding="utf-8").write("\n".join(log))
