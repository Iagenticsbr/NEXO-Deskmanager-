"""IAG-31 - Parte 3: front-end do formulario de RC (Maestro 8238).

Mudancas no template HTML (via LZSS, mesma tecnica das IAG-39/IAG-29):
1. Label "Aprovador indicado" (ja estava assim) + <datalist> com os nomes
   reais vindos de 'listar_aprovadores' (lista suspensa COM busca por nome
   -- datalist e o elemento HTML nativo que combina input livre + sugestoes
   filtradas pelo que o usuario digita, exatamente o requisito "lista
   suspensa de aprovadores com busca por nome").
2. JS: no load da pagina, chama {case:'listar_aprovadores'}; se
   d.obrigatorio===true, marca o campo aprovador como required e adiciona
   class="req" no label (mesmo padrao syncRequiredMarkers() ja usado nos
   outros campos condicionalmente obrigatorios); preenche o <datalist>.
3. Validacao extra no submit: se obrigatorio e o valor digitado NAO estiver
   exatamente na lista de aprovadores carregada, mostra erro amigavel antes
   de enviar (o backend tambem valida, mas um erro claro no front evita um
   roundtrip desnecessario).
4. Impede auto-indicacao tambem no front: compara o valor com o nome do
   solicitante (ja exibido no cabecalho) antes de enviar.

Uso:
  python _iag31_p2_frontend.py            -> dry-run (nao grava)
  python _iag31_p2_frontend.py --apply    -> aplica de fato
"""
import json, base64, urllib.parse, datetime, os, sys, time, urllib.error, http.client
from _dm_conn import login, api_post, raw_put, HOST_ENV
from _lzss import compress, decode_template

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
bkdir = os.path.join("backups", "IAG-31-P2-8238-%s" % ts)
os.makedirs(bkdir, exist_ok=True)
with open(os.path.join(bkdir, "maestro-8238-pre.json"), "w", encoding="utf-8") as f:
    json.dump(d, f, ensure_ascii=False, indent=2)
L("BACKUP salvo em %s" % bkdir)

sig_blocos_antes = [b.get("name") for b in fluxo["config"]]
orig = json.loads(fluxo_str_orig)

consts = fluxo.get("constants", [])
const_tpl = next((c for c in consts if c.get("key") == "CST_FORM_TEMPLATE_LZSS"), None)
assert const_tpl, "constante CST_FORM_TEMPLATE_LZSS nao encontrada"
html_vivo = decode_template(const_tpl["value"])

# ---------------------------------------------------------------------------
# PASSO 1: campo aprovador ganha <datalist>
# ---------------------------------------------------------------------------
ANCORA_CAMPO = '<div class="non-supplier field"><label for="aprovador">Aprovador indicado</label><input id="aprovador" name="aprovador" maxlength="160"></div>'
assert html_vivo.count(ANCORA_CAMPO) == 1, "campo aprovador nao encontrado (ou nao e unico)"
NOVO_CAMPO = (
    '<div class="non-supplier field"><label for="aprovador" id="lbl_aprovador">Aprovador indicado</label>'
    '<input id="aprovador" name="aprovador" maxlength="160" list="lista_aprovadores" autocomplete="off" placeholder="Digite para buscar...">'
    '<datalist id="lista_aprovadores"></datalist>'
    '<small id="hint_aprovador" style="display:none">Selecione um nome da lista de aprovadores.</small></div>'
)
html2 = html_vivo.replace(ANCORA_CAMPO, NOVO_CAMPO, 1) if ANCORA_CAMPO in html_vivo else html_vivo
if ANCORA_CAMPO in html_vivo:
    assert html2 != html_vivo
    L("PASSO 1 OK: campo 'aprovador' ganhou <datalist> + hint")
else:
    assert 'list="lista_aprovadores"' in html_vivo, "nem a ancora original nem o resultado esperado foram encontrados"
    L("PASSO 1: ja estava aplicado (idempotente)")

# ---------------------------------------------------------------------------
# PASSO 2: JS -- carregar aprovadores, aplicar obrigatoriedade, validar antes
# de enviar
# ---------------------------------------------------------------------------
ANCORA_APPLYMASKS = 'function applyMasks(){wireMasks(document);const today=new Date();today.setMinutes(today.getMinutes()-today.getTimezoneOffset());$("#data_necessidade").min=today.toISOString().slice(0,10)}applyMasks();'
assert html2.count(ANCORA_APPLYMASKS) == 1, "ancora de applyMasks() nao encontrada (ou nao e unica)"
NOVO_APPLYMASKS = (
    ANCORA_APPLYMASKS +
    'let APROVADORES=[],APROVADOR_OBRIGATORIO=false;'
    'async function carregarAprovadores(){try{const d=await post({case:"listar_aprovadores"});if(!d.ok)return;'
    'APROVADORES=d.aprovadores||[];APROVADOR_OBRIGATORIO=!!d.obrigatorio;'
    'const dl=$("#lista_aprovadores");dl.innerHTML=APROVADORES.map(n=>`<option value="${esc(n)}"></option>`).join("");'
    'const inp=$("#aprovador");inp.required=APROVADOR_OBRIGATORIO;$("#lbl_aprovador").classList.toggle("req",APROVADOR_OBRIGATORIO);'
    'if($("#hint_aprovador"))$("#hint_aprovador").style.display=APROVADOR_OBRIGATORIO?"block":"none";'
    '}catch(e){}}'
    'carregarAprovadores();'
)
html3 = html2.replace(ANCORA_APPLYMASKS, NOVO_APPLYMASKS, 1) if NOVO_APPLYMASKS not in html2 else html2
if NOVO_APPLYMASKS not in html2:
    assert html3 != html2
    L("PASSO 2 OK: carregarAprovadores() adicionada e chamada no load")
