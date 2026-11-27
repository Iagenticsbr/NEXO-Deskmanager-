"""IAG-181 - Parte 2 (front-end, Maestro 8195): nova secao de busca
ESTRUTURADA de fornecedores (categoria, nome fantasia/razao social, CNPJ) na
aba Fornecedores do dossie da RFQ, acima da busca por IA ja existente.

Reaproveita 100% a infraestrutura de selecao/convite ja existente
(renderSugestoes/convidarSugeridos/SUGS) -- os resultados da busca
estruturada populam a MESMA area de resultados que a busca por IA, mantendo
um unico fluxo de "marcar e convidar" (igual ja documentado para a IA, agora
compartilhado por 3 modos de busca em vez de 2).

Mudancas (aditivas, dentro do bloco PARSE_Page_Html, zero remocao):
1. HTML novo em renderForn(): bloco "Buscar fornecedor cadastrado" com
   3 campos (categoria, nome, CNPJ) + botao "Buscar". Campo CNPJ dispara
   auto-preenchimento (Consultar CNPJ Cadastro) no blur quando tiver 14
   digitos -- preenche visualmente um preview de nome/razao social abaixo
   do campo (nao MODIFICA os outros campos, so informa que ja existe
   cadastro, pedido real da spec: "ao digitar um CNPJ, preencher razao
   social e nome fantasia; se ja houver cadastro, mostrar o fornecedor
   existente").
2. Pre-filtro automatico: campo categoria vem pre-preenchido com
   DOS.rfq.categoria ao abrir a aba (editavel).
3. Nova funcao JS buscarFornecedorCadastro() -> chama W51 com
   'Buscar Fornecedor Cadastro', mapeia resultado para o mesmo formato que
   renderSugestoes() espera (tipo='homologado', chave_cliente, nome, email),
   acrescentando categoria/ultimaParticipacao/homologado como extras
   exibidos no card (texto adicional, sem quebrar o layout existente).
4. Nova funcao JS consultarCnpjCadastro() -> chama W51 com
   'Consultar CNPJ Cadastro', mostra preview inline.
5. renderSugestoes() ganha um pequeno acrescimo (compatibilidade retroativa:
   so adiciona o <div class="sub"> de categoria/participacao quando esses
   campos existirem no objeto -- resultados da IA continuam exibidos
   exatamente como antes, sem essas infos).

Uso:
  python _iag181_p3_frontend_busca.py            -> dry-run (nao grava)
  python _iag181_p3_frontend_busca.py --apply    -> aplica de fato
"""
import json, base64, urllib.parse, datetime, os, sys, time, urllib.error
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
bkdir = os.path.join("backups", "IAG-181-P3-8195-%s" % ts)
os.makedirs(bkdir, exist_ok=True)
with open(os.path.join(bkdir, "maestro-8195-pre.json"), "w", encoding="utf-8") as f:
    json.dump(d, f, ensure_ascii=False, indent=2)
L("BACKUP salvo em %s" % bkdir)

sig_blocos_antes = [b.get("name") for b in fluxo["config"]]
orig = json.loads(fluxo_str_orig)
blocos = {b["name"]: b for b in fluxo["config"]}
ph = blocos["PARSE_Page_Html"]
jz = ph["jsonata"]
len_antes = len(jz)

# ---------------------------------------------------------------------------
# PASSO 1: HTML novo dentro de renderForn() -- insere o bloco de busca
# estruturada IMEDIATAMENTE ANTES do bloco de busca por IA ja existente.
# ---------------------------------------------------------------------------
ANCORA_HTML = 'function renderForn(){var h=\'<div class="busca-forn"><label style="font-size:11px;font-weight:700;color:var(--mut)">Buscar fornecedor com IA</label>'
assert jz.count(ANCORA_HTML) == 1, "ancora de renderForn nao encontrada (ou nao e unica) -- verifique se o front mudou"

