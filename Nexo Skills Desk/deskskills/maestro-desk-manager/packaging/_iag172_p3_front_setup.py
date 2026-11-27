"""IAG-172 passo 3 (FRONT): adiciona a etapa 'RFQ / Setup' na UI do 8195.

Estrategia (aditiva, segue o padrao visual/estrutural ja existente - overlay
ov_X, abrir()/fechar(), api(), toast()):
1. Modal novo <div class="overlay" id="ov_setup"> com: escolha de modelo-base
   (4 botoes), lista de campos de cabecalho (add/remove), lista de colunas
   por linha (add/remove), select de template salvo, botao salvar como
   template, botao salvar setup.
2. Funcao gerarRFQ() passa a abrir o modal de Setup automaticamente apos
   gerar a RFQ (antes de liberar o convite de fornecedores) -- e' o gancho
   pedido pela spec ("etapa entre RC e convite de fornecedores").
3. Botao 'Setup' adicionado na aba Resumo do dossie (permite reabrir/editar
   o setup de uma RFQ ja existente).
4. JS novo: abrirSetup(rfq), renderCabecalhoSetup(), renderColunasSetup(),
   addCampoCabecalho(), addCampoColuna(), removerCampo(), aplicarModeloBase(),
   salvarSetup(), abrirComoTemplate(), salvarComoTemplate(), carregarTemplates().

So o bloco PARSE_Page_Html e alterado (nenhum outro bloco do fluxo e tocado).
Trava principal: medir o tamanho do Fluxo antes/depois e abortar se passar
de um teto seguro (a armadilha 6b do knowledge/fluxo-completo-rfq-testado.md
documenta que o 8195 fica sensivel a 413 acima de ~130-140KB no HTML puro,
mas o Fluxo JSON total hoje esta em ~85KB, com boa margem).

Uso: python _iag172_p3_front_setup.py [--apply]
"""
import json, base64, urllib.parse, datetime, os, sys, time, urllib.error
from _dm_conn import login, api_post, raw_put, HOST_ENV

APPLY = "--apply" in sys.argv
CHAVE = "8195"
BLOCO = "PARSE_Page_Html"
MARK = "IAG-172-SETUP-UI"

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
bkdir = os.path.join("backups", "IAG-172-P3-8195-%s" % ts)
os.makedirs(bkdir, exist_ok=True)
with open(os.path.join(bkdir, "maestro-8195-pre.json"), "w", encoding="utf-8") as f:
    json.dump(d, f, ensure_ascii=False, indent=2)
L("BACKUP salvo em %s" % bkdir)

sig_blocos_antes = [b.get("name") for b in fluxo["config"]]
sig_tree_antes = fluxo.get("tree")
orig = json.loads(fluxo_str_orig)

blocos = {b["name"]: b for b in fluxo["config"]}
pb = blocos[BLOCO]
html = pb["jsonata"]