else:
    L("PASSO 2: ja estava aplicado (idempotente)")

# ---------------------------------------------------------------------------
# PASSO 3: validacao extra no submit (antes do fetch), impedindo auto-indicacao
# e nome fora da lista quando obrigatorio
# ---------------------------------------------------------------------------
ANCORA_SUBMIT = 'if(!supplier&&itensSemCadastroPendente()>0){message("err","Selecione um item do catálogo para cada linha, ou marque \\"Compra sem cadastro\\" se o item não estiver cadastrado.");return}'
assert html3.count(ANCORA_SUBMIT) == 1, "ancora do submit (validacao de itens) nao encontrada (ou nao e unica)"
NOVO_SUBMIT = (
    ANCORA_SUBMIT +
    'if(!supplier&&APROVADOR_OBRIGATORIO){const apv=($("#aprovador").value||"").trim();'
    'if(!apv){message("err","Informe o aprovador indicado.");return}'
    'if(!APROVADORES.some(n=>n.toLowerCase()===apv.toLowerCase())){message("err","Selecione um aprovador valido da lista.");return}'
    'const nomeSolic=($("input[value=\\"__USER_NAME_ATTR__\\"]").value||"").trim().toLowerCase();'
    'if(apv.toLowerCase()===nomeSolic){message("err","Voce nao pode se indicar como aprovador.");return}'
    '}'
)
html4 = html3.replace(ANCORA_SUBMIT, NOVO_SUBMIT, 1) if NOVO_SUBMIT not in html3 else html3
if NOVO_SUBMIT not in html3:
    assert html4 != html3
    L("PASSO 3 OK: validacao de obrigatoriedade/auto-indicacao inserida no submit")
else:
    L("PASSO 3: ja estava aplicado (idempotente)")

novo_b64 = compress(html4)
assert decode_template(novo_b64) == html4, "round-trip LZSS do novo template falhou"
mudou_template = novo_b64 != const_tpl["value"]
const_tpl["value"] = novo_b64
L("Template: mudou=%s len_novo=%d" % (mudou_template, len(novo_b64)))

# ---------------------------------------------------------------------------
# TRAVAS
# ---------------------------------------------------------------------------
nomes_depois = [b.get("name") for b in fluxo["config"]]
assert nomes_depois == sig_blocos_antes, "a lista/ordem de blocos nao deveria mudar"
L("TRAVA_OK: nenhum bloco adicionado/removido")

consts_orig = {c["key"]: c.get("value") for c in orig.get("constants", [])}
consts_novo = {c["key"]: c.get("value") for c in fluxo.get("constants", [])}
mudadas = [k for k in consts_novo if consts_novo[k] != consts_orig.get(k)]
assert mudadas in ([], ["CST_FORM_TEMPLATE_LZSS"]), "constantes alteradas inesperadas: %s" % mudadas
L("TRAVA_OK: unica constante que pode ter mudado foi CST_FORM_TEMPLATE_LZSS (mudou=%s)" % bool(mudadas))

assert 'list="lista_aprovadores"' in html4
assert "function carregarAprovadores" in html4 or "async function carregarAprovadores" in html4
assert "APROVADOR_OBRIGATORIO" in html4
L("TRAVA_OK: elementos novos presentes no HTML final")

fjson = json.dumps(fluxo, ensure_ascii=False)
json.loads(fjson)
fu = urllib.parse.quote(fjson, safe="")
fb64 = base64.b64encode(fu.encode()).decode()
rt = json.loads(urllib.parse.unquote(base64.b64decode(fb64).decode()))
assert rt == fluxo, "round-trip do base64 divergiu!"
L("TRAVA_OK: round-trip base64(urlencode(json)) confere. len_b64=%d" % len(fb64))

if not mudou_template:
    L("\nNADA A FAZER: template ja esta na versao esperada (idempotente). Nenhuma gravacao necessaria.")
    open("_iag31_p2_frontend.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(0)

if not APPLY:
    L("\nDRY-RUN concluido. Nenhuma gravacao feita.")
    open("_iag31_p2_frontend.txt", "w", encoding="utf-8").write("\n".join(log))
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
    open("_iag31_p2_frontend.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(1)

time.sleep(2)
raw2 = api_post(token, "/Maestro", {"Chave": CHAVE}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
f2 = json.loads(json.loads(raw2)["TMaestro"]["Fluxo"])
consts2 = {c["key"]: c.get("value", "") for c in f2.get("constants", [])}
html_gravado = decode_template(consts2.get("CST_FORM_TEMPLATE_LZSS", ""))
ok1 = 'list="lista_aprovadores"' in html_gravado
ok2 = "carregarAprovadores" in html_gravado
L("VERIFICACAO: datalist_ok=%s js_ok=%s" % (ok1, ok2))
open("_iag31_p2_frontend.txt", "w", encoding="utf-8").write("\n".join(log))