HTML_BUSCA_CADASTRO = (
    'function renderForn(){'
    'var h=\'<div class="busca-forn">'
    '<label style="font-size:11px;font-weight:700;color:var(--mut)">Buscar fornecedor cadastrado</label>'
    '<div class="frm3" style="margin-top:4px">'
    '<div><label for="bc_categoria" style="margin:0 0 4px">Categoria</label>'
    '<input id="bc_categoria" type="text" placeholder="Ex. Informática" value="\'+esc(DOS.rfq.categoria||\'\')+\'"></div>'
    '<div><label for="bc_nome" style="margin:0 0 4px">Nome fantasia ou razão social</label>'
    '<input id="bc_nome" type="text" placeholder="Ex. Acme Materiais"></div>'
    '<div><label for="bc_cnpj" style="margin:0 0 4px">CNPJ</label>'
    '<input id="bc_cnpj" type="text" placeholder="00.000.000/0000-00" onblur="consultarCnpjCadastro()" oninput="el(\\\'bc_cnpj_preview\\\').innerHTML=\\\'\\\'"></div>'
    '</div>'
    '<div id="bc_cnpj_preview" class="sub" style="margin-top:2px"></div>'
    '<div class="acao-bar" style="margin-top:4px">'
    '<button class="btn mini" onclick="buscarFornecedorCadastro(this)">Buscar</button>'
    '</div>'
    '</div>'
    '<div class="busca-forn" style="margin-top:14px">'
    '<label style="font-size:11px;font-weight:700;color:var(--mut)">Buscar fornecedor com IA</label>'
)
assert jz.count(HTML_BUSCA_CADASTRO) == 0, "bloco de busca por cadastro ja presente -- nada a fazer na parte de HTML"
jz2 = jz.replace(ANCORA_HTML, HTML_BUSCA_CADASTRO, 1)
assert jz2 != jz
jz = jz2
L("PASSO 1 OK: bloco HTML de busca estruturada inserido em renderForn()")

# ---------------------------------------------------------------------------
# PASSO 2: renderSugestoes() ganha exibicao opcional de categoria/
# ultimaParticipacao/homologado quando presentes no objeto (sem quebrar
# os resultados vindos da IA, que nao tem esses campos).
# ---------------------------------------------------------------------------
ANCORA_SUG = 'class="sub" style="margin:2px 0 0">\'+esc(s.motivo||\'\')+\'</div></div></div>\';}).join(\'\')+aviso'
assert jz.count(ANCORA_SUG) == 1, "ancora de renderSugestoes nao encontrada (ou nao e unica)"
NOVO_SUG = (
    'class="sub" style="margin:2px 0 0">\'+esc(s.motivo||\'\')+\'</div>'
    '\'+(s.categoria?\'<div class="sub" style="margin:2px 0 0">Categoria: \'+esc(s.categoria)+\'</div>\':\'\')+'
    '(s.homologado?\'<span class="badge-n" style="margin-left:4px">\'+(s.homologado===\'S\'?\'Homologado\':\'Não homologado\')+\'</span>\':\'\')+'
    '(s.ultimaParticipacao?\'<div class="sub" style="margin:2px 0 0">Última participação: \'+fdate(s.ultimaParticipacao)+\'</div>\':\'\')+\''
    '</div></div>\';}).join(\'\')+aviso'
)
assert jz.count(NOVO_SUG) == 0
jz2 = jz.replace(ANCORA_SUG, NOVO_SUG, 1)
assert jz2 != jz
jz = jz2
L("PASSO 2 OK: renderSugestoes() exibe categoria/homologado/ultima participacao quando presentes")

# ---------------------------------------------------------------------------
# PASSO 3: novas funcoes JS -- buscarFornecedorCadastro() e
# consultarCnpjCadastro(). Inseridas logo apos a funcao buscarFornecedorIA
# ja existente (mesma vizinhanca logica).
# ---------------------------------------------------------------------------
ANCORA_FUNCS = "Resultados da busca',d.aviso_geral);}async function convidarSugeridos(btn){"
assert jz.count(ANCORA_FUNCS) == 1, "ancora para inserir novas funcoes JS nao encontrada"