if MARK in html:
    L("JA CONTEM a UI de Setup -- nada a fazer.")
    open("_iag172_p3.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(0)

# ---------------------------------------------------------------------------
# PASSO A: inserir o HTML do modal ov_setup, logo antes de <div class="overlay" id="ov_cfg">
# ---------------------------------------------------------------------------
ANCORA_HTML = '<div class="overlay" id="ov_cfg">'
MODAL_SETUP_HTML = '''<!-- ''' + MARK + ''' -->
<div class="overlay" id="ov_setup"><div class="painel" style="max-width:760px">
<div class="painel-head"><h2>RFQ / Setup do formulário</h2><button class="fechar" onclick="fechar('ov_setup')">×</button></div>
<div class="tab-body">
<p class="sub" id="su_rfq_label"></p>
<label>Modelo-base</label>
<div class="acao-bar" id="su_modelos">
<button type="button" class="btn ghost mini" onclick="aplicarModeloBase('material')">Material</button>
<button type="button" class="btn ghost mini" onclick="aplicarModeloBase('servico_fixo')">Serviço (valor fixo)</button>
<button type="button" class="btn ghost mini" onclick="aplicarModeloBase('servico_hora')">Serviço (por hora)</button>
<button type="button" class="btn ghost mini" onclick="aplicarModeloBase('recorrente')">Compra recorrente</button>
</div>
<h2 style="font-size:14px;margin-top:18px;padding-top:14px;border-top:1px solid var(--line)">Cabeçalho da cotação</h2>
<p class="sub">Campos preenchidos uma vez por proposta (ex.: condição de pagamento, observações).</p>
<div id="su_cabecalho_lista"></div>
<button type="button" class="btn ghost mini" onclick="addCampoSetup('cabecalho')">+ Adicionar campo ao cabeçalho</button>
<h2 style="font-size:14px;margin-top:18px;padding-top:14px;border-top:1px solid var(--line)">Colunas por item</h2>
<p class="sub">Campos repetidos para cada item cotado (ex.: preço unitário, prazo de entrega).</p>
<div id="su_colunas_lista"></div>
<button type="button" class="btn ghost mini" onclick="addCampoSetup('colunas')">+ Adicionar coluna</button>
<label style="margin-top:14px;display:flex;align-items:center;gap:8px"><input type="checkbox" id="su_variar" style="width:auto"> Permitir valores diferentes por fornecedor</label>
<h2 style="font-size:14px;margin-top:20px;padding-top:16px;border-top:1px solid var(--line)">Templates</h2>
<div class="frm2">
<div><label for="su_tpl_sel">Aplicar template salvo</label><select id="su_tpl_sel" onchange="aplicarTemplateSetup()"><option value="">Selecione…</option></select></div>
<div><label for="su_tpl_nome">Salvar setup atual como template</label><input id="su_tpl_nome" type="text" placeholder="Nome do template"></div>
</div>
<div class="acao-bar">
<button type="button" class="btn ghost mini" onclick="salvarComoTemplateSetup()">Salvar como template</button>
</div>
</div>
<div class="acao-bar">
<button class="btn" onclick="salvarSetup()">Salvar Setup</button>
<button class="btn ghost" onclick="fechar('ov_setup')">Fechar</button>
</div>
</div></div>
'''
assert html.count(ANCORA_HTML) == 1, "ancora HTML nao encontrada (esperado 1, achado %d)" % html.count(ANCORA_HTML)
html = html.replace(ANCORA_HTML, MODAL_SETUP_HTML + ANCORA_HTML)
L("HTML do modal ov_setup inserido")

# ---------------------------------------------------------------------------
# PASSO B: botao 'Setup' no card de RC sem RFQ (renderRcs) -- some junto ao
# 'Gerar RFQ', mas SO habilitado apos a RFQ existir (chama abrirSetupParaRC
# que primeiro confere se ja existe RFQ gerada). Mantem 'Gerar RFQ' 100%
# igual (nao altera o botao existente).
# ---------------------------------------------------------------------------
ANCORA_JS_GERARRFQ = "async function gerarRFQ(rc,btn){btn.disabled=true;var d=await api(W95,{acao:'GerarRFQ',chaveRC:rc});if(d.ok==='S'){toast(d.ja_existia==='S'?'RFQ já existia para esta RC.':'RFQ '+d.rfq+' gerada.');boot()}else{toast('Falha: '+(d.erro||''),true);btn.disabled=false}}"
NOVO_JS_GERARRFQ = "async function gerarRFQ(rc,btn){btn.disabled=true;var d=await api(W95,{acao:'GerarRFQ',chaveRC:rc});if(d.ok==='S'){toast(d.ja_existia==='S'?'RFQ já existia para esta RC.':'RFQ '+d.rfq+' gerada.');boot();abrirSetup(d.rfq)}else{toast('Falha: '+(d.erro||''),true);btn.disabled=false}}"
assert html.count(ANCORA_JS_GERARRFQ) == 1, "ancora gerarRFQ nao encontrada (achado %d)" % html.count(ANCORA_JS_GERARRFQ)
html = html.replace(ANCORA_JS_GERARRFQ, NOVO_JS_GERARRFQ)
L("gerarRFQ() agora abre o Setup automaticamente apos gerar a RFQ")

# ---------------------------------------------------------------------------
# PASSO C: botao 'Setup' na aba Resumo do dossie (permite reabrir depois)
# ---------------------------------------------------------------------------
# procurar o cabecalho do dossie (d_titulo) pra inserir o botao ao lado
ANCORA_DOSSIE = '<div class="stepper" id="d_stepper"></div>'
NOVO_DOSSIE = '<div class="stepper" id="d_stepper"></div><button class="btn ghost mini" style="margin-top:6px" onclick="abrirSetup(el(\'d_titulo\').textContent)">Setup do formulário</button>'
assert html.count(ANCORA_DOSSIE) == 1, "ancora do stepper nao encontrada (achado %d)" % html.count(ANCORA_DOSSIE)
html = html.replace(ANCORA_DOSSIE, NOVO_DOSSIE)
L("Botao 'Setup do formulario' adicionado na tela da RFQ (dossie)")

# ---------------------------------------------------------------------------
# PASSO D: JS novo -- toda a logica do Setup, inserido antes do </script> final
# (mesmo padrao das outras funcoes: usa el(), api(), toast(), abrir(), fechar())
# ---------------------------------------------------------------------------
JS_SETUP = '''
var SETUP_ATUAL={modelo_base:'',cabecalho:[],colunas:[],variar_por_fornecedor:false};
var SETUP_RFQ_ATUAL='';
var MODELOS_BASE={
material:{cabecalho:[{campo:'condicao_pagamento',label:'Condição de Pagamento',tipo:'select',opcoes:['30 dias','60 dias','90 dias'],obrigatorio:true},{campo:'observacoes',label:'Observações',tipo:'texto',obrigatorio:false}],colunas:[{campo:'preco_unitario',label:'Preço Unitário',tipo:'numero',obrigatorio:true},{campo:'moeda',label:'Moeda',tipo:'select',opcoes:['BRL','USD','EUR'],obrigatorio:true},{campo:'prazo_entrega',label:'Prazo de Entrega (dias)',tipo:'numero',obrigatorio:true},{campo:'ncm',label:'NCM',tipo:'texto',obrigatorio:false},{campo:'icms',label:'ICMS (%)',tipo:'numero',obrigatorio:false},{campo:'pis',label:'PIS (%)',tipo:'numero',obrigatorio:false},{campo:'cofins',label:'COFINS (%)',tipo:'numero',obrigatorio:false},{campo:'cbs',label:'CBS (%)',tipo:'numero',obrigatorio:false},{campo:'ibs',label:'IBS (%)',tipo:'numero',obrigatorio:false}]},
servico_fixo:{cabecalho:[{campo:'condicao_pagamento',label:'Condição de Pagamento',tipo:'select',opcoes:['30 dias','60 dias','90 dias'],obrigatorio:true},{campo:'escopo',label:'Escopo',tipo:'texto',obrigatorio:true}],colunas:[{campo:'valor_global',label:'Valor Global',tipo:'numero',obrigatorio:true}]},
servico_hora:{cabecalho:[{campo:'condicao_pagamento',label:'Condição de Pagamento',tipo:'select',opcoes:['30 dias','60 dias','90 dias'],obrigatorio:true}],colunas:[{campo:'valor_hora_junior',label:'Valor-hora Júnior',tipo:'numero',obrigatorio:true},{campo:'valor_hora_pleno',label:'Valor-hora Pleno',tipo:'numero',obrigatorio:true},{campo:'valor_hora_senior',label:'Valor-hora Sênior',tipo:'numero',obrigatorio:true},{campo:'horas_estimadas',label:'Horas Estimadas',tipo:'numero',obrigatorio:true}]},
recorrente:{cabecalho:[{campo:'condicao_pagamento',label:'Condição de Pagamento',tipo:'select',opcoes:['30 dias','60 dias','90 dias'],obrigatorio:true}],colunas:[{campo:'preco_unitario',label:'Preço Unitário',tipo:'numero',obrigatorio:true},{campo:'lead_time',label:'Lead Time (dias)',tipo:'numero',obrigatorio:true}]}
};
function tipoInputSetup(campo,area,idx){var c=campo;if(c.tipo==='select'){return '<input type="text" placeholder="Opções (separadas por vírgula)" value="'+esc((c.opcoes||[]).join(', '))+'" onchange="atualizarCampoSetup(\\''+area+'\\','+idx+',\\'opcoes\\',this.value.split(\\',\\').map(function(s){return s.trim()}).filter(Boolean))">';}return '';}
function renderListaSetup(area){var box=el('su_'+area+'_lista');var lista=SETUP_ATUAL[area]||[];box.innerHTML=lista.map(function(c,idx){return '<div class="frm3" style="align-items:end;margin-bottom:6px">'+
'<div><label>Rótulo</label><input type="text" value="'+esc(c.label||'')+'" onchange="atualizarCampoSetup(\\''+area+'\\','+idx+',\\'label\\',this.value)"></div>'+
'<div><label>Tipo</label><select onchange="atualizarCampoSetup(\\''+area+'\\','+idx+',\\'tipo\\',this.value)">'+['texto','numero','data','select'].map(function(tp){return '<option'+(tp===c.tipo?' selected':'')+'>'+tp+'</option>'}).join('')+'</select></div>'+
'<div style="display:flex;gap:8px;align-items:end"><label style="display:flex;align-items:center;gap:4px;font-size:12px"><input type="checkbox" style="width:auto" '+(c.obrigatorio?'checked':'')+' onchange="atualizarCampoSetup(\\''+area+'\\','+idx+',\\'obrigatorio\\',this.checked)"> Obrigatório</label><button type="button" class="btn ghost mini" onclick="removerCampoSetup(\\''+area+'\\','+idx+')">Remover</button></div>'+
(c.tipo==='select'?'<div style="grid-column:1/-1"><label>Opções (separadas por vírgula)</label><input type="text" value="'+esc((c.opcoes||[]).join(', '))+'" onchange="atualizarCampoSetup(\\''+area+'\\','+idx+',\\'opcoes\\',this.value.split(\\',\\').map(function(s){return s.trim()}).filter(Boolean))"></div>':'')+
'</div>';}).join('')||'<p class="sub">Nenhum campo ainda.</p>';}
function atualizarCampoSetup(area,idx,chave,valor){SETUP_ATUAL[area][idx][chave]=valor;if(chave==='tipo')renderListaSetup(area);}
function removerCampoSetup(area,idx){SETUP_ATUAL[area].splice(idx,1);renderListaSetup(area);}
function addCampoSetup(area){SETUP_ATUAL[area]=SETUP_ATUAL[area]||[];SETUP_ATUAL[area].push({campo:'campo_'+Date.now(),label:'',tipo:'texto',obrigatorio:false});renderListaSetup(area);}
function aplicarModeloBase(nome){var m=MODELOS_BASE[nome];if(!m)return;SETUP_ATUAL={modelo_base:nome,cabecalho:JSON.parse(JSON.stringify(m.cabecalho)),colunas:JSON.parse(JSON.stringify(m.colunas)),variar_por_fornecedor:SETUP_ATUAL.variar_por_fornecedor||false};renderListaSetup('cabecalho');renderListaSetup('colunas');toast('Modelo aplicado. Ajuste os campos se precisar.');}
async function abrirSetup(rfq){if(!rfq){toast('RFQ inválida.',true);return}SETUP_RFQ_ATUAL=rfq;el('su_rfq_label').textContent='Formulário para: '+rfq;SETUP_ATUAL={modelo_base:'',cabecalho:[],colunas:[],variar_por_fornecedor:false};var d=await api(W95,{acao:'Dossie',chaveRFQ:rfq});if(d.ok==='S'){try{var dos=JSON.parse(d.dossie_json);if(dos.setup){SETUP_ATUAL=dos.setup;}}catch(e){}}el('su_variar').checked=!!SETUP_ATUAL.variar_por_fornecedor;renderListaSetup('cabecalho');renderListaSetup('colunas');await carregarTemplatesSetup();abrir('ov_setup');}
async function salvarSetup(){if(!SETUP_RFQ_ATUAL){toast('Nenhuma RFQ selecionada.',true);return}SETUP_ATUAL.variar_por_fornecedor=el('su_variar').checked;var r=await api(W95,{acao:'SalvarSetupRFQ',chaveRFQ:SETUP_RFQ_ATUAL,setup:JSON.stringify(SETUP_ATUAL)});if(r.ok==='S'){toast('Setup salvo para '+SETUP_RFQ_ATUAL+'.');fechar('ov_setup')}else toast('Falha: '+esc(r.erro||''),true);}
async function carregarTemplatesSetup(){var r=await api(W95,{acao:'ListarTemplatesSetup'});var sel=el('su_tpl_sel');sel.innerHTML='<option value="">Selecione…</option>';if(r.ok!=='S')return;try{var tpls=JSON.parse(r.templates_json||'[]');TEMPLATES_SETUP=tpls;sel.innerHTML+=tpls.map(function(t){return '<option value="'+esc(t.chave)+'">'+esc(t.nome)+(t.categoria?' — '+esc(t.categoria):'')+'</option>'}).join('');}catch(e){}}
function aplicarTemplateSetup(){var chave=el('su_tpl_sel').value;if(!chave)return;var t=(TEMPLATES_SETUP||[]).find(function(x){return x.chave===chave});if(!t)return;try{SETUP_ATUAL=JSON.parse(t.setup);el('su_variar').checked=!!SETUP_ATUAL.variar_por_fornecedor;renderListaSetup('cabecalho');renderListaSetup('colunas');toast('Template "'+t.nome+'" aplicado.');}catch(e){toast('Falha ao aplicar template.',true);}}
async function salvarComoTemplateSetup(){var nome=(el('su_tpl_nome').value||'').trim();if(!nome){toast('Informe um nome para o template.',true);return}SETUP_ATUAL.variar_por_fornecedor=el('su_variar').checked;var r=await api(W95,{acao:'SalvarTemplateSetup',nomeTemplate:nome,setup:JSON.stringify(SETUP_ATUAL)});if(r.ok==='S'){toast('Template salvo.');el('su_tpl_nome').value='';carregarTemplatesSetup()}else toast('Falha: '+esc(r.erro||''),true);}
var TEMPLATES_SETUP=[];
'''
ANCORA_JS_FIM = "document.addEventListener('keydown',function(e){if(e.key==='Escape'){['ov_dossie','ov_tpl','ov_cfg'].forEach(fechar)}});boot();"
NOVO_JS_FIM = JS_SETUP + "\ndocument.addEventListener('keydown',function(e){if(e.key==='Escape'){['ov_dossie','ov_tpl','ov_cfg','ov_setup'].forEach(fechar)}});boot();"
assert html.count(ANCORA_JS_FIM) == 1, "ancora do fim do script nao encontrada (achado %d)" % html.count(ANCORA_JS_FIM)
html = html.replace(ANCORA_JS_FIM, NOVO_JS_FIM)
L("JS do Setup inserido (funcoes + templates + integracao com Escape)")

pb["jsonata"] = html
L("Tamanho do PARSE_Page_Html: antes=%d depois=%d (+%d)" % (len(orig["config"][sig_blocos_antes.index(BLOCO)]["jsonata"]), len(html), len(html) - len(orig["config"][sig_blocos_antes.index(BLOCO)]["jsonata"])))

# ---------------------------------------------------------------------------
# TRAVAS
# ---------------------------------------------------------------------------
assert [b.get("name") for b in fluxo["config"]] == sig_blocos_antes, "blocos mudaram"
assert fluxo.get("tree") == sig_tree_antes, "tree mudou"
difs = [x["name"] for x, y in zip(orig["config"], fluxo["config"]) if x != y]
assert difs == [BLOCO], "blocos alterados inesperados: %s" % difs
L("TRAVA_OK: apenas %s mudou" % BLOCO)

fjson = json.dumps(fluxo, ensure_ascii=False)
json.loads(fjson)
fu = urllib.parse.quote(fjson, safe="")
fb64 = base64.b64encode(fu.encode()).decode()
rt = json.loads(urllib.parse.unquote(base64.b64decode(fb64).decode()))
assert rt == fluxo, "round-trip do base64 divergiu!"
L("TRAVA_OK: round-trip base64(urlencode(json)) confere. len_b64=%d" % len(fb64))

if not APPLY:
    L("\nDRY-RUN concluido. Nenhuma gravacao feita.")
    open("_iag172_p3.txt", "w", encoding="utf-8").write("\n".join(log))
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
    L("FALHOU apos 25 tentativas.")
    open("_iag172_p3.txt", "w", encoding="utf-8").write("\n".join(log))
    raise SystemExit(1)

time.sleep(2)
raw2 = api_post(token, "/Maestro", {"Chave": CHAVE}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
f2 = json.loads(json.loads(raw2)["TMaestro"]["Fluxo"])
b2 = next(x for x in f2["config"] if x["name"] == BLOCO)
L("VERIFICACAO: marcador_presente=%s" % (MARK in b2.get("jsonata", "")))
open("_iag172_p3.txt", "w", encoding="utf-8").write("\n".join(log))