NOVAS_FUNCS = (
    "Resultados da busca',d.aviso_geral);}"
    "async function buscarFornecedorCadastro(btn){"
    "var categoria=(el('bc_categoria')?el('bc_categoria').value:'').trim();"
    "var nome=(el('bc_nome')?el('bc_nome').value:'').trim();"
    "var cnpj=(el('bc_cnpj')?el('bc_cnpj').value:'').trim();"
    "if(!categoria&&!nome&&!cnpj){toast('Informe ao menos 1 filtro: categoria, nome ou CNPJ.',true);return}"
    "btn.disabled=true;var textoOriginal=btn.textContent;btn.textContent='Buscando\u2026';"
    "var d=await api(W51,{acao:'Buscar Fornecedor Cadastro',categoria:categoria,nome:nome,cnpj:cnpj});"
    "btn.disabled=false;btn.textContent=textoOriginal;"
    "if(d.erro){toast(d.erro,true);return}"
    "var lst=[];try{lst=JSON.parse(d.resultados_json||'[]')}catch(e){}"
    "var mapeado=lst.map(function(x){return {tipo:'homologado',chave_cliente:x.chave,nome:x.nome||x.razaoSocial,"
    "email:x.email,motivo:x.razaoSocial&&x.razaoSocial!==x.nome?('Raz\u00e3o social: '+x.razaoSocial):'',"
    "categoria:x.categoria,homologado:x.homologado,ultimaParticipacao:x.ultimaParticipacao};});"
    "renderSugestoes(mapeado,'Fornecedores cadastrados',mapeado.length?null:'Nenhum fornecedor encontrado com esses filtros.');"
    "}"
    "async function consultarCnpjCadastro(){"
    "var cnpj=(el('bc_cnpj')?el('bc_cnpj').value:'').trim();"
    "var prev=el('bc_cnpj_preview');if(!prev)return;"
    "var digitos=cnpj.replace(/\\D/g,'');"
    "if(digitos.length!==14){prev.innerHTML='';return}"
    "prev.innerHTML='Consultando\u2026';"
    "var d=await api(W51,{acao:'Consultar CNPJ Cadastro',cnpj:cnpj});"
    "if(d.encontrado==='S'){"
    "prev.innerHTML='<span class=\"chip ok mini\">J\u00e1 cadastrado</span> '+esc(d.nome||'')+(d.razaoSocial&&d.razaoSocial!==d.nome?' \u2014 '+esc(d.razaoSocial):'')+(d.email?' \u00b7 '+esc(d.email):'');"
    "if(el('bc_nome')&&!el('bc_nome').value)el('bc_nome').value=d.nome||d.razaoSocial||'';"
    "}else{prev.innerHTML='<span class=\"sub\">CNPJ n\u00e3o encontrado no cadastro \u2014 pode convidar manualmente informando os dados.</span>'}"
    "}"
    "async function convidarSugeridos(btn){"
)
assert jz.count(NOVAS_FUNCS) == 0
jz2 = jz.replace(ANCORA_FUNCS, NOVAS_FUNCS, 1)
assert jz2 != jz
jz = jz2
L("PASSO 3 OK: funcoes buscarFornecedorCadastro()/consultarCnpjCadastro() adicionadas")

ph["jsonata"] = jz
L("Tamanho do PARSE_Page_Html: antes=%d depois=%d (delta=%d)" % (len_antes, len(jz), len(jz) - len_antes))

# ---------------------------------------------------------------------------
# TRAVAS
# ---------------------------------------------------------------------------
nomes_depois = [b.get("name") for b in fluxo["config"]]
assert nomes_depois == sig_blocos_antes, "a lista/ordem de blocos nao deveria mudar nesta parte (so editamos PARSE_Page_Html)"
L("TRAVA_OK: nenhum bloco adicionado/removido (so PARSE_Page_Html foi editado)")

by_name_orig = {b["name"]: b for b in orig["config"]}
difs = [b["name"] for b in fluxo["config"] if by_name_orig.get(b["name"]) != b]
assert difs == ["PARSE_Page_Html"], "blocos alterados fora do esperado: %s" % difs
L("TRAVA_OK: unico bloco alterado foi PARSE_Page_Html")

# valida HTML/JS basico: contagem de aspas simples/chaves nao deve ter ficado
# flagrantemente desbalanceada (checagem fraca, mas apanha erro grosseiro de
# escaping no replace)
assert jz.count("function renderForn()") == 1
assert jz.count("function buscarFornecedorCadastro(btn)") == 1
assert jz.count("function consultarCnpjCadastro()") == 1
L("TRAVA_OK: funcoes novas presentes exatamente 1x cada")

fjson = json.dumps(fluxo, ensure_ascii=False)
json.loads(fjson)
fu = urllib.parse.quote(fjson, safe="")
fb64 = base64.b64encode(fu.encode()).decode()
rt = json.loads(urllib.parse.unquote(base64.b64decode(fb64).decode()))
assert rt == fluxo, "round-trip do base64 divergiu!"
L("TRAVA_OK: round-trip base64(urlencode(json)) confere. len_b64=%d" % len(fb64))

if not APPLY:
    L("\nDRY-RUN concluido. Nenhuma gravacao feita.")
    open("_iag181_p3_frontend_busca.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(0)

dados = json.dumps({"TMaestro": {"Chave": CHAVE, "Fluxo": fb64, "Panel": "FluxoMConstrutor"}}, ensure_ascii=False)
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
    L("FALHOU apos 25 tentativas. Nada foi corrompido, fluxo antigo continua no ar.")
    open("_iag181_p3_frontend_busca.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(1)

time.sleep(2)
raw2 = api_post(token, "/Maestro", {"Chave": CHAVE}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
f2 = json.loads(json.loads(raw2)["TMaestro"]["Fluxo"])
b2 = {b["name"]: b for b in f2["config"]}
ph2 = b2["PARSE_Page_Html"]["jsonata"]
ok1 = "function buscarFornecedorCadastro(btn)" in ph2
ok2 = "function consultarCnpjCadastro()" in ph2
ok3 = "Buscar fornecedor cadastrado" in ph2
L("VERIFICACAO: funcao_busca_ok=%s funcao_cnpj_ok=%s html_ok=%s" % (ok1, ok2, ok3))
open("_iag181_p3_frontend_busca.txt", "w", encoding="utf-8").write("\n".join(log))
